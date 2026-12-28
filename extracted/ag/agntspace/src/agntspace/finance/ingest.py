"""Receipt ingestion engine — Layer 1 of the finance pipeline.

Orchestrates: file → vision/OCR LLM call → structured JSON → ``TransactionDraft``
→ markdown in ``finance/pending/`` + ledger row at ``status=draft``. Does NOT
commit to the verified ledger — that's a separate user-approval step.

Design choices:

- **Single LLM call per file** with a strict structured-output prompt.
  Avoids the two-pass overhead of "describe → structure" by asking for JSON
  in one shot. Audit step catches malformed extractions.
- **File-type aware**: images → vision LLM with bytes inline; PDFs →
  pdfplumber text-layer extraction → text LLM. Scanned PDFs (no text layer)
  fall through to vision extraction of the first page render. The
  ``receipt-image`` / ``receipt-pdf`` skill YAMLs own the prompt_focus
  text — Rule #12, no prompt strings in this module.
- **Idempotent on content_hash**: the same file ingested twice returns
  the existing draft_id without writing. Hash is computed before any LLM
  call so dedup is free.
- **Graceful failure**: malformed LLM output, missing total, illegible
  merchant — all produce a draft with audit_flags set, never raise. The
  user sees the flagged draft in ``/finance/pending`` and decides.

This module does NOT call the contract enforcer or open a correlation scope.
That's the caller's job — the API route, agent tool, or workflow step that
invokes ``ReceiptIngest.ingest()`` is responsible for opening the scope and
authorising ``ingest_receipt``.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import re
import shutil
import time
import uuid
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.finance import annotations as _ann
from agntspace.finance import photo_links
from agntspace.finance.annotations import (
    audit_flags as _annotation_flags,
)
from agntspace.finance.annotations import (
    normalize_annotation_kind as _normalize_annotation_kind,
)
from agntspace.finance.annotations import (
    reconcile_gap_for_sum as _reconcile_gap_for_sum,
)
from agntspace.finance.dates import txn_date_problem
from agntspace.finance.duplicate_audit import strip_control_chars
from agntspace.finance.extraction_model import (
    consensus_model,
    stamp_answered_model,
    stated_model,
)
from agntspace.finance.ledger import _new_txn_id, _normalize_amount
from agntspace.finance.storage import (
    attach_receipt_to_library,
    read_draft,
    remove_inbox_duplicate,
    write_draft,
    write_transaction,
)
from agntspace.finance.types import (
    MERCHANT_SOURCE_EXTRACTED,
    USER_DECIDED_SOURCES,
    LineItem,
    TaxLine,
    Transaction,
    TransactionDraft,
    TransactionStatus,
)
from agntspace.finance.vat import (
    compute_backfill_patch,
    normalize_rate,
    synthesize_single_rate_breakdown,
)
from agntspace.llm.base import is_terminal_provider_rejection, log_llm_failure

if TYPE_CHECKING:
    from agntspace.finance.ledger import FinanceLedger
    from agntspace.finance.merchants import MerchantResolver
    from agntspace.llm.base import LLMProvider
    from agntspace.skills.loader import SkillLoader
    from agntspace.vault.paths import VaultPaths
    from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)


# F2 (2026-05-29) — conditional re-extraction with per-merchant hints.
# When a receipt resolves to a merchant carrying user-authored
# extraction_hints AND the first extraction pass shows trouble (empty/
# invalid currency OR a reconciliation mismatch), re-run extraction ONCE
# with the hints prepended to the prompt. Bounded: at most 2 LLM calls,
# only when BOTH hints exist AND a trouble signal is present. The hints are
# the user's reliable channel (set on the merchant convergence page); they
# only fire when the cheap deterministic pass already looks wrong, so the
# common case (no hints, or hints + clean extraction) pays nothing extra.
_REEXTRACT_WITH_HINTS_ENABLED = True  # arch:deterministic — engine feature gate
# Audit-flag codes that justify a hint-guided re-read of the receipt.
_REEXTRACT_TROUBLE_FLAGS = frozenset({"totals_mismatch", "vat_breakdown_mismatch"})

# Strongest-model re-read trouble (2026-06-17) — flags that mean the cheap
# first-pass vision model got a LOAD-BEARING field wrong in a way the best
# installed vision model is likely to fix. These justify a re-read with the
# STRONGEST installed vision model, INDEPENDENT of merchant hints. Two classes:
#   * Summary-field misreads — the total / totals / VAT reconciliation. The
#     BAUHAUS class where gemma3:4b read all 11 line items but returned
#     total=0.00 on a receipt that prints "TOTAL 1.162,85" three times. Without
#     this, a missed total dead-ended in Pending forever: reconciliation is
#     gated on total != "0.00", and the hint-guided re-read only fires for
#     merchants that happen to have extraction_hints.
#   * merchant_is_buyer (2026-06-17) — the Elgiganten class where the model
#     read the invoice's CUSTOMER name ("Faktureras till: <user>") as the
#     merchant instead of the issuing "Butik" seller. A stronger model with the
#     improved seller-not-buyer prompt is far likelier to read the real vendor.
#   * implausible_past_date (2026-06-25) — the Plantagen class where the cheap
#     model misread the year far into the past (2026 → 2022). A stronger model
#     reads the printed date correctly. The future-date guard never caught this
#     because the misread landed in the PAST.
# Superset of the hint set + the zero-total flag + the buyer-misread flag +
# the implausible-date flag.
_SUMMARY_TROUBLE_FLAGS = _REEXTRACT_TROUBLE_FLAGS | frozenset(
    {"unreadable_total", "merchant_is_buyer", "implausible_past_date"},
)

# Discount-sign reconciliation repair (2026-06-15) — the deterministic fix
# for "the model read a discount/promo row as a POSITIVE line item". On a
# multibuy/discount receipt the discount row is printed with a minus sign
# (e.g. Plantagen "5 for 299,90" → "-99,60"); a vision model sometimes
# transcribes it as a positive product line, so sum(items) overshoots the
# printed total and `totals_mismatch` fires. The printed total is GROUND
# TRUTH — if flipping EXACTLY ONE positive line item to negative makes the
# receipt reconcile within tolerance, that line IS the discount and the model
# dropped its sign. This is Rule-15 step (b): validate/correct at the service
# layer where the data is written, on top of step (a) (the discount-aware
# extraction prompt). Conservative by construction: single-line flips only,
# only when the flip is UNIQUE (no ambiguity), only positive→negative. When it
# can't find a unique reconciling flip it leaves `totals_mismatch` for the user.
_DISCOUNT_SIGN_REPAIR_ENABLED = True  # arch:deterministic — engine reconciliation safety net

# Completeness re-extraction (2026-06-06) — the root fix for "read all items".
# When the first pass reads a receipt that HAS a real total but returns ZERO
# line items, the model almost certainly skipped the itemized block. This is a
# known, STOCHASTIC mid-size local-vision-model failure on dense receipts
# (gemma3:27b returned 0 items twice on a Swedish Plantagen receipt with a
# multibuy-discount layout, while gemma3:12b read ~6). The engine used to
# silently synthesise a single merchant=total fallback line and move on — no
# retry, no signal. We now re-read ONCE with a directive that demands every
# row. This trouble class is GENERIC (independent of per-merchant hints), and
# the re-read is adopted ONLY when it genuinely reads more items — never a
# regression. Verified empirically on the real image: the directive recovers
# items AND fixes the Moms/Netto (tax/subtotal) swap that dense Nordic
# receipts trip on.
_COMPLETENESS_DIRECTIVE = (
    "COMPLETENESS REQUIREMENT (critical): the middle section of this receipt is "
    "an ITEMIZED list with MULTIPLE product/service rows, possibly with "
    "interleaved discount/promo rows. Returning ZERO line_items is WRONG. "
    "Transcribe EVERY row of the itemized section into `line_items` in order — "
    "including negative discount/promo rows (set their `amount` to the signed "
    "value as printed, e.g. \"-99.60\"). Do NOT summarise, do NOT skip rows, do "
    "NOT collapse rows into the total. The `tax` field is the VAT AMOUNT (Moms), "
    "NOT the net subtotal (Netto) — do not swap them.\n\n"
)

# Reconcile-guided correction loop (2026-06-28) — the printed TOTAL is ground
# truth, and the receipt prints it. When the extracted line items don't add up
# to that total, re-read with the SPECIFIC discrepancy fed back so the model
# fixes the amounts it misread (a space-grouped "1 399,80" read as 399.80, a
# 6<->1 digit confusion, a qty*unit that doesn't equal the printed line) instead
# of re-guessing blind — a single model + a single blind re-read converges to
# the same wrong answer. The canonical template lives in
# receipt-ingest/config/extraction.yaml::reconcile_loop.directive_template; this
# is the degraded-mode fallback. {items_sum}/{total}/{currency}/{gap} are
# interpolated per attempt.
_RECONCILE_DIRECTIVE_FALLBACK = (
    "RECONCILIATION CHECK — the printed total is GROUND TRUTH.\n"
    "Your line items currently sum to {items_sum} {currency}, but the printed "
    "total is {total} {currency} — off by {gap}. The printed total is CORRECT; "
    "one or more of your line AMOUNTS is misread. Re-read EVERY line's amount "
    "and unit price and fix the wrong ones. Common causes:\n"
    "- a space-grouped thousands amount read short (\"1 399,80\" = 1399.80, NOT "
    "399.80);\n"
    "- a single misread digit (6<->1, 8<->3, 9<->0) in a unit price or amount;\n"
    "- a quantity x unit_price that does not equal the printed line amount.\n"
    "Do NOT add, drop, merge, or reorder lines — only correct the AMOUNTS and "
    "unit prices you misread, so the line items reconcile to {total}.\n\n"
)

# Big-receipt recovery ladder (2026-08-04). Long/dense receipts fail three
# distinct ways: the JSON overruns the output-token budget (`truncated`), the
# model drifts out of structured output on a busy image (`no_json_found` /
# `json_decode_failed` / `empty_response`), or it refuses outright because a
# tall capture leaves each printed line a sliver of patch resolution
# (`model_refused_unreadable`). The ladder — raise the output budget →
# escalate to the strongest installed vision model → re-read band-by-band
# (segmented) — runs INSIDE `_extract_image`, so every caller (first pass,
# hint/reconcile re-reads, user re-extract, work-queue retry) inherits it.
# All thresholds + prompt templates live in
# receipt-ingest/config/extraction.yaml (Rule 12); the constants below are the
# degraded-mode fallbacks when the skill loader is unavailable.
_PARSE_FAILURE_KINDS = frozenset({  # arch:deterministic — closed subset of _FAILURE_KINDS: the model ANSWERED but unusably
    "empty_response", "no_json_found", "truncated", "json_decode_failed",
    "model_refused_unreadable",
})

_SEGMENT_HEADER_DIRECTIVE_FALLBACK = (
    "SEGMENTED READ — HEADER PASS. This receipt is LONG; its item rows are "
    "being read separately, segment by segment. From THIS image read ONLY the "
    "summary fields: the merchant identity block (top) and the totals / VAT / "
    "payment block (bottom). Set \"line_items\": [] — do NOT transcribe item "
    "rows in this pass.\n\n"
)

# Interpolated via str.replace on {index}/{count} — NOT str.format — so the
# literal JSON braces below (and in any user-supplied YAML template) never
# need escaping.
_SEGMENT_BAND_PROMPT_FALLBACK = (
    "SEGMENTED READ — ITEM PASS {index}/{count}. This image is one horizontal "
    "segment of a longer receipt (consecutive segments overlap slightly). "
    "Transcribe EVERY itemized product/service/discount row that is FULLY "
    "visible in this segment, top to bottom, in order — including negative "
    "discount/promo rows (signed amount exactly as printed, e.g. \"-99.60\"). "
    "SKIP rows cut off at the very top or bottom edge of the image (they are "
    "fully visible in the neighbouring segment). SKIP merchant/header/summary/"
    "payment lines (store name, subtotal, Moms/VAT, total, card) — they are "
    "read in a separate pass.\n"
    "The rows may be in ANY language; transcribe values EXACTLY as printed.\n"
    "\n"
    "ONE ITEM MAY SPAN SEVERAL PRINTED LINES. Many receipts print the article "
    "code and description on one line and the quantity, unit price and amount "
    "on the next (sometimes prefixed by a promo word — Kampanj, Rabatt, "
    "Erbjudande, Tilbud, Angebot, Offer, Sale). Those lines are ONE item: "
    "combine them into a single object carrying the description AND that "
    "amount. A bare promo word is a MODIFIER on its own row, never an item — "
    "emit a separate row for a discount ONLY when the discount carries its own "
    "amount that is subtracted from the bill.\n"
    "\n"
    "EVERY item MUST carry the amount printed for it in the money column "
    "(often headed Belopp / Summa / Total / Amount). Never write 0.00 for an "
    "amount you cannot read — leave it as an empty string \"\" so the pipeline "
    "knows it is unread. A wrong number is worse than a missing one.\n"
    "\n"
    "Respond with ONLY a JSON object of this shape, no prose:\n"
    '{"line_items": [{"description": "<item name exactly as printed, in full>",'
    ' "quantity": "<count, or empty>", "unit_price": "<per-unit price, or '
    'empty>", "amount": "<line total from the money column>", "item_code": '
    '"<article/PLU code, or empty>", "discount": "<line discount, or empty>", '
    '"tax_rate": "<VAT %, or empty>", "annotation": "", "annotation_note": ""}]}'
    "\n"
    "If NO item rows are fully visible in this segment, respond "
    '{"line_items": []}.\n\n'
)


# Default structured-output prompt. Used as the fallback when the
# receipt-image / receipt-pdf file-type skill is unavailable.
# Skill YAML (config/file-type.yaml::prompt_focus) is the canonical source.
# Keep this and the YAML in sync — the YAML's prompt_focus block is the
# canonical source, this is the safety net when the SkillLoader fails.
_FALLBACK_PROMPT = (
    "Extract the structured contents of this receipt or invoice. The receipt "
    "may be in ANY language (English, Spanish, Portuguese, French, German, "
    "Italian, Dutch, Japanese, Chinese, Korean, Arabic, Hebrew, Russian, "
    "Hindi, Thai, Vietnamese, etc.). Read it in its source language; respond "
    "with the JSON schema below. JSON KEYS are always English; VALUES stay "
    "in the source language EXACTLY as printed (preserve script, casing, "
    "diacritics).\n"
    "\n"
    "Return ONLY a JSON object matching this schema (no markdown fences, no commentary):\n"
    "{\n"
    '  "merchant_raw": "<the SELLER/vendor business name — the entity that issued the receipt and receives payment; NEVER the buyer/customer/bill-to name>",\n'
    '  "txn_date": "<YYYY-MM-DD>",\n'
    '  "currency": "<ISO 4217 code>",\n'
    '  "total": "<decimal string with dot separator>",\n'
    '  "subtotal": "<decimal string, pre-tax; empty if not printed>",\n'
    '  "tax": "<decimal string or empty>",\n'
    '  "tip": "<decimal string for gratuity/service charge; empty if none>",\n'
    '  "rounding": "<signed decimal for a cash/öre rounding line'
    ' (Swedish \\"Avrundning\\"/\\"Öresavrundning\\", e.g. \\"0.41\\" or \\"-0.30\\");'
    ' empty if none>",\n'
    '  "discount_total": "<decimal string, transaction-level discount; positive number; empty if none>",\n'
    '  "discount_description": "<free-form: \\"SUMMER25\\", \\"Loyalty 10%\\", \\"Employee\\"; empty if no discount>",\n'
    '  "payment_method": "<masked card last-4 or cash/transfer/Pix/UPI/GCash/etc.>",\n'
    '  "receipt_number": "<the receipt or invoice\'s OWN number, prefixed by the till/register'
    ' when the number only counts within one till (e.g. \\"44-24526\\" for Kassa 44 Nr 24526);'
    ' NEVER a cashier / served-by / customer / member number; empty if absent>",\n'
    '  "document_type": "<receipt | invoice | credit_note | refund | other>",\n'
    '  "vendor_tax_id": "<vendor VAT/Org/EIN/RFC/CNPJ/GSTIN/ABN/etc.; empty if absent>",\n'
    '  "vendor_address": "<billing address as printed; empty if absent>",\n'
    '  "due_date": "<YYYY-MM-DD; ONLY for invoices with a payment due date; empty otherwise>",\n'
    '  "buyer_tax_id": "<buyer VAT/Org if printed on the invoice; empty otherwise>",\n'
    '  "reverse_charge": false,  /* true ONLY for EU B2B 0% reverse-charge invoices */\n'
    '  "tax_breakdown": [\n'
    '    {"rate": "<percent>", "amount": "<vat amount>", "taxable_base": "<net at this rate>"}\n'
    '  ],\n'
    '  "line_items": [\n'
    '    {"description": "<source language as printed>", "item_code": "<SKU/PLU/barcode if printed; else empty>",'
    ' "quantity": "...", "unit_price": "...", "amount": "<post-discount line total>",'
    ' "discount": "<positive decimal if line shows a discount; else empty>",'
    ' "tax_rate": "<VAT % printed on this line e.g. \\"25\\"; empty if not printed per-line>",'
    ' "annotation": "<HAND-MADE mark on this row: struck_through | circled | checked |'
    ' handwritten_note; empty when the row is clean print>",'
    ' "annotation_note": "<handwriting on/beside the row, verbatim; empty if none>"}\n'
    "  ]\n"
    "}\n"
    "\n"
    "Multi-country guidance:\n"
    "- Date: use the PRINTED date. Most-of-world prints DD/MM/YYYY; US prints MM/DD/YYYY.\n"
    "  Use month names (enero, mars, marzo, 三月) to disambiguate.\n"
    "  JP/CN/KR may print 年月日 — convert to YYYY-MM-DD.\n"
    "- Currency: disambiguate symbols by vendor location/tax ID.\n"
    '  "$" → USD (US), MXN (Mexico — RFC), CAD (Canada — bilingual EN/FR labels),\n'
    '    AUD (Australia — ABN), SGD (Singapore — UEN), HKD, NZD.\n'
    '  "kr" → SEK (org-nummer SE), NOK (NO), DKK (DK).\n'
    '  "¥" → JPY (Japan, 法人番号) vs CNY (China, 统一社会信用代码).\n'
    '  "R$" → BRL (CNPJ/CPF). "₹" → INR (GSTIN). "₩" → KRW. "₪" → ILS.\n'
    '  "₺" → TRY. "₽" → RUB. "د.إ"/"AED" → AED (UAE TRN). "ر.س"/"SAR" → SAR.\n'
    "- Decimals: many countries (DE/ES/FR/IT/NL/BR/SE) use comma as decimal\n"
    '  ("12,50") — convert to dot in JSON ("12.50").\n'
    '  Thousands separators (",", ".", " ", "\'") are dropped: "1.234,56" (DE/BR)\n'
    '  → "1234.56"; "1 234,56" (FR/RU) → "1234.56"; "1\'234.56" (CH) → "1234.56".\n'
    "  A LEADING digit + space + a 3-digit group is a THOUSANDS separator, NOT\n"
    '  a quantity: "1 399,80" is the single amount 1399.80 (NOT quantity 1 x\n'
    '  399,80). The quantity is a SEPARATE column; never split a space-grouped\n'
    "  number into quantity + price.\n"
    "- Tax IDs by country:\n"
    "  EU VAT: SE556677-8899 / DE123456789 / FR12345678901;\n"
    "  US EIN: 12-3456789; Mexico RFC: ABC123456X7Z (12-13 chars);\n"
    "  Brazil CNPJ: 12.345.678/0001-90 or CPF 123.456.789-00;\n"
    "  India GSTIN: 22ABCDE1234F1Z5 (15 chars);\n"
    "  Australia ABN: 12 345 678 901; Japan 法人番号: 13 digits;\n"
    "  China 统一社会信用代码: 18 chars; UAE TRN: 15 digits;\n"
    "  Saudi VAT: 15 digits; Korea 사업자등록번호: 123-45-67890;\n"
    "  Singapore UEN: 201912345A; Canada BN: 123456789RT0001.\n"
    "- Tax labels by country: EU MwSt/TVA/IVA/BTW/Moms; Mexico IVA/IEPS;\n"
    "  Brazil ICMS/PIS/COFINS; India CGST/SGST/IGST; Japan 消費税;\n"
    "  Australia GST; UAE/Saudi VAT.\n"
    "- Nordic receipts print a tax row 'Moms% | Moms | Netto | Totalt'\n"
    "  (e.g. '25,00 | 118,93 | 475,77 | 594,70'). Moms = the VAT AMOUNT → `tax`.\n"
    "  Netto = the pre-VAT net → `subtotal`. Totalt = `total`. NEVER swap Moms\n"
    "  (VAT) and Netto (subtotal).\n"
    "- Payment methods (regional): Pix (BR), UPI (IN), GCash (PH),\n"
    "  Alipay/WeChat Pay (CN), Konbini (JP), iDEAL (NL), Bizum (ES).\n"
    "\n"
    "Rules:\n"
    "- MERCHANT = THE SELLER, NEVER THE BUYER. `merchant_raw` is the business\n"
    "  that ISSUED the document and RECEIVES the money — the SAME entity as\n"
    "  `vendor_tax_id` and `vendor_address`. NEVER use the buyer / customer /\n"
    "  recipient name. On a formal INVOICE the customer's name is often the most\n"
    "  prominent text on the page (a 'Bill to' / 'Ship to' / 'Sold to' / 'Kund' /\n"
    "  'Faktureras till' / 'Levereras till' / 'Kunde' / 'Cliente' / 'Rechnung an'\n"
    "  block) — that is the BUYER; do NOT put it in `merchant_raw`.\n"
    "    * Nordic invoices print the issuing store as 'Butik:' / 'Butikk:' —\n"
    "      THAT (or the logo/letterhead vendor name) is the merchant; the\n"
    "      'Kund:' / 'Faktureras till:' name is the buyer.\n"
    "    * Sanity check: the merchant name should belong to the same business as\n"
    "      `vendor_tax_id` + `vendor_address`. If the most prominent name is the\n"
    "      person/company being billed, find the SELLER (logo, letterhead,\n"
    "      'Butik', the org behind `vendor_tax_id`) for `merchant_raw` instead.\n"
    "- THE LOGO IS NOT THE NAME. Once you know WHICH party is the seller, do not\n"
    "  read its name off the letterhead wordmark. A logo is stylized — letters\n"
    "  distorted, ligatured, stretched, or partly replaced by graphics — and\n"
    "  reading the name off it is the most common way that name comes out wrong\n"
    "  (a 'MARECO' logo read as 'Marin Meco'). The legal name is ALSO printed as\n"
    "  plain text, and THAT copy is authoritative: the address block, the footer\n"
    "  / return-terms sentence, the org-/VAT-number block, and the e-mail and\n"
    "  website domains ('info@<seller>.se', 'www.<seller>.com') all carry it.\n"
    "  Read the plain-text form and confirm it against the domain. When the logo\n"
    "  and the plain text disagree, THE PLAIN TEXT WINS. Transcribe the name as\n"
    "  printed — never normalise an unfamiliar name into a more familiar-looking\n"
    "  word, and never split it into two words that read like ordinary language.\n"
    "- ARTICLE / SKU CODES ARE TRANSCRIBED, NOT INTERPRETED. An article number\n"
    "  ('CMP873395AANOD', '7310865004703') carries no meaning to smooth toward —\n"
    "  every character is load-bearing, and one flipped or dropped character\n"
    "  makes it a different product. Copy the characters exactly as printed; if\n"
    "  one is genuinely illegible leave `item_code` empty rather than guessing.\n"
    "- Use empty string for fields you cannot read.\n"
    "- NEVER invent data the receipt does not show.\n"
    "- NEVER include card numbers beyond the last 4.\n"
    "- LINE ITEMS ARE PURCHASED PRODUCTS/SERVICES ONLY. The rows below are NOT\n"
    "  line items — they repeat the total, the tax, or name how you paid, so\n"
    "  transcribing them inflates the item sum and breaks reconciliation:\n"
    "    * TOTAL / SUMMARY rows — total, totalt, summa, sum, att betala,\n"
    "      amount due, balance, grand total, subtotal, delsumma, netto, brutto,\n"
    "      Gesamt, importe total, totale. → put the value in `total` / `subtotal`,\n"
    "      NOT in line_items.\n"
    "    * TAX rows — Moms, VAT, MwSt, TVA, IVA, BTW, GST, sales tax, 消費税. →\n"
    "      put the value in `tax` / `tax_breakdown`, NOT in line_items.\n"
    "    * PAYMENT rows — a row naming HOW it was paid: a bank or payment\n"
    "      provider (Resursbank, Klarna, Swish, Vipps, MobilePay, Pix, iDEAL,\n"
    "      PayPal), a card brand (Visa, Mastercard, Amex, Maestro), or a generic\n"
    "      payment word (Kortköp, Kort, Betalkort, Kontant, Cash, Card, Konbini).\n"
    "      The amount on a payment row is what was tendered, NOT a purchase. →\n"
    "      put the provider/brand in `payment_method`, NOT in line_items.\n"
    "    * MARKETING / LOYALTY banners — '** Premium kund **', 'Member', 'Thank\n"
    "      you', 'Tack för besöket'. → drop entirely.\n"
    "  EXCEPTION: a DISCOUNT / PROMO row IS a real line item (see the next rule) —\n"
    "  it REDUCES the total with a negative amount, it does not repeat it.\n"
    "- STOP AT THE TOTAL — ROWS BELOW IT ARE A RECAP, NOT PURCHASES. Line items\n"
    "  are ONLY the rows ABOVE the total line (total / totalt / summa / att betala /\n"
    "  Gesamt / importe total / totale). Everything printed BELOW the total — the\n"
    "  VAT breakdown AND any 'total savings' / bonus / member-savings recap — is a\n"
    "  SUMMARY of what's above, not a new line. Nordic + loyalty receipts in\n"
    "  particular print a savings recap AFTER the total that REPEATS the inline\n"
    "  discounts as a lump sum: a 'Bonus -39,00' that sums the per-line bonus rows,\n"
    "  or a '<promo> -899,00' that equals two '-449,50' promo lines printed above.\n"
    "  Transcribing these as line items DOUBLE-COUNTS the discounts and makes the\n"
    "  item sum fall SHORT of the printed total. NEVER extract a row that appears\n"
    "  below the total line.\n"
    "- MULTI-QUANTITY / GROCERY LAYOUT: an item often prints its name, then a\n"
    "  sub-line giving QUANTITY x UNIT PRICE (\"2 st x 31,99\", \"2 BLÅ x 31,99\",\n"
    "  \"2 X 29,14\"), with the LINE TOTAL in the rightmost amount column (often\n"
    "  headed \"SEK\" / \"Belopp\" / \"Summa\"). Put the quantity + unit price in\n"
    "  `quantity` / `unit_price`, and set `amount` to the LINE TOTAL in that\n"
    "  rightmost column (= quantity x unit_price) — NEVER use the unit price as\n"
    "  the line amount, and NEVER invent a quantity to make a misread total fit.\n"
    "- DISCOUNT / PROMO / CREDIT ROWS (the common case): if the itemized list\n"
    "  contains a row whose amount is printed with a MINUS sign (\"-99,60\",\n"
    "  \"−99.60\", \"(99.60)\"), OR a row labelled rabatt / discount / promo /\n"
    "  multibuy / member price / \"X for Y\" (e.g. \"5 for 299,90\" = buy 5 at the\n"
    "  bundle price instead of full price), transcribe it as its OWN line item\n"
    "  with a NEGATIVE `amount` exactly as printed (e.g. \"-99.60\"). Keep the\n"
    "  product row above it at its full printed price. Do NOT fold the discount\n"
    "  into the product row, do NOT drop the minus sign, and do NOT also put it\n"
    "  in `discount_total` (that double-counts). The negative line is what makes\n"
    "  the line items sum to the printed total.\n"
    "- A per-line discount COLUMN (a single row showing full price AND a net):\n"
    "  set that line's `amount` to the NET (post-discount) value and record the\n"
    "  discount as a POSITIVE number in that line's `discount` field.\n"
    "- `discount_total` is ONLY for an order-level discount applied to the WHOLE\n"
    "  order AFTER all items (e.g. \"SUMMER25 -10%\" on the subtotal) that is NOT\n"
    "  already printed as its own line item.\n"
    "- Reconciliation the auditor uses: sum(line_items.amount) - discount_total\n"
    "  + tax + tip + rounding = total. When discounts are negative line items,\n"
    "  `discount_total` stays empty and the line sum already balances.\n"
    "- `tip` is gratuity / service charge — separate from discount and tax.\n"
    "- `rounding` is the cash/öre rounding line (Swedish 'Avrundning' /\n"
    "  'Öresavrundning', Nordic cash rounding to the nearest whole krona). Put\n"
    "  its signed amount in `rounding` (negative when the total rounded DOWN) —\n"
    "  NEVER as a product line_item. Empty for card payments / no rounding line.\n"
    "- document_type defaults to 'receipt' for paid same-day transactions;\n"
    "  use 'invoice' only when there's a printed due date / unpaid balance.\n"
    "- If subtotal is not printed but total + tax are both present, leave\n"
    "  subtotal empty (do NOT compute it — the auditor reconciles).\n"
    "- `item_code` is the SKU / PLU / barcode VERBATIM as printed.\n"
    "- VAT breakdown: include one entry per RATE that appears on the receipt.\n"
    "  Sum of `tax_breakdown[*].amount` should equal top-level `tax`.\n"
    "  Reverse-charge invoice with 0% VAT: emit `tax_breakdown: []` and set\n"
    "  `reverse_charge: true`.\n"
    "- `tax_rate` per line is OPTIONAL — only set when actually printed per-line.\n"
    "- `buyer_tax_id` is YOUR organization's VAT/Org printed AS the buyer.\n"
    "- HAND-MADE MARKS ON A ROW (pen/pencil, added AFTER printing). A receipt is\n"
    "  paper and people draw on it. If a row is struck through, circled, ticked,\n"
    "  or has handwriting on/beside it:\n"
    "    * STILL transcribe the row at its PRINTED values. NEVER drop it, never\n"
    "      zero its amount, never adjust the total to 'fix' the arithmetic. The\n"
    "      print is what the paper says; the mark is a SEPARATE fact ABOUT it.\n"
    "      Dropping a struck row destroys the strongest human signal on the\n"
    "      receipt AND still reconciles — so nothing can detect the loss.\n"
    "    * Set that line's `annotation` to what you SEE: struck_through |\n"
    "      circled | checked | handwritten_note.\n"
    "    * Report the MARK, NEVER a guess at what it MEANS. You cannot know if a\n"
    "      struck row was returned, refunded, voided, or just ticked off — the\n"
    "      user is asked and decides. Do not encode an interpretation.\n"
    "    * Put handwriting on/beside the row VERBATIM in `annotation_note`.\n"
    '    * A pen strike CROSSES the characters and corrupts them ("10X21MM" can\n'
    '      read as "TOX21MM"). Read THROUGH the line, prefer the reading that\n'
    "      fits the item, and mark the row struck rather than transcribing the\n"
    "      pen damage as the product name.\n"
    "    * ONLY for marks made BY HAND after printing. A PRINTED strikethrough of\n"
    "      a was-price beside a now-price is a DISCOUNT, NOT an annotation.\n"
    "\n"
    "STRUCTURED REFUSAL (load-bearing):\n"
    "If you genuinely CANNOT extract the receipt, do NOT respond in prose. Return:\n"
    '  {"error": "<unreadable|not_a_receipt>",\n'
    '   "reason": "<one short English sentence>",\n'
    '   "suggested_action": "<one short English sentence the user can act on>"}\n'
    "Choose the error value carefully — they get OPPOSITE answers:\n"
    '  - "unreadable" = it IS a receipt/invoice but you cannot read it: blurry,\n'
    "    too dark, cut off, a script you don't recognize. The user needs to send\n"
    "    a better photo.\n"
    '  - "not_a_receipt" = the image is perfectly legible and simply is not a\n'
    "    receipt or invoice: a product, a lock, packaging, a screenshot, a\n"
    "    landscape, a document of some other kind. The user does NOT need a\n"
    "    better photo — they may have meant to file it somewhere else entirely.\n"
    "    Say what the image actually SHOWS in `reason`; that is what makes it\n"
    "    filable.\n"
    "Examples:\n"
    '  - {"error": "unreadable", "reason": "Photo is too blurry to read line items.", "suggested_action": "Retake the photo flat under good light."}\n'
    '  - {"error": "not_a_receipt", "reason": "This is a photo of a padlock, not a receipt.", "suggested_action": "Tell me which project or knowledge base it belongs to."}\n'
    '  - {"error": "not_a_receipt", "reason": "This is a screenshot of a chat conversation.", "suggested_action": "Tell me where to file it, or send the receipt itself."}\n'
    '  - "Receipt is partially cut off — the total is missing." / "Retake the photo with the full receipt in frame."\n'
    '  - "Receipt is in a script I can\'t recognize." / "Add merchant and total manually via /finance."'
)

_IMAGE_EXTS = frozenset({".jpg", ".jpeg", ".png", ".heic", ".webp"})  # arch:deterministic — image format capabilities of the receipt vision pipeline; mirrors raw_watcher._IMAGE_EXTS


def _flatten_identifier(text: str) -> str:
    """Uppercase, alphanumerics only — the comparison form for identifiers.

    Printed article codes carry no meaning to normalise toward, but OCR and the
    model disagree freely about the spaces and stray marks AROUND them
    (``CMP3855411 ANOD`` vs ``CMP3855411ANOD`` vs ``[CMP3855411ANOD``).
    Comparing the flattened forms keeps a real character difference visible
    while ignoring separators neither reader is reliable about.
    """
    return re.sub(r"[^0-9A-Z]", "", (text or "").upper())


def _best_attested_window(
    code: str, haystacks: list[str], *, slack: int,
) -> tuple[str, float]:
    """Closest substring of any OCR line to ``code``. Returns ``(window, ratio)``.

    A SUBSTRING search, not a token match, and that is the load-bearing choice:
    the printed code is routinely glued to a neighbouring column or prefixed by
    a stray mark in the transcript (``TCMP873395AANOD``, ``[UCMP873395AANOD``),
    so a token comparison scores the artifact and a substring window scores the
    code. ``slack`` widens the window either side of ``len(code)`` so a
    dropped or doubled character can still be recovered.

    Pure — no I/O, no Tesseract. Returns ``("", 0.0)`` when nothing matches.
    """
    target = _flatten_identifier(code)
    if not target or not haystacks:
        return "", 0.0
    n = len(target)
    best_window, best_ratio = "", 0.0
    for hay in haystacks:
        for length in range(max(4, n - slack), n + slack + 1):
            for i in range(0, len(hay) - length + 1):
                window = hay[i:i + length]
                ratio = SequenceMatcher(None, target, window).ratio()
                if ratio > best_ratio:
                    best_window, best_ratio = window, ratio
    return best_window, best_ratio
_PDF_EXTS = frozenset({".pdf"})  # arch:deterministic — capability surface of the PDF receipt extractor; receipt-pdf file-type spec authoritatively declares the list, this is the matching engine-side gate

# ── ISO 4217 minor-unit precision ──
# Most currencies use 2 decimal places. The exceptions are real and matter
# for reconciliation tolerance: a JPY receipt with `total: "1500"` and
# items summing to `1500` should reconcile within 1 yen, NOT 0.02 yen
# (which would trip on every non-integer rounding from FX conversion).
# Mirrors the UI-side currency.ts table — keep them in sync.
_ZERO_DECIMAL_CURRENCIES = frozenset({  # arch:deterministic — ISO 4217 minor-unit table for the totals reconciliation tolerance lookup
    "JPY", "KRW", "HUF", "CLP", "ISK", "PYG", "TWD", "VND", "XAF", "XOF",
})
_THREE_DECIMAL_CURRENCIES = frozenset({  # arch:deterministic — ISO 4217 minor-unit table for the totals reconciliation tolerance lookup
    "BHD", "JOD", "KWD", "OMR", "TND", "IQD", "LYD",
})


def _currency_tolerance(code: str, default: float = 0.02) -> float:
    """Reconciliation tolerance for a currency code.

    Returns ``1`` for zero-decimal currencies (JPY/KRW/etc.), ``0.005``
    for three-decimal currencies (BHD/JOD/etc.), and the caller-provided
    default (typically ``0.02``) for everything else. Empty / unknown
    codes get the default so misread receipts don't false-flag on the
    tolerance check alone.
    """
    upper = (code or "").strip().upper()
    if upper in _ZERO_DECIMAL_CURRENCIES:
        return 1.0
    if upper in _THREE_DECIMAL_CURRENCIES:
        return 0.005
    return default


# ── Structural-line safety filter (Rule 15 step b) ──────────────────────
# Lever 1 is the SOURCE fix: _FALLBACK_PROMPT (the "LINE ITEMS ARE PURCHASED
# PRODUCTS ONLY" rule, ~lines 204-222) tells the vision model NOT to extract
# total/tax/payment rows as line items. Weak local models ignore prompt rules,
# so this deterministic net is the validation gate (Rule 15 step b) that
# catches the Bauhaus-class failure: a payment provider ("Resursbank")
# transcribed as a 109.00 line item, inflating the item sum and breaking
# reconciliation. Applied in _build_draft — to model-extracted items ONLY.
# correct_draft (user edits) is authoritative and is NEVER filtered.

# Distinctive payment-rail / card brand names. A line whose description
# contains one of these as a WORD is a payment row regardless of amount —
# these brand names essentially never appear in a real product description.
_PAYMENT_PROVIDER_TOKENS = frozenset({  # arch:deterministic — payment-rail/card brands, never product names
    "resursbank", "klarna", "swish", "vipps", "mobilepay", "qliro",
    "ideal", "paypal", "mastercard", "maestro", "amex",
})
# Generic total/summary words. Dropped ONLY when the WHOLE description is
# exactly one of these AND the line amount repeats the total — substring or
# amount-blind matching would wrongly drop a product named "Total" or "Netto".
_TOTAL_EXACT_TOKENS = frozenset({  # arch:deterministic — total/summary row labels (multilingual)
    "total", "totalt", "totalsumma", "summa", "sum", "att betala",
    "amount due", "balance", "grand total", "subtotal", "delsumma",
    "netto", "brutto", "gesamt", "importe total", "totale", "total a pagar",
})
# Generic tax words. Dropped ONLY when the whole description matches AND the
# amount repeats the top-level tax.
_TAX_EXACT_TOKENS = frozenset({  # arch:deterministic — VAT/tax row labels (multilingual)
    "moms", "vat", "mwst", "tva", "iva", "btw", "gst", "sales tax",
})
# Generic payment words (not distinctive brands). Dropped ONLY when the whole
# description matches AND the amount repeats the total (tendered amount).
_GENERIC_PAYMENT_EXACT_TOKENS = frozenset({  # arch:deterministic — generic payment-method labels (multilingual)
    "kortköp", "kortkop", "kort", "betalkort", "kontokort", "kontant",
    "kortbetalning", "cash", "card", "visa",
})
# Word-split that keeps Nordic + Latin diacritics so "kortköp" stays one word.
_STRUCTURAL_WORD_RE = re.compile(r"[a-zäöåüéèáíóúñç]+")


def _amounts_close(a: str, b: str, *, tolerance: float = 0.02) -> bool:
    """True iff two normalized amount strings are within ``tolerance``."""
    from decimal import Decimal, InvalidOperation

    try:
        return abs(Decimal(a or "0") - Decimal(b or "0")) <= Decimal(str(tolerance))
    except (InvalidOperation, ValueError):
        return False


def _classify_extracted_line(
    description: str, amount: str, *, total: str, tax: str,
) -> str:
    """Classify a model-extracted line: 'product' | 'payment' | 'structural' | 'tax'.

    Conservative — defaults to 'product' (keep). Multi-signal gates so a real
    product named "Total" or a "Klarna gift card" is far less likely to drop:
      * a distinctive payment-rail/card brand as a WORD → 'payment' (amount-blind);
      * a whole-description generic total word + amount≈total → 'structural';
      * a whole-description generic tax word + amount≈tax → 'tax';
      * a whole-description generic payment word + amount≈total → 'payment'.
    """
    norm = (description or "").strip().lower()
    if not norm:
        return "product"  # nothing to judge — keep it
    words = set(_STRUCTURAL_WORD_RE.findall(norm))
    if words & _PAYMENT_PROVIDER_TOKENS:
        return "payment"
    has_total = bool(total) and total != "0.00"
    has_tax = bool(tax) and tax != "0.00"
    if norm in _TOTAL_EXACT_TOKENS and has_total and _amounts_close(amount, total):
        return "structural"
    if norm in _TAX_EXACT_TOKENS and has_tax and _amounts_close(amount, tax):
        return "tax"
    if norm in _GENERIC_PAYMENT_EXACT_TOKENS and has_total and _amounts_close(amount, total):
        return "payment"
    return "product"


def _filter_structural_line_items(
    items: list[LineItem], *, total: str, tax: str,
) -> tuple[list[LineItem], list[str]]:
    """Drop model-extracted total/tax/payment-repeat lines.

    Returns ``(kept_items, dropped_descriptions)``. Never strips EVERY line —
    if the model returned only structural-looking rows we keep them as-is
    (dropping all would lose the receipt; the user reviews the draft).
    """
    if not items:
        return items, []
    keep: list[LineItem] = []
    dropped: list[str] = []
    for it in items:
        kind = _classify_extracted_line(
            it.description, it.amount, total=total, tax=tax,
        )
        if kind == "product":
            keep.append(it)
        else:
            dropped.append((it.description or "").strip() or "(blank)")
    if not keep:
        return items, []  # everything looked structural — don't lose the receipt
    return keep, dropped


# Quality gate for auto-creating new merchants from receipt extractions.
# Conservative — refuses noise and LLM error markers but accepts any
# reasonable real-world merchant name (Latin, CJK, Cyrillic, hybrid).
# Stricter rules belong in the merchant-resolve skill YAML; these are the
# floor (Rule 12: pure noise filter, no domain strategy).
_AUTO_CREATE_NOISE_MARKERS = frozenset({  # arch:deterministic — known LLM-error markers
    "n/a", "na", "none", "null", "tbd", "unknown",
    "unreadable", "unclear", "(unreadable)", "(unclear)",
    "merchant", "vendor", "store",
})


def _is_auto_createable_merchant(raw: str) -> bool:
    """Quality gate for auto-creating a merchant from a receipt extraction.

    Returns True iff the raw text:
      - has at least 3 characters after strip
      - contains at least one alphabetic character (any script)
      - is NOT a known noise marker / placeholder
      - is NOT a pure number / phone-number-shaped string

    The bar is intentionally low — for personal finance a duplicate is
    cheap (mergeable later) but a missed merchant is friction.
    """
    text = (raw or "").strip()
    if len(text) < 3:
        return False
    if text.lower() in _AUTO_CREATE_NOISE_MARKERS:
        return False
    if not any(ch.isalpha() for ch in text):
        # Pure digits / punctuation → almost certainly not a merchant name
        return False
    # Reject runs of digits that dominate the string (likely transaction
    # number captured as merchant name by mistake).
    digit_share = sum(1 for ch in text if ch.isdigit()) / len(text)
    if digit_share > 0.6:
        return False
    return True


def _normalize_name_for_match(text: str) -> str:
    """Lowercase + collapse to space-joined alphanumeric tokens.

    ``'Romanas Wolfsborg'`` / ``'romanas-wolfsborg'`` / ``' ROMANAS  Wolfsborg '``
    all normalize to ``'romanas wolfsborg'`` — so the buyer-detector's equality
    check is robust to slug-vs-display punctuation and whitespace differences.
    Unicode-aware via ``str.casefold()`` + ``\\w`` (matches diacritics).
    """
    tokens = re.findall(r"\w+", (text or "").casefold(), flags=re.UNICODE)
    return " ".join(tokens)


def _merchant_is_buyer_name(merchant_raw: str, user_name: str) -> bool:
    """High-precision detector: True iff the extracted merchant IS the buyer.

    The canonical failure (Elgiganten, 2026-06-17): a formal invoice prints the
    CUSTOMER ("Faktureras till: Romanas Wolfsborg") more prominently than the
    issuing "Butik" seller, and a weak vision model grabs the customer name as
    the merchant. The vendor identity lands CORRECTLY in the adjacent fields
    (vendor_tax_id + vendor_address) — only ``merchant_raw`` is wrong.

    Match is an EXACT normalized full-name comparison against the user's own
    name (from USER.md). NO partial / token-subset matching — a real merchant
    that merely SHARES a token with the user's name ("Anderson's Hardware" for
    user "John Anderson") must NOT flag. A store whose ENTIRE name equals the
    user's name is essentially never a real vendor.

    Compares ``merchant_raw`` (the name the model read THIS pass) ONLY — NOT
    the resolved slug, which is preserved-from-first-pass during a re-read
    (``replace(rebuilt, merchant_slug=draft.merchant_slug)``). Comparing the
    stale slug would keep the flag set even after a re-read correctly reads the
    real vendor into ``merchant_raw``, defeating the re-extraction loop.

    Returns False when ``user_name`` is empty — no identity to compare against,
    so the flag never fires spuriously on vaults without a Name field.
    """
    user_norm = _normalize_name_for_match(user_name)
    if not user_norm:
        return False
    return _normalize_name_for_match(merchant_raw) == user_norm


# ────────────────────────────────────────────────────────────────────
# Result shape
# ────────────────────────────────────────────────────────────────────


# Closed enum of extraction failure modes. The string IS the protocol —
# Telegram intercept + watcher sidecar + activity event details all read
# this to produce actionable user messages and skill-school proposals.
# Adding a new kind is a deliberate change: extend this set, add a
# user-facing reason+action template, and update the e2e tests.
_FAILURE_KINDS = frozenset({  # arch:deterministic — closed enum tied 1:1 to the surfaces below
    "vision_call_failed",       # LLM raised (network, auth, timeout, content-policy refusal)
    "empty_response",           # LLM returned empty string or whitespace
    "no_json_found",            # response had NO opening {  — genuine prose / refusal
    "truncated",                # JSON opened but never closed — ran out of output tokens
    "json_decode_failed",       # found a balanced block but json.loads raised (malformed)
    "model_refused_unreadable", # model honored structured-refusal envelope (preferred)
    # The image is fine — it simply is not a receipt (a lock, product
    # packaging, a screenshot). Split out of model_refused_unreadable on
    # 2026-08-09 because the two need OPPOSITE answers: an unreadable
    # receipt wants a better photo, and a non-receipt wants FILING
    # somewhere else. Collapsed together, the pipeline told a user who had
    # twice said "this is not a receipt" to "send the original receipt
    # photo instead". Deliberately NOT in _PARSE_FAILURE_KINDS: re-reading
    # a photo of a lock with the strongest vision model, then band by band,
    # spends real money to reach the same answer.
    "not_a_receipt",
    "no_vision_model",          # no vision-capable model available (install the free default, `ollama pull gemma3:12b`)
    "pdf_no_text_layer",        # scanned PDF — no text layer (legacy: pre-OCR-ladder sidecars)
    # The render itself failed (renderer missing, damaged/encrypted file).
    # Distinct from pdf_no_text_layer ON PURPOSE: that code is stamped on
    # every receipt quarantined before the OCR ladder shipped, and reusing it
    # would rewrite the meaning of reasons already on disk.
    "pdf_render_failed",
    "pdf_text_call_failed",     # text LLM raised on PDF-derived text
    "ocr_text_call_failed",     # text LLM raised/timed-out on Tesseract OCR fallback text
    "file_read_failed",         # OSError reading the file
    "unsupported_filetype",     # extension not in _IMAGE_EXTS or _PDF_EXTS
})

# --- Structured-output parse helpers ------------------------------------
# The receipt extraction prompt asks for a single JSON object. Small local
# vision models (gemma3 etc.) read the receipt correctly but can run past
# the output-token cap on detailed receipts (multi-line merchant_raw, VAT
# breakdown, line items) — emitting valid JSON that is TRUNCATED before the
# closing brace. The helpers below distinguish that truncation from genuine
# prose, and salvage every COMPLETE top-level field so a long receipt still
# ingests instead of failing wholesale. Mirrors the 2026-05-29 cv_import fix.

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _strip_think_blocks(text: str) -> str:
    """Remove ``<think>...</think>`` reasoning blocks. Never raises."""
    return _THINK_BLOCK_RE.sub("", text or "")


def _clean_json_fences(text: str) -> str:
    """Strip ```json / ``` code fences. Mirrors the inline regex the parser used."""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _find_balanced_end(text: str, start: int) -> int:
    """Index AFTER the brace that closes the object/array opened at ``start``.

    STRING-AWARE: braces inside JSON string values (e.g. a ``merchant_raw``
    that contains a literal ``{``) don't mis-count depth. Returns ``-1`` when
    the structure never balances — the signature of truncated output.
    """
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return i + 1
    return -1


def _classify_receipt_parse_failure(output: str) -> str:
    """Why did parsing fail? ``no_object`` / ``truncated`` / ``malformed``.

    - ``no_object``  — no ``{`` at all (the model returned prose/refusal only).
    - ``truncated``  — an object opened but never balanced (ran out of tokens).
    - ``malformed``  — a balanced span exists but ``json.loads`` rejected it.

    ``truncated`` is NOT transient (a retry truncates again — raise the output
    cap or shorten the receipt), whereas ``malformed`` often clears on retry.
    """
    cleaned = _clean_json_fences(_strip_think_blocks(output or ""))
    start = cleaned.find("{")
    if start < 0:
        return "no_object"
    if _find_balanced_end(cleaned, start) < 0:
        return "truncated"
    return "malformed"


def _repair_truncated_receipt_json(output: str) -> dict | None:
    """Best-effort salvage of a TRUNCATED receipt JSON object.

    The receipt schema is a flat object — ``{"merchant_raw": ..., "total": ...,
    "line_items": [...], ...}`` — whose load-bearing fields (merchant, total,
    currency, date) come first. When generation is cut off mid-object, rewind
    (string-aware) to the last ``,`` that sits directly inside the top-level
    object (brace depth 1), drop the incomplete trailing field, and close the
    object. Recovers every COMPLETE top-level field; drops only the partial
    tail. Returns ``None`` when nothing complete exists or the salvage doesn't
    parse — caller then surfaces the ``truncated`` failure honestly.
    """
    cleaned = _clean_json_fences(_strip_think_blocks(output or ""))
    start = cleaned.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    last_top_comma = -1
    for i in range(start, len(cleaned)):
        c = cleaned[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return None  # actually balanced — caller shouldn't have salvaged
        elif c == "," and depth == 1:
            last_top_comma = i  # boundary of a complete top-level field
    if last_top_comma < 0:
        return None  # not even one complete top-level field finished
    candidate = cleaned[start:last_top_comma] + "}"
    try:
        parsed = json.loads(candidate)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) and parsed else None


def _merge_band_items(
    band_items: list[list[dict]], *, seam_window: int = 8,
    min_desc_similarity: float = 0.75,
) -> list[dict]:
    """Concatenate per-band line items, dropping seam duplicates.

    Consecutive bands overlap, so rows in the shared strip are read TWICE —
    once at band N's bottom, once at band N+1's top. At each band boundary,
    find the LONGEST run k ≤ ``seam_window`` such that the last k merged items
    match the next band's first k (normalized amount equal AND description
    similarity ≥ ``min_desc_similarity``), and drop those k from the next
    band's head. Matching is fuzzy because two independent reads of the same
    printed row rarely agree byte-for-byte. Legitimately repeated items are
    safe: dedup fires only at the seam, only on a CONTIGUOUS matching run,
    bounded by ``seam_window``. Pure function — deterministic, no LLM.
    """
    from difflib import SequenceMatcher

    def _key(entry: dict) -> tuple[str, str]:
        desc = " ".join(str(entry.get("description") or "").casefold().split())
        amount = _normalize_amount(entry.get("amount") or "0")
        return desc, amount

    # Below this length a single flipped character is a DIFFERENT product,
    # not a noisy re-read of the same one ("Row1"/"Row2" score 0.75;
    # "PLU 41"/"PLU 47" score 0.83). Short descriptions must match exactly.
    _FUZZY_MIN_LEN = 8

    def _same(a: tuple[str, str], b: tuple[str, str]) -> bool:
        if a[1] != b[1]:
            return False  # amounts must always agree exactly
        if a[0] == b[0]:
            return True
        if min(len(a[0]), len(b[0])) < _FUZZY_MIN_LEN:
            return False
        return SequenceMatcher(None, a[0], b[0]).ratio() >= min_desc_similarity

    merged: list[dict] = []
    for items in band_items:
        entries = [e for e in items if isinstance(e, dict)]
        if not merged:
            merged.extend(entries)
            continue
        limit = min(max(0, seam_window), len(merged), len(entries))
        drop = 0
        for k in range(limit, 0, -1):
            tail = [_key(e) for e in merged[-k:]]
            head = [_key(e) for e in entries[:k]]
            if all(_same(t, h) for t, h in zip(tail, head, strict=True)):
                drop = k
                break
        merged.extend(entries[drop:])
    return merged


@dataclass(frozen=True)
class ExtractionFailure:
    """Structured extraction failure carrying enough context to surface
    an honest user-facing reply AND drive SkillSchool's learning loop.

    Distinct from a plain ``error: str`` because the user-facing surfaces
    (Telegram reply, watcher quarantine sidecar, activity event details,
    /finance UI) need to differentiate "blurry photo, retake it" from
    "model refused, escalate tier" from "vision LLM is down, retry later".

    The ``kind`` is a closed enum (``_FAILURE_KINDS``). ``reason`` is a
    one-line English summary of what failed. ``suggested_action`` is the
    one-line English next-step the user can act on. ``raw_excerpt``
    carries the first 400 chars of the LLM response (when applicable)
    so a developer/healer can diagnose without re-running the call.
    """

    kind: str
    reason: str
    suggested_action: str
    raw_excerpt: str = ""
    # Call-level failures are retried (watcher + work queue) unless the
    # provider already classified the error as non-retryable: invalid key,
    # quota, unknown model, content policy, context window. Re-reading the
    # same file cannot change those.
    retryable: bool = True

    def __post_init__(self) -> None:
        if self.kind not in _FAILURE_KINDS:
            # Internal invariant: callers must use a known kind.
            # Raises only on programmer error, not user data — the
            # closed enum is the contract every consumer relies on.
            raise ValueError(
                f"ExtractionFailure.kind must be one of {sorted(_FAILURE_KINDS)}, "
                f"got {self.kind!r}"
            )

    def to_error_string(self) -> str:
        """One-line representation suitable for legacy single-string
        consumers (Telegram reply, watcher activity event). The
        ``kind:`` prefix lets newer consumers split on the first colon
        to recover the structured kind without breaking older readers.
        """
        return f"{self.kind}: {self.reason} Action: {self.suggested_action}"


def _provider_rejection(exc: BaseException, *, fail_kind: str) -> ExtractionFailure | None:
    """A non-retryable provider rejection, or None for the transient path.

    An invalid API key (and the other ``LLMError.retryable is False``
    reasons) used to be logged with ``log.exception``. The error-log
    forwarder then kept one active incident and the finance watcher
    called the provider again on every cycle. The key does not become
    valid by retrying. Surface the provider's own reason and let the
    watcher park the receipt.
    """
    if not is_terminal_provider_rejection(exc):
        return None
    reason = (exc.reason or "").strip() or "The model provider rejected the request."
    return ExtractionFailure(
        kind=fail_kind,
        reason=reason,
        suggested_action=(
            "This will not succeed until the cause above is fixed "
            "(Settings → LLM). Then move the receipt back into the finance inbox."
        ),
        raw_excerpt=str(exc)[:400],
        retryable=False,
    )


class IngestResult:
    """Lightweight result wrapper. Not a dataclass to keep this pure.

    On success: ``draft`` is set, ``error`` is empty, ``failure`` is None.
    On dedup: ``draft`` is the prior draft, ``deduplicated`` is True.
    On failure: ``error`` carries a single-string summary AND ``failure``
    carries the structured ``ExtractionFailure`` for callers that want
    to render an honest user-facing reply or feed SkillSchool.
    """

    __slots__ = ("draft", "deduplicated", "error", "failure", "drafts")

    def __init__(
        self,
        draft: TransactionDraft | None = None,
        *,
        deduplicated: bool = False,
        error: str = "",
        failure: ExtractionFailure | None = None,
        drafts: list[TransactionDraft] | None = None,
    ) -> None:
        # ``drafts`` (2026-08-16, multi-receipt): when ONE photo held several
        # receipts and was split, every resulting draft — ``draft`` is the
        # first for backward compatibility with every single-draft consumer.
        # A single-receipt result has ``drafts == [draft]``.
        self.drafts: list[TransactionDraft] = (
            list(drafts) if drafts else ([draft] if draft is not None else [])
        )
        self.draft = draft if draft is not None else (self.drafts[0] if self.drafts else None)
        self.deduplicated = deduplicated
        # ``error`` is the legacy single-string surface; when a structured
        # ``failure`` is passed, we derive ``error`` from it so legacy
        # consumers keep working without changes.
        self.error = error or (failure.to_error_string() if failure else "")
        self.failure = failure

    @property
    def split(self) -> bool:
        """True when this result came from a multi-receipt split."""
        return len(self.drafts) > 1

    def to_dict(self) -> dict:
        if self.error or self.failure:
            base = {"ok": False, "error": self.error}
            if self.failure is not None:
                base["failure_kind"] = self.failure.kind
                base["failure_reason"] = self.failure.reason
                base["suggested_action"] = self.failure.suggested_action
                if self.failure.raw_excerpt:
                    base["raw_excerpt"] = self.failure.raw_excerpt
            return base
        if self.draft is None:
            return {"ok": False, "error": "no_draft_produced"}
        out = {
            "ok": True,
            "draft_id": self.draft.draft_id,
            "merchant_raw": self.draft.merchant_raw,
            "merchant_slug": self.draft.merchant_slug,
            "total": self.draft.total,
            "currency": self.draft.currency,
            "item_count": len(self.draft.items),
            "audit_flags": list(self.draft.audit_flags),
            "deduplicated": self.deduplicated,
        }
        if self.split:
            out["split"] = True
            out["draft_ids"] = [d.draft_id for d in self.drafts]
        return out


class SplitResult:
    """Result of a manual multi-receipt split (``ReceiptIngest.split_draft``).

    On success: ``drafts`` holds the N new drafts, ``parent_id`` the merged
    draft that was marked rejected. On refusal: ``error`` is a stable code
    and ``reason`` a sentence the UI can show; the parent is untouched.
    """

    __slots__ = ("drafts", "parent_id", "parent_rejected", "error", "reason", "status")

    def __init__(
        self, drafts: list | None = None, *, parent_id: str = "",
        parent_rejected: bool = False, error: str = "", reason: str = "",
        status: str = "",
    ) -> None:
        self.drafts = list(drafts or [])
        self.parent_id = parent_id
        self.parent_rejected = parent_rejected
        self.error = error
        self.reason = reason
        self.status = status

    def to_dict(self) -> dict:
        if self.error:
            return {"ok": False, "error": self.error, "reason": self.reason, "status": self.status}
        # `drafts` may hold TransactionDraft (split children) or a ledger
        # Transaction (the parent restored by unsplit) — same identity, two
        # field names.
        def _id(d: Any) -> str:
            return str(getattr(d, "draft_id", "") or getattr(d, "txn_id", "") or "")
        return {
            "ok": True,
            "parent_id": self.parent_id,
            "parent_rejected": self.parent_rejected,
            "count": len(self.drafts),
            "draft_ids": [_id(d) for d in self.drafts],
            "drafts": [
                {"draft_id": _id(d), "merchant_raw": getattr(d, "merchant_raw", "") or "",
                 "merchant_slug": d.merchant_slug, "total": d.total, "currency": d.currency}
                for d in self.drafts
            ],
        }


class ReextractResult:
    """Result of a user-triggered draft re-extraction. Mirrors IngestResult.

    On success: ``draft`` is the rebuilt draft, ``error`` empty, ``failure``
    None — the pending markdown + ledger row are replaced in place (same
    ``draft_id``). On a controlled error (not found, not a draft, source
    missing, ledger refused), ``error`` carries a closed-enum code the route
    maps to an HTTP status, with ``status`` set when the row exists but isn't
    a draft. On an extraction failure (the model couldn't re-read the file),
    ``failure`` carries the structured ``ExtractionFailure`` and the draft is
    left UNTOUCHED — a re-extract only ever improves, never destroys.
    """

    __slots__ = ("draft", "error", "failure", "status", "prior")

    def __init__(
        self,
        draft: TransactionDraft | None = None,
        *,
        error: str = "",
        failure: ExtractionFailure | None = None,
        status: str = "",
        prior: dict | None = None,
    ) -> None:
        self.draft = draft
        self.error = error or (failure.to_error_string() if failure else "")
        self.failure = failure
        # When ``error == "not_a_draft"`` this carries the row's actual status
        # so the route can tell the user "reopen it first" with the real state.
        self.status = status
        # Snapshot of the draft BEFORE the re-read (merchant/total/currency/
        # item_count) so the UI can render a before→after diff. None on
        # error/failure paths.
        self.prior = prior

    def to_dict(self) -> dict:
        if self.error or self.failure:
            base: dict = {"ok": False, "error": self.error}
            if self.status:
                base["status"] = self.status
            if self.failure is not None:
                base["failure_kind"] = self.failure.kind
                base["failure_reason"] = self.failure.reason
                base["suggested_action"] = self.failure.suggested_action
                if self.failure.raw_excerpt:
                    base["raw_excerpt"] = self.failure.raw_excerpt
            return base
        if self.draft is None:
            return {"ok": False, "error": "no_draft_produced"}
        out = {
            "ok": True,
            "draft_id": self.draft.draft_id,
            "merchant_raw": self.draft.merchant_raw,
            "merchant_slug": self.draft.merchant_slug,
            "total": self.draft.total,
            "currency": self.draft.currency,
            "item_count": len(self.draft.items),
            "audit_flags": list(self.draft.audit_flags),
        }
        if self.prior is not None:
            out["prior"] = self.prior
        return out


class AnnotationQuestionsResult:
    """The marked rows on a draft still waiting on the user.

    ``blocks_approval`` mirrors the skill YAML so the UI can say *why* the
    approve button is disabled instead of just disabling it.
    """

    __slots__ = ("questions", "blocks_approval", "error", "status")

    def __init__(
        self,
        *,
        questions: tuple = (),
        blocks_approval: bool = True,
        error: str = "",
        status: str = "",
    ) -> None:
        self.questions = questions
        self.blocks_approval = blocks_approval
        self.error = error
        self.status = status

    def to_dict(self) -> dict:
        if self.error:
            return {"ok": False, "error": self.error}
        return {
            "ok": True,
            "blocks_approval": self.blocks_approval,
            "status": self.status,
            "questions": [
                {
                    "item_id": q.item_id,
                    "description": q.description,
                    "amount": q.amount,
                    "currency": q.currency,
                    "annotation": q.annotation,
                    "annotation_note": q.annotation_note,
                    "question": q.question,
                    "evidence": q.evidence,
                    "verdict": q.verdict,
                    "known_kind": q.known_kind,
                    "options": [
                        {
                            "id": o.option_id,
                            "label": o.label,
                            "description": o.description,
                            "effect": o.effect,
                            "i18n_key": o.i18n_key,
                        }
                        for o in q.options
                    ],
                }
                for q in self.questions
            ],
            # Rule 20: a true count of what's waiting, not a page length.
            "total": len(self.questions),
            "has_more": False,
        }


# How long one Ollama /api/tags answer is reused while resolving the free
# receipt model. A folder of receipts must not probe the daemon per file.
_FREE_VISION_PROBE_TTL_S = 30.0  # arch:deterministic — probe reuse window, not a quality threshold
# After the free pin's call fails, skip it for a while so the next receipt
# in the same folder does not pay another doomed local attempt.
_FREE_PIN_UNUSABLE_TTL_S = 600.0  # arch:deterministic — cooldown after a call that could not run, not a quality threshold


def _bare_ollama_model(model: str) -> str:
    """``ollama/gemma3:27b`` and ``gemma3:27b`` → ``gemma3:27b``.

    A non-Ollama id (``anthropic/claude-…``) is returned unchanged so the
    caller can reject it: this helper does not strip every provider prefix.
    """
    text = (model or "").strip()
    if text.lower().startswith("ollama/"):
        return text.split("/", 1)[1].strip()
    return text


def _is_local_vision_model(model: str | None) -> bool:
    """True for an Ollama model name, including a bare tag.

    ``_normalize_vision_model`` treats a name with no provider prefix as
    Ollama. Empty means "the active provider", which is not local just
    because a free model exists somewhere.
    """
    text = (model or "").strip().lower()
    if not text:
        return False
    if text.startswith("ollama/"):
        return True
    return "/" not in text


def _call_failure_reason(exc: Exception, *, model: str | None, what: str) -> str:
    """The sentence the user sees when a receipt model call raises.

    Names the model and the error the provider actually returned. A guessed
    cause ("unreachable, bad key, or refused") hides an out-of-memory load
    and a rejected request behind the same words.
    """
    detail = str(exc).strip()
    used = getattr(exc, "model", None) or model or ""
    where = f" Model: {used}." if used else ""
    reason = f"{what} ({type(exc).__name__}).{where}"
    if detail and detail not in reason:
        reason = f"{reason} {detail[:300]}"
    return reason


# ────────────────────────────────────────────────────────────────────
# Engine
# ────────────────────────────────────────────────────────────────────
class ReceiptIngest:
    """Single-file receipt → TransactionDraft pipeline.

    Test fixture pattern: pass a stub LLM that returns a known JSON string
    via ``complete()`` / ``complete_vision()``. The merchant resolver and
    ledger can be in-memory (db=None). Writer is required (writes the draft
    markdown) — use a temp-dir-backed VaultWriter in tests.
    """

    def __init__(
        self,
        llm: LLMProvider,
        merchants: MerchantResolver,
        writer: VaultWriter,
        ledger: FinanceLedger | None = None,
        *,
        skill_loader: SkillLoader | None = None,
        currency_precision: float = 0.02,
        vault_paths: VaultPaths | None = None,
        suggestions: object | None = None,
        work_queue: object | None = None,
        model_router: object | None = None,
    ) -> None:
        self._llm = llm
        self._merchants = merchants
        self._writer = writer
        self._ledger = ledger
        self._skill_loader = skill_loader
        # Persistent work queue (Rule 6 / PRD P9). When wired, a vision call
        # that TIMES OUT enqueues a ``receipt_reextract`` retry so a transient
        # slow-model stall no longer freezes a corrupted draft forever — the
        # retry drains when the LLM is healthy again. None = no-op (tests /
        # legacy boot): a timeout then just keeps the first pass as before.
        self._work_queue = work_queue
        # True only while this engine is executing a work-queue retry. Gates
        # the timeout→enqueue path so a retry that times out again RAISES (the
        # queue owns re-scheduling) instead of stacking another enqueue.
        self._called_from_queue = False
        # Local-mode flag, post-injected from main.py (``ingest._local_mode =
        # settings.llm.mode == "local"``). Drives ``_llm_timeout`` — local
        # vision models (esp. gemma3:27b spilling to CPU on a 16GB GPU) need a
        # far more generous timeout than a cloud call. Also gates the
        # ``ollama.receipt_vision_model`` pin: local mode always uses it;
        # cloud mode uses it only when that free model is installed (so a
        # receipt is not billed) and otherwise keeps the paid cloud vision
        # model. Defaults False so tests and cloud installs get the tight
        # cloud budget.
        self._local_mode = False
        # (bare name, monotonic timestamp, installed?) for the free-model
        # probe. One /api/tags call per burst, not one per receipt.
        self._free_vision_probe: tuple[str, float, bool] | None = None
        # monotonic deadline. While it is in the future, cloud mode does not
        # send another receipt at the free pin that just failed to run.
        self._free_pin_unusable_until: float = 0.0
        # Same cooldown per local model. A Receipt slot stuck on a model that
        # cannot load (gemma3:27b beside the resident chat model) is skipped
        # for the next few receipts instead of failing each photo the same way.
        self._unusable_until: dict[str, float] = {}
        # ModelRouter, post-injected from main.py (``ingest._model_router =
        # model_router``). Lets receipt extraction honor the user-choosable
        # ``receipt`` task-assignment slot (any model — local Ollama OR a cloud
        # vision model, routed cross-provider by the RoutingProvider facade).
        # None = no slot routing (tests / legacy boot) → falls back to the
        # models.yaml pin / provider default.
        self._model_router = model_router
        # Default tolerance — used as the fallback when the receipt's
        # currency is unknown / not in the precision table. Per-currency
        # tolerance computed in `_currency_tolerance()`.
        self._currency_precision = currency_precision
        # ``vault_paths`` is optional so existing test fixtures keep working
        # without a paths resolver. When wired, the engine moves originals
        # out of ``finance/inbox/`` and into ``finance/library/YYYY-MM/`` so
        # the inbox stays empty regardless of the user's review pace.
        self._vault_paths = vault_paths
        # SuggestionEngine is post-injected from main.py because it depends
        # on the ProjectService that's wired AFTER ReceiptIngest construction.
        # Setter pattern: ``ingest._suggestions = SuggestionEngine(...)``.
        # Annotated as ``object`` to avoid the circular import at type-check
        # time. None disables auto-suggest entirely; the user can still
        # trigger suggestions from the API/CLI.
        self._suggestions = suggestions
        # Phase 4 second-brain — knowledge graph for merchant entity
        # registration. Post-injected from main.py because the graph is
        # built AFTER ReceiptIngest construction. None = no-op (legacy
        # boot paths and tests). When wired, every auto-created merchant
        # is also registered in the EntityRegistry as an `organization`
        # so the merchant page on the wiki shows recent transactions
        # AND existing wiki entities resolve via the registry's fuzzy
        # matcher (same slug = same node, no duplicates).
        self._graph: object | None = None
        # ActivityLogger — post-injected from main.py. None = no-op
        # (legacy boot paths and tests). When wired, the ingest happy
        # path AND the silently-swallowed DB-failure paths emit events
        # to ``/api/activity/recent`` so the dashboard sees what
        # happened even when SQLite-backed observability surfaces are
        # locked out. This closes the "every observability surface
        # was itself one of the silently-failed substrates" failure
        # mode identified 2026-04-29 (BAUHAUS receipt — 4 silent DB
        # failures, 0 dashboard signals). The activity logger writes
        # to an in-memory buffer first, so even when the DB is locked
        # the events are visible at /api/activity/recent.
        self._activity: object | None = None
        # VaultReader — post-injected from main.py (``ingest._reader = vault``).
        # None = no-op (tests / legacy boot). Used ONLY by
        # ``repair_draft_discounts`` to read a draft from its durable pending
        # markdown (the source of truth for a draft) so an in-place discount
        # repair re-syncs the ledger on write without re-reading the receipt
        # image. Also read by ``_resolve_user_name`` for the merchant-is-buyer
        # detector. Every other path takes the draft from the ledger.
        self._reader: Any = None
        # Cached owner name from USER.md, resolved lazily by
        # ``_resolve_user_name`` for the merchant-is-buyer detector. ``None`` =
        # not yet read; ``""`` = read but no usable Name field (a valid cached
        # result — identity rarely changes mid-session).
        self._user_name_cache: str | None = None

    # ────────────────────────────────────────────────────────────────────
    # Public API
    # ────────────────────────────────────────────────────────────────────
    @property
    def privacy_withheld(self) -> bool:
        return getattr(self._ledger, "privacy_withheld", False) is True

    async def private_receipt(self, source: str, digest: str = "") -> bool:
        if self.privacy_withheld:
            return True
        if getattr(self._ledger, "privacy_filtered", False) is True:
            return await self._ledger.private_receipt(source, digest)
        return False

    async def ingest(
        self, path: Path, *, source_logical_path: str = "",
        _split_depth: int = 0, _split_flags: tuple[str, ...] = (),
    ) -> IngestResult:
        """Process one receipt file. Never raises.

        ``_split_depth`` / ``_split_flags`` are internal: set by
        ``_maybe_split_multi_receipt`` when it recurses on a CROP, so the
        crop is never re-detected and carries its ``split_from_multi_receipt``
        lineage flag. Callers never pass them.
        """
        if (await self.private_receipt(str(path))
                or (source_logical_path and await self.private_receipt(source_logical_path))):
            return IngestResult(error="strictly_private")
        try:
            if not path.exists() or not path.is_file():
                return IngestResult(error=f"file_not_found: {path}")

            ext = path.suffix.lower()
            if ext not in _IMAGE_EXTS and ext not in _PDF_EXTS:
                return IngestResult(error=f"unsupported_filetype: {ext}")

            # 1. Hash for idempotent dedup
            content_hash = self._hash_file(path)
            if await self.private_receipt(str(path), content_hash):
                return IngestResult(error="strictly_private")

            # 2. Check ledger for existing transaction with this hash
            if self._ledger is not None:
                existing = await self._find_existing_by_hash(content_hash)
                if existing is not None:
                    # Original is already attached to the prior draft/transaction
                    # in finance/library/. The duplicate copy in inbox/ would
                    # otherwise sit there forever — clean it up so the inbox
                    # stays empty (Rule #1: vault layout matches user mental
                    # model; receipts belong "with" their transaction, not in
                    # a generic drop zone).
                    await self.record_photo_move(
                        source_logical_path, existing.source_file, existing.draft_id,
                    )
                    if self._vault_paths is not None and source_logical_path:
                        try:
                            remove_inbox_duplicate(
                                self._vault_paths,
                                source_logical_path=source_logical_path,
                            )
                        except Exception:
                            log.exception(
                                "dedup cleanup failed for %s", source_logical_path,
                            )
                    return IngestResult(
                        draft=existing,
                        deduplicated=True,
                    )

            # 2.5. Multi-receipt split (2026-08-16). ONE photo can hold
            # several receipts; the extractor's schema is ONE receipt, so it
            # would merge them into one merchant + one total (caught only as
            # totals_mismatch). Detect first; on a CONFIDENT count >= 2, crop
            # each receipt to its own file beside the original and recurse —
            # every stage below then runs per receipt, unchanged. Uncertain
            # never splits: the draft is kept whole and stamped so the card
            # can offer "Split image" (a wrong split costs a receipt; a missed
            # one costs a click). ``_split_depth`` guards the recursion: a
            # CROP is never re-detected.
            split_flags: list[str] = []
            if ext in _IMAGE_EXTS and not _split_depth:
                split_result = await self._maybe_split_multi_receipt(
                    path, ext, content_hash=content_hash,
                    source_logical_path=source_logical_path,
                )
                if isinstance(split_result, IngestResult):
                    return split_result
                split_flags = split_result  # flags for the single-draft path

            # 3. Run extraction → structured JSON OR a structured failure.
            # The new contract (2026-05-29) returns ExtractionFailure with a
            # closed-enum kind + reason + suggested_action; we surface that
            # directly in IngestResult so the Telegram intercept, watcher,
            # and activity event all carry the honest diagnostic instead of
            # the opaque legacy "extraction_failed" string.
            # Honor the YAML receipt-vision-model knob on first pass too, so a
            # configured stronger model routes ALL receipt ingestion (not just
            # re-extract). Empty default = provider's general vision routing.
            first_pass_model = self._resolve_receipt_vision_model()
            extracted = await self._extract(
                path, ext, model=(first_pass_model or None),
            )
            if isinstance(extracted, ExtractionFailure):
                self._emit_activity(
                    action="receipt_extraction_failed",
                    summary=(
                        f"Receipt extraction failed for "
                        f"{getattr(path, 'name', str(path))}: "
                        f"{extracted.kind}: {extracted.reason}"
                    ),
                    details={
                        "filename": getattr(path, "name", str(path)),
                        "failure_kind": extracted.kind,
                        "failure_reason": extracted.reason,
                        "suggested_action": extracted.suggested_action,
                        "raw_excerpt": extracted.raw_excerpt,
                        "source_logical_path": source_logical_path,
                    },
                    # High importance — every extraction failure earns a
                    # top-of-feed signal because the user's photo did not
                    # produce a draft AND we now carry a concrete
                    # actionable next step. This is the architectural
                    # commitment from feedback_main_agent_orchestrator.md:
                    # on gap, surface explicit fix instructions, never
                    # silent generic fallback.
                    importance="high",
                )
                return IngestResult(failure=extracted)

            # How many line items did the model ACTUALLY read (before the
            # builder synthesises a single fallback line)? Zero items on a
            # receipt with a real total is the trouble signal that drives the
            # completeness re-extraction in step 6.5.
            _raw_items = extracted.get("line_items") or extracted.get("items") or []
            first_pass_item_count = len(_raw_items) if isinstance(_raw_items, list) else 0

            # 4. Build draft
            draft_id = _new_txn_id()
            draft = self._build_draft(
                draft_id=draft_id,
                extracted=extracted,
                source_file=source_logical_path or str(path),
                content_hash=content_hash,
            )

            # 5. Resolve merchant + record alias if new
            #
            # Three-tier resolution:
            #   1. Existing canonical match → use that slug
            #   2. No match BUT merchant_raw passes the auto-create quality
            #      gate → upsert a new canonical merchant from the receipt
            #      and stamp the draft with `merchant_auto_created` so the
            #      user can see it was inferred (and rename if wrong)
            #   3. Fails the quality gate → leave merchant_slug empty,
            #      surface as `unreadable_merchant` in audit_flags
            draft, extra_audit_flags = await self._bind_merchant(draft, inferred=True)

            # 5.a. Verify article codes against what OCR actually read. A
            # misread SKU looks exactly as authoritative as a correct one, so
            # this is the only layer that can tell them apart.
            if ext in _IMAGE_EXTS:
                draft, code_flags = self._verify_item_codes(draft, path)
                extra_audit_flags.extend(code_flags)

            # 6. Validate + assign audit flags (merging in any merchant
            # resolution flags from step 5). _validate recomputes from scratch,
            # so preserve builder-stamped flags (structural_lines_dropped) that
            # it can't recompute.
            # Multi-receipt lineage / suspicion (step 2.5) joins the
            # merchant-resolution flags in `extra_audit_flags` — the ONE list
            # every later recompute (`_validate` after discount repair, after
            # re-extraction) re-merges. Appending to `flags` directly here
            # would be dropped by the first recompute (measured: the first
            # child of a split lost its lineage to `discount_sign_corrected`).
            for _sf in (*split_flags, *_split_flags):
                if _sf not in extra_audit_flags:
                    extra_audit_flags.append(_sf)
            builder_stamped = list(draft.audit_flags or ())
            flags = self._validate(draft)
            flags.extend(extra_audit_flags)
            for _bf in builder_stamped:
                if _bf not in flags:
                    flags.append(_bf)

            # 6.a. Deterministic discount-sign repair (Rule 15 step b —
            # validate/correct at the service layer). When totals don't
            # reconcile because a discount/promo row was transcribed as a
            # POSITIVE line item, and flipping exactly one line to negative
            # reconciles to the printed total, flip it + mark the correction.
            # Runs BEFORE the re-extraction step so a successful repair clears
            # totals_mismatch and avoids a wasted hint-guided re-read.
            if _DISCOUNT_SIGN_REPAIR_ENABLED and "totals_mismatch" in flags:
                repaired = self._repair_discount_signs(draft)
                if repaired is not None:
                    draft = repaired
                    # Totals reconcile now → recompute flags (drops
                    # totals_mismatch) and re-merge the merchant-resolution
                    # flags from step 5 that _validate can't recompute.
                    flags = self._validate(draft)
                    flags.extend(extra_audit_flags)
                    flags.append("discount_sign_corrected")

            # Skill-driven duplicate detection — reads dedup_rules from
            # transaction-audit/config/audit.yaml. Each matching rule
            # appends an audit flag formatted with the existing
            # transaction's id, so the user can click through at /finance.
            dupe_flags = await self._check_duplicates(draft)
            flags.extend(dupe_flags)
            if flags:
                draft = replace(draft, audit_flags=tuple(flags))

            # 6.5. Conditional re-extraction. Two trouble classes, ONE extra
            # LLM call at most (no loop):
            #   A) merchant has user hints AND the first pass shows currency/
            #      reconciliation trouble (F2, 2026-05-29);
            #   B) the first pass read ZERO line items on a receipt with a
            #      real total — re-read with the completeness directive
            #      (2026-06-06, the "read all items" fix).
            # Failure keeps the first-pass draft — re-extraction only ever
            # improves, never regresses.
            draft = await self._maybe_reextract_with_hints(
                draft=draft,
                path=path,
                ext=ext,
                content_hash=content_hash,
                source_logical_path=source_logical_path,
                first_pass_flags=flags,
                first_pass_item_count=first_pass_item_count,
            )

            # 6.5b. Reconcile-guided correction loop. If the line items STILL
            # don't add up to the printed total, re-read with the specific
            # discrepancy fed back (printed total = ground truth) so the model
            # fixes the misread amounts instead of re-guessing blind.
            if "totals_mismatch" in (draft.audit_flags or ()):
                draft = await self._reconcile_correction_loop(
                    draft=draft, path=path, ext=ext, content_hash=content_hash,
                )

            # 6.6. Honesty flag — if the receipt had a real total but we STILL
            # have only the synthesised merchant=total fallback line (the model
            # read no items AND the completeness re-read couldn't recover any),
            # surface ``no_line_items_read`` so the user knows to review/add the
            # items rather than trust a single fabricated line. Gated on
            # ``first_pass_item_count == 0`` so a legitimately single-item
            # receipt (where the model genuinely returned one row) is never
            # falsely flagged.
            if first_pass_item_count == 0 and self._items_look_synthesized(draft):
                existing = list(draft.audit_flags or ())
                if "no_line_items_read" not in existing:
                    draft = replace(
                        draft, audit_flags=tuple(existing + ["no_line_items_read"]),
                    )

            # 7. Move original out of inbox into library/ before persisting
            # so the draft's source_file points at the canonical attachment
            # location from the very first read. The helper is idempotent +
            # never raises — failure leaves the original in place and the
            # draft records the inbox path (the photo endpoint searches both
            # locations, so the user always sees the receipt).
            if self._vault_paths is not None and source_logical_path:
                try:
                    new_logical = attach_receipt_to_library(
                        self._vault_paths,
                        source_logical_path=source_logical_path,
                        source_physical_path=path,
                        draft_id=draft.draft_id,
                        txn_date=draft.txn_date,
                    )
                    if new_logical and new_logical != draft.source_file:
                        draft = replace(draft, source_file=new_logical)
                except Exception:
                    log.exception(
                        "attach failed for draft %s — leaving source in inbox",
                        draft.draft_id,
                    )
                await self.record_photo_move(
                    source_logical_path, draft.source_file, draft.draft_id,
                )

            # 8. Persist (markdown + ledger row at draft status)
            write_draft(self._writer, draft)
            ledger_persisted = await self._persist_draft_to_ledger(draft)

            # 9. Categorize + attribute — GUARANTEED completion (Rule 10/15d).
            # Layer A (deterministic merchant default + history) runs in ~10ms;
            # Layer B (LLM categorize per line) is bounded at ~5-15s. The user's
            # draft is already visible by the time this returns — categorization
            # lands shortly after via the persistent work queue and the UI's
            # auto-poll picks it up. Routing through the queue (instead of a
            # fire-and-forget task) is what makes it GUARANTEED: a durable,
            # deduplicated ``finance_suggest`` job survives a restart mid-call,
            # defers while the LLM is unhealthy, and retries on failure — closing
            # the gap where a transient blip left categories silently empty.
            # Gated on ledger_persisted because suggest_all READS the ledger row.
            await self._schedule_suggestion(draft.draft_id, ledger_persisted)

            # 10. Emit a happy-path activity event ONLY if the ledger
            # row landed. When ``_persist_draft_to_ledger`` returns
            # False (typically SQLite ``OperationalError: database is
            # locked`` exceeding busy_timeout), it has already emitted
            # ``receipt_ledger_persist_failed`` at HIGH importance —
            # firing a misleading ``receipt_ingested`` "Ingested
            # receipt: …" event on top of that would put two
            # contradictory entries in the toaster + dashboard. The
            # 2026-04-29 BAUHAUS incident produced exactly that pattern
            # because the ledger silently swallowed the lock error and
            # returned "", so the caller proceeded as if everything
            # succeeded. With the re-raise + bool-return contract,
            # the user now sees the honest signal: high-importance
            # ledger-failure event, no contradictory happy-path event,
            # and the markdown draft survives on disk for the next
            # reconcile pass to recover.
            if ledger_persisted:
                self._emit_activity(
                    action="receipt_ingested",
                    summary=(
                        f"Ingested receipt: "
                        f"{draft.merchant_raw or '(unreadable merchant)'} "
                        f"{draft.total} {draft.currency}"
                    ),
                    details={
                        "draft_id": draft.draft_id,
                        "txn_date": draft.txn_date,
                        "merchant_raw": draft.merchant_raw,
                        "merchant_slug": draft.merchant_slug,
                        "total": draft.total,
                        "currency": draft.currency,
                        "audit_flags": list(draft.audit_flags or ()),
                        "source_file": draft.source_file,
                        "source_logical_path": source_logical_path,
                        "extraction_model": draft.extraction_model,
                    },
                    # Medium = surfaces in toaster + dashboard but doesn't
                    # demand attention. The user already saw the channel
                    # reply; this is the durable mirror to /api/activity.
                    importance="medium",
                )

            return IngestResult(draft=draft)
        except Exception as exc:
            rejected = _provider_rejection(exc, fail_kind="vision_call_failed")
            if rejected is not None:
                log.warning(
                    "Ingest rejected for %s: %s",
                    getattr(path, "name", path), rejected.reason,
                )
                self._emit_activity(
                    action="receipt_ingest_rejected",
                    summary=(
                        f"Receipt ingest stopped for "
                        f"{getattr(path, 'name', str(path))}: {rejected.reason}"
                    ),
                    details={
                        "path": str(path),
                        "source_logical_path": source_logical_path,
                        "error_type": type(exc).__name__,
                        "error": rejected.reason[:240],
                    },
                    importance="high",
                )
                return IngestResult(
                    error=rejected.to_error_string(), failure=rejected,
                )
            log.exception("Ingest failed for %s", path)
            self._emit_activity(
                action="receipt_ingest_crashed",
                summary=(
                    f"Receipt ingest crashed for "
                    f"{getattr(path, 'name', str(path))}: "
                    f"{type(exc).__name__}"
                ),
                details={
                    "path": str(path),
                    "source_logical_path": source_logical_path,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:240],
                },
                # High because the user-facing surface (the channel
                # adapter that called us) sees the error string but
                # nothing else does — a crashed ingest is a real
                # incident worth a top-of-feed signal.
                importance="high",
            )
            return IngestResult(error=f"unexpected: {type(exc).__name__}: {exc}")

    def _configured_receipt_vision_pin(self) -> str:
        """``ollama.receipt_vision_model`` from models.yaml, or ``""``.

        The raw configured string (``gemma3:12b`` or ``ollama/gemma3:12b``).
        Does not apply the local/cloud gate — callers do. Never raises.
        """
        if self._skill_loader is None:
            return ""
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "model-routing", "models.yaml",
            )
        except Exception:
            return ""
        if not isinstance(cfg, dict):
            return ""
        ollama = cfg.get("ollama")
        if not isinstance(ollama, dict):
            return ""
        value = ollama.get("receipt_vision_model")
        return value.strip() if isinstance(value, str) else ""

    def _free_local_receipt_model_ready(self, model: str) -> bool:
        """True when ``model`` is an Ollama tag that ``/api/tags`` lists.

        A cloud id (``anthropic/…``) is never "ready" — this probe is only
        the free local default. Never raises. The answer is reused for
        ``_FREE_VISION_PROBE_TTL_S`` so a folder of receipts does not probe
        Ollama once per file.
        """
        bare = _bare_ollama_model(model)
        if not bare or "/" in bare:
            return False
        now = time.monotonic()
        cached = self._free_vision_probe
        if (
            cached is not None
            and cached[0] == bare
            and (now - cached[1]) < _FREE_VISION_PROBE_TTL_S
        ):
            return cached[2]
        installed = False
        try:
            from agntspace.llm.factory import _installed_ollama_models

            installed = bare in {name for name, _size in _installed_ollama_models()}
        except Exception:
            log.debug("free receipt vision probe failed", exc_info=True)
            installed = False
        self._free_vision_probe = (bare, now, installed)
        return installed

    def free_vision_default_status(self) -> dict[str, object]:
        """The free receipt-vision default, for the picker and failure hints.

        ``model`` is the bare Ollama tag (``gemma3:12b``). ``installed`` is
        whether Ollama has it right now. ``command`` is the pull command.
        Empty model when the pin is unset or names a cloud provider.
        Never raises.
        """
        pin = self._configured_receipt_vision_pin()
        bare = _bare_ollama_model(pin)
        if not bare or "/" in bare:
            return {"model": "", "installed": False, "command": ""}
        return {
            "model": bare,
            "installed": self._free_local_receipt_model_ready(pin),
            "command": f"ollama pull {bare}",
        }

    def _free_receipt_install_hint(self) -> str:
        """Pull command for the configured free model, or the shipped default."""
        command = self.free_vision_default_status().get("command")
        if isinstance(command, str) and command.strip():
            return command.strip()
        return "ollama pull gemma3"

    def _resolve_receipt_vision_model(self) -> str:
        """The receipt-extraction vision model, or "" to inherit.

        Precedence (highest first):
          1. The user-choosable ``receipt`` task-assignment SLOT, via the
             injected ModelRouter. May be ANY model — a local Ollama model OR a
             cloud vision model (e.g. ``anthropic/claude-opus-4-8``), which the
             RoutingProvider facade routes cross-provider. Honored only when
             per-task routing is enabled AND the slot isn't ``auto``
             (``assigned_model_for`` returns None otherwise).
          2. ``ollama.receipt_vision_model`` from ``models.yaml`` — the free
             local default (shipped: gemma3:12b). Local mode always uses it.
             Cloud mode uses it only when that model is installed, so a
             receipt photo is read on this machine and not billed. When it
             is not installed, cloud keeps the paid vision model rather than
             sending the call at a name Ollama does not have. When the pin
             is installed but its call cannot run (it does not fit, or the
             request is rejected), cloud also keeps the paid reader for a
             short cooldown — see ``_alternate_receipt_model``.
          3. "" → the provider's general vision routing applies.
        Never raises.
        """
        # 1. User's slot choice (None when routing is off / slot is auto).
        router = self._model_router
        assigned = None
        if router is not None:
            try:
                assigned = router.assigned_model_for(slot="receipt")
            except Exception:
                assigned = None
        if assigned and not self._model_unusable(assigned):
            return assigned
        if assigned:
            log.info(
                "Receipt model %s could not run recently; trying the next reader",
                assigned,
            )
        pin = self._configured_receipt_vision_pin()
        if not pin:
            return ""
        # 2. Free local default. Local mode keeps the pin even when it is
        # not installed yet — the call fails with the pull command, which
        # is the only reader available. Cloud mode uses it only when present,
        # and skips it for a cooldown after a call that could not run.
        if self._local_mode:
            return pin
        if self._free_pin_unusable():
            log.info(
                "Free receipt model could not run recently; using the paid vision model",
            )
            return ""
        if self._free_local_receipt_model_ready(pin):
            log.info("Receipt reading will use the free local vision model %s", pin)
            return pin
        return ""

    def _free_pin_unusable(self) -> bool:
        return time.monotonic() < self._free_pin_unusable_until

    def _mark_free_pin_unusable(self) -> None:
        self._free_pin_unusable_until = time.monotonic() + _FREE_PIN_UNUSABLE_TTL_S

    def _model_unusable(self, model: str | None) -> bool:
        """True when this local model failed a receipt call in the last few minutes."""
        key = self._normalize_vision_model(model) or ""
        if not key or not _is_local_vision_model(key):
            return False
        pin = self._normalize_vision_model(self._configured_receipt_vision_pin()) or ""
        if key == pin and self._free_pin_unusable():
            return True
        return time.monotonic() < self._unusable_until.get(key, 0.0)

    def _mark_model_unusable(self, model: str | None) -> None:
        key = self._normalize_vision_model(model) or ""
        if not key or not _is_local_vision_model(key):
            return
        self._unusable_until[key] = time.monotonic() + _FREE_PIN_UNUSABLE_TTL_S
        pin = self._normalize_vision_model(self._configured_receipt_vision_pin()) or ""
        if key == pin:
            self._mark_free_pin_unusable()

    def _alternate_receipt_model(self, failed: str | None) -> str | None:
        """The next reader after ``failed`` could not run.

        A model id, ``""`` for the paid cloud reader, or None to stop.
        The free pin is next when this attempt was a different model and
        the pin can run. Cloud mode then uses the paid reader. Local mode
        stops after the pin. A failed paid model is not replaced with a
        different paid model.
        """
        if not _is_local_vision_model(failed):
            return None
        pin = self._normalize_vision_model(self._configured_receipt_vision_pin()) or ""
        failed_norm = self._normalize_vision_model(failed) or ""
        if (
            pin
            and pin != failed_norm
            and _is_local_vision_model(pin)
            and not self._model_unusable(pin)
            and (self._local_mode or self._free_local_receipt_model_ready(pin))
        ):
            return pin
        if self._local_mode:
            return None
        return ""

    def _note_receipt_reader_switch(
        self, failed: str | None, nxt: str, *, kind: str, reason: str,
    ) -> None:
        """Say which reader will try this receipt after a call could not run."""
        self._mark_model_unusable(failed)
        if nxt == "":
            log.warning(
                "Receipt model %s could not run (%s: %s) — reading with the paid model",
                failed, kind, (reason or "")[:200],
            )
            self._emit_activity(
                action="receipt_vision_paid_fallback",
                summary=(
                    f"Receipt model {failed or 'local'} could not run this receipt. "
                    "Reading it with the paid model instead."
                ),
                details={
                    "model": failed or "",
                    "failure_kind": kind,
                    "reason": (reason or "")[:400],
                },
                importance="medium",
            )
            return
        log.warning(
            "Receipt model %s could not run (%s: %s) — reading with %s",
            failed, kind, (reason or "")[:200], nxt,
        )
        self._emit_activity(
            action="receipt_vision_reader_switch",
            summary=(
                f"Receipt model {failed or 'local'} could not run this receipt. "
                f"Reading it with {nxt} instead."
            ),
            details={
                "model": failed or "",
                "next": nxt,
                "failure_kind": kind,
                "reason": (reason or "")[:400],
            },
            importance="medium",
        )

    def _llm_timeout(self, op: str, *, model: str | None = None) -> float:
        """Per-operation LLM timeout (seconds). Local vision models are slow —
        gemma3:27b spilling to CPU on a 16GB GPU can take minutes on a dense
        receipt — so local gets a generous budget while cloud fails fast and
        the work queue retries. A free local model called from cloud mode
        gets the local budget too: the 90s cloud cap would time it out.
        Mirrors ``KnowledgeBaseService._llm_timeout``.
        """
        # operation → (local_seconds, cloud_seconds)
        budget = {
            "receipt_vision": (300, 90),
            "receipt_text": (240, 90),
        }
        loc, cld = budget.get(op, (300, 120))
        local = self._local_mode or _is_local_vision_model(model)
        return float(loc if local else cld)

    def _resolve_item_code_verification(self) -> tuple[bool, int, float, int, tuple[int, ...]]:
        """Item-code verification config. Returns
        ``(enabled, min_len, min_similarity, length_slack, zooms)``.
        Defaults mirror the shipped YAML. Never raises.
        """
        enabled, min_len, min_sim, slack, zooms = True, 6, 0.85, 2, (1, 2)
        if self._skill_loader is None:
            return enabled, min_len, min_sim, slack, zooms
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return enabled, min_len, min_sim, slack, zooms
        block = cfg.get("item_code_verification") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return enabled, min_len, min_sim, slack, zooms
        enabled = bool(block.get("enabled", enabled))
        ml = block.get("min_len", min_len)
        if isinstance(ml, int) and ml >= 1:
            min_len = ml
        ms = block.get("min_similarity", min_sim)
        try:
            ms_f = float(ms)
            if 0.0 <= ms_f <= 1.0:
                min_sim = ms_f
        except (TypeError, ValueError):
            pass
        sl = block.get("length_slack", slack)
        if isinstance(sl, int) and sl >= 0:
            slack = sl
        zs = block.get("zooms")
        if isinstance(zs, list) and zs:
            parsed = tuple(int(z) for z in zs if isinstance(z, int) and z >= 1)
            if parsed:
                zooms = parsed
        return enabled, min_len, min_sim, slack, zooms

    def _verify_item_codes(
        self, draft: TransactionDraft, path: Path,
    ) -> tuple[TransactionDraft, list[str]]:
        """Check every extracted ``item_code`` against what OCR actually read.

        Rule 16 at the service layer (Rule 15 step b). An article number carries
        no meaning to reason from, so a vision model that misreads one produces
        a string that looks exactly as authoritative as a correct one — and on
        a real invoice it emitted ``CMP873359SANOD`` and ``CMP3885411ANOD``,
        neither of which appeared in ANY reading of the paper at any zoom.

        The rule is deliberately narrow: a code the OCR pool ATTESTS is kept
        untouched; a code attested nowhere, but within ``min_similarity`` of a
        window that IS attested, is replaced by the attested string. That only
        ever substitutes characters someone actually read off the paper — it
        never invents, and it never "corrects" a code the transcript confirms.
        Anything with no close match is left alone and flagged
        ``item_code_unverified`` rather than silently blessed.

        Returns ``(draft, flags)``. Never raises — verification is a
        cross-check, never load-bearing.
        """
        flags: list[str] = []
        try:
            enabled, min_len, min_sim, slack, zooms = self._resolve_item_code_verification()
            if not enabled:
                return draft, flags
            items = list(draft.items or ())
            targets = [
                it for it in items
                if len(_flatten_identifier(getattr(it, "item_code", "") or "")) >= min_len
            ]
            if not targets:
                return draft, flags

            from agntspace.llm.ocr import available_langs, multi_zoom_lines

            _, _, pref_langs, _, _ = self._resolve_ocr_grounding()
            installed = set(available_langs())
            lang = "+".join([lg for lg in pref_langs if lg in installed]) or None
            haystacks = multi_zoom_lines(path, zooms=zooms, lang=lang)
            if not haystacks:
                return draft, flags

            attested = set(haystacks)

            def _is_attested(flat: str) -> bool:
                return any(flat in hay for hay in attested)

            corrected = 0
            unverified = 0
            new_items = []
            for it in items:
                raw_code = getattr(it, "item_code", "") or ""
                flat = _flatten_identifier(raw_code)
                if len(flat) < min_len:
                    new_items.append(it)
                    continue
                if _is_attested(flat):
                    new_items.append(it)
                    continue
                window, ratio = _best_attested_window(flat, haystacks, slack=slack)
                if window and ratio >= min_sim and window != flat:
                    log.info(
                        "item_code %r not attested by OCR — adopting read %r (sim=%.3f)",
                        raw_code, window, ratio,
                    )
                    new_items.append(replace(it, item_code=window))
                    corrected += 1
                else:
                    new_items.append(it)
                    unverified += 1
            if corrected:
                draft = replace(draft, items=tuple(new_items))
                flags.append("item_code_corrected")
            if unverified:
                flags.append("item_code_unverified")
        except Exception:
            log.debug("item-code verification failed (non-fatal)", exc_info=True)
        return draft, flags

    async def _bind_merchant(
        self, draft: TransactionDraft, *, inferred: bool,
    ) -> tuple[TransactionDraft, list[str]]:
        """Bind a draft to a canonical merchant. Returns ``(draft, flags)``.

        Three-tier resolution:
          1. Existing canonical match → use that slug (and record the receipt's
             spelling as an alias, and seed a missing tax_id).
          2. No match BUT ``merchant_raw`` passes the auto-create quality gate
             → upsert a new canonical merchant + register it in the graph.
          3. Fails the gate → leave ``merchant_slug`` as-is; ``_validate``
             surfaces ``unreadable_merchant``.

        ``inferred`` — True when the NAME came from extraction (stamp
        ``merchant_auto_created`` on an auto-create, so the user can see the
        binding was guessed); False when the user typed it (their own words are
        not an inference). That flag is the only difference between the two
        callers, and it is load-bearing: ``reextract_draft`` uses it to decide
        whether it may re-bind.

        Consolidated 2026-07-28 from THREE copies of this logic — ingest step 5
        (inline), the user-correction path, and a re-extract that had none and
        so pinned whatever the first pass guessed. Two implementations of
        "which merchant is this" is how a re-read that correctly fixed the NAME
        still left the draft attached to the misread merchant. Never raises —
        every step is fail-soft, matching the correction path's contract.
        """
        extra_audit_flags: list[str] = []
        raw = (draft.merchant_raw or "").strip()
        if not raw or self._merchants is None:
            return draft, extra_audit_flags

        try:
            match = await self._merchants.resolve(raw)
        except Exception:
            log.debug("merchant resolve failed", exc_info=True)
            return draft, extra_audit_flags

        if match is not None:
            draft = replace(draft, merchant_slug=match.merchant_slug)
            if raw.lower() != match.canonical_name.lower() and raw not in match.aliases:
                try:
                    await self._merchants.add_alias(match.merchant_slug, raw)
                except Exception:
                    log.debug("merchant add_alias failed", exc_info=True)
            # Observed tax_id on the receipt → persist on the merchant if
            # absent. Idempotent observation (won't overwrite an existing one
            # — see upsert_merchant docs).
            if draft.vendor_tax_id and not match.tax_id:
                try:
                    await self._merchants.upsert_merchant(
                        slug=match.merchant_slug,
                        canonical_name=match.canonical_name,
                        tax_id=draft.vendor_tax_id,
                    )
                except Exception:
                    log.debug("merchant tax_id seed failed", exc_info=True)
            return draft, extra_audit_flags

        if not _is_auto_createable_merchant(raw):
            return draft, extra_audit_flags

        # First sight of this merchant — auto-create a canonical entry.
        # Personal-finance scope: the receipt itself is the user signal,
        # duplicates can be merged later. The vendor_tax_id (if extracted)
        # seeds the persistent merchant identity for cross-receipt validation.
        new_slug = ""
        try:
            new_slug = await self._merchants.upsert_merchant(
                canonical_name=raw, tax_id=draft.vendor_tax_id,
            )
        except Exception:
            log.debug("merchant upsert failed", exc_info=True)
        if not new_slug:
            # upsert returned empty (e.g. canonical_name blank after strip) —
            # leave the slug alone rather than inventing a binding.
            return draft, extra_audit_flags

        draft = replace(draft, merchant_slug=new_slug)
        if inferred:
            extra_audit_flags.append("merchant_auto_created")
        log.info(
            "Auto-created merchant %r → slug=%s (inferred=%s)",
            raw, new_slug, inferred,
        )
        # Phase 4 second-brain — register the new merchant in the
        # EntityRegistry as an `organization`. If an existing wiki entity
        # matches by name (fuzzy via the registry's existing matcher), they
        # share one slug = one graph node, automatic dedup. If not, a new
        # `organization` node appears in the graph and the user can merge
        # later via the existing /graph/merge-proposals flow.
        self._register_merchant_entity(new_slug, raw, aliases=[])
        return draft, extra_audit_flags

    def _resolve_vision_upscale(self) -> tuple[bool, int, int]:
        """Vision-payload upscale config from ``receipt-ingest/extraction.yaml``.

        Returns ``(enabled, below_px, max_upscale)``. Defaults mirror the
        shipped YAML (1600px / 2x — deliberately a smaller cap than the OCR
        path, because every extra pixel here is billed as image tokens).
        Never raises.
        """
        enabled, below_px, max_upscale = True, 1600, 2
        if self._skill_loader is None:
            return enabled, below_px, max_upscale
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return enabled, below_px, max_upscale
        block = cfg.get("vision_upscale") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return enabled, below_px, max_upscale
        enabled = bool(block.get("enabled", enabled))
        bp = block.get("below_px", below_px)
        if isinstance(bp, int) and bp >= 0:
            below_px = bp
        mu = block.get("max_upscale", max_upscale)
        if isinstance(mu, int) and mu >= 1:
            max_upscale = mu
        return enabled, below_px, max_upscale

    def _resolve_output_budget(self) -> tuple[int, int]:
        """``(base_max_tokens, retry_max_tokens)`` from
        ``extraction.yaml::output_budget``.

        ``base_max_tokens`` is the budget for every normal extraction call.
        ``retry_max_tokens`` is the raised budget for ONE same-model retry
        after a ``truncated`` parse failure — the model read the receipt fine,
        the JSON just didn't fit, so re-asking with more output room is the
        cheapest possible fix. ``retry ≤ base`` disables the retry. Defaults
        ``(4096, 8192)``. Never raises.
        """
        base, retry = 4096, 8192
        if self._skill_loader is None:
            return base, retry
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return base, retry
        block = cfg.get("output_budget") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return base, retry
        b = block.get("base_max_tokens", base)
        if isinstance(b, int) and b >= 512:
            base = b
        r = block.get("retry_max_tokens", retry)
        if isinstance(r, int) and r >= 0:
            retry = r
        return base, retry

    def _resolve_escalation_enabled(self) -> bool:
        """Hard-failure model escalation switch from
        ``extraction.yaml::escalation.enabled`` (default True): after a
        parse-level failure, retry ONCE with the strongest installed vision
        model when it differs from the one that just failed. Never raises.
        """
        enabled = True
        if self._skill_loader is None:
            return enabled
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return enabled
        block = cfg.get("escalation") if isinstance(cfg, dict) else None
        if isinstance(block, dict) and "enabled" in block:
            enabled = bool(block["enabled"])
        return enabled

    def _resolve_segmented(self) -> dict:
        """Segmented-extraction config from ``extraction.yaml::segmented``,
        merged over defaults. Keys: ``enabled``, the reactive triggers
        (``min_aspect`` / ``min_ocr_lines``), the proactive triggers
        (``proactive_min_aspect`` / ``proactive_min_ocr_lines``), band
        geometry (``band_aspect`` / ``overlap_ratio`` / ``max_bands``), the
        per-band output budget, seam-merge tuning, and the two prompt
        templates (empty string = built-in fallback). Never raises.
        """
        defaults: dict = {
            "enabled": True,
            "auto_crop": True,
            "crop_text_min_conf": 60.0,
            "crop_text_min_words": 12,
            "min_aspect": 2.4,
            "min_ocr_lines": 40,
            "proactive_min_aspect": 3.2,
            "proactive_min_ocr_lines": 60,
            "min_items_for_long": 5,
            "band_aspect": 1.35,
            "overlap_ratio": 0.14,
            "max_bands": 6,
            # 16384, not 3072: a reasoning model spends part of the ceiling
            # thinking before it emits a character, and a dense band that runs
            # out returns an EMPTY completion rather than truncated JSON. See
            # the measured note in ``extraction.yaml::segmented``.
            "per_band_max_tokens": 16384,
            "min_band_coverage": 0.5,
            "seam_window": 8,
            "min_desc_similarity": 0.75,
            "header_directive": "",
            "band_prompt": "",
        }
        if self._skill_loader is None:
            return defaults
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return defaults
        block = cfg.get("segmented") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return defaults
        out = dict(defaults)
        out["enabled"] = bool(block.get("enabled", out["enabled"]))
        out["auto_crop"] = bool(block.get("auto_crop", out["auto_crop"]))
        for key in (
            "min_aspect", "proactive_min_aspect", "band_aspect",
            "overlap_ratio", "min_desc_similarity", "crop_text_min_conf",
            "min_band_coverage",
        ):
            try:
                val = float(block.get(key, out[key]))
            except (TypeError, ValueError):
                continue
            if val > 0:
                out[key] = val
        for key in (
            "min_ocr_lines", "proactive_min_ocr_lines", "max_bands",
            "per_band_max_tokens", "seam_window", "min_items_for_long",
            "crop_text_min_words",
        ):
            val = block.get(key, out[key])
            if isinstance(val, int) and val > 0:
                out[key] = val
        for key in ("header_directive", "band_prompt"):
            val = block.get(key)
            if isinstance(val, str) and val.strip():
                out[key] = val
        return out

    def _resolve_ocr_grounding(self) -> tuple[bool, int, list[str], int, int]:
        """OCR-grounding config from ``receipt-ingest/config/extraction.yaml``.

        Returns ``(enabled, min_chars, preferred_langs, upscale_below_px,
        max_upscale)``. Safe defaults when the skill loader is missing or the
        YAML is malformed: enabled, a 24-char floor, ``["swe", "eng"]``
        preference, and the measured 1600px/4x upscale (see the YAML comment —
        below that width the fine print is not misread, it is simply absent
        from the transcript). Never raises.
        """
        enabled, min_chars, langs = True, 24, ["swe", "eng"]
        upscale_below_px, max_upscale = 1600, 4
        if self._skill_loader is None:
            return enabled, min_chars, langs, upscale_below_px, max_upscale
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return enabled, min_chars, langs, upscale_below_px, max_upscale
        block = cfg.get("ocr_grounding") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return enabled, min_chars, langs, upscale_below_px, max_upscale
        enabled = bool(block.get("enabled", enabled))
        mc = block.get("min_chars", min_chars)
        if isinstance(mc, int) and mc >= 0:
            min_chars = mc
        pl = block.get("preferred_langs")
        if isinstance(pl, list) and all(isinstance(x, str) for x in pl):
            langs = [x.strip() for x in pl if x.strip()]
        ub = block.get("upscale_below_px", upscale_below_px)
        if isinstance(ub, int) and ub >= 0:
            upscale_below_px = ub
        mu = block.get("max_upscale", max_upscale)
        if isinstance(mu, int) and mu >= 1:
            max_upscale = mu
        return enabled, min_chars, langs, upscale_below_px, max_upscale

    def _resolve_max_receipt_age_years(self) -> int:
        """Max plausible receipt age in years (default 3). A receipt dated more
        than this far in the past is flagged ``implausible_past_date``. Read
        from ``extraction.yaml``; never raises.
        """
        default = 3
        if self._skill_loader is None:
            return default
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return default
        val = cfg.get("max_receipt_age_years") if isinstance(cfg, dict) else None
        return val if isinstance(val, int) and val > 0 else default

    def _resolve_max_line_items(self) -> int:
        """Max line items the extractor captures before it summarizes the rest
        by category (default 50). ``_validate`` uses this to decide whether a
        line-items total mismatch is trustworthy: BELOW the cap the items are
        COMPLETE and must reconcile; AT/ABOVE it they may be truncated, so a
        self-consistent header is allowed to vouch for the total instead. Read
        from ``extraction.yaml``; never raises.
        """
        default = 50
        if self._skill_loader is None:
            return default
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return default
        val = cfg.get("max_line_items") if isinstance(cfg, dict) else None
        return val if isinstance(val, int) and val > 0 else default

    def _resolve_orientation(self) -> tuple[bool, float]:
        """``(enabled, min_gain)`` for receipt auto-orientation, from
        ``extraction.yaml::orientation``. Fail-open to ``(True, 1.5)``. Never
        raises. ``min_gain`` is how much more legible a rotated image must be
        (by OCR text score) than the original before the engine rotates it —
        guards against rotating an already-upright receipt.
        """
        enabled, min_gain = True, 1.5
        if self._skill_loader is None:
            return enabled, min_gain
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return enabled, min_gain
        block = cfg.get("orientation") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return enabled, min_gain
        if "enabled" in block:
            enabled = bool(block["enabled"])
        try:
            min_gain = float(block.get("min_gain", min_gain))
        except (TypeError, ValueError):
            pass
        return enabled, min_gain

    def _ocr_transcript_bytes(self, image_bytes: bytes) -> str:
        """OCR a straightened image given its bytes — used after auto-orientation
        so the grounding transcript matches what the vision model sees (the OCR
        helper takes a path, so write a short-lived temp file). Never raises.
        """
        import os
        import tempfile

        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(suffix=".jpg", prefix="agnt-ocr-")
            os.close(fd)
            Path(tmp).write_bytes(image_bytes)
            return self._ocr_transcript(Path(tmp))
        except Exception:
            return ""
        finally:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass

    def _ocr_lang(self) -> str | None:
        """The Tesseract language spec for this vault (e.g. ``"swe+eng"``), or
        ``None`` for Tesseract's default when no preferred pack is installed.

        Shared by the grounding transcript and the crop detector so both read
        the document with the same packs — the crop is decided by which words
        Tesseract resolves, and a word it misses is a word the crop may cut
        off. Never raises.
        """
        try:
            from agntspace.llm.ocr import available_langs

            _, _, pref_langs, _, _ = self._resolve_ocr_grounding()
            installed = set(available_langs())
            return "+".join([lg for lg in pref_langs if lg in installed]) or None
        except Exception:
            return None

    def _ocr_transcript(self, path: Path) -> str:
        """Deterministic Tesseract OCR of a receipt image, honoring the
        configured language preference (only packs actually installed are
        requested; falls back to the default model otherwise).

        Returns ``""`` when grounding is disabled, OCR is unavailable, or the
        text is below the min-chars floor. Never raises — OCR is an optional
        cross-check + last-resort fallback, never load-bearing.
        """
        enabled, min_chars, pref_langs, upscale_below, max_upscale = (
            self._resolve_ocr_grounding()
        )
        if not enabled:
            return ""
        try:
            from agntspace.llm.ocr import available_langs, extract_text

            installed = set(available_langs())
            lang = "+".join([lg for lg in pref_langs if lg in installed]) or None
            text = extract_text(
                path,
                lang=lang,
                upscale_below_px=upscale_below,
                max_upscale=max_upscale,
            )
        except Exception:
            log.debug("OCR transcript failed for %s", path, exc_info=True)
            return ""
        text = (text or "").strip()
        return text if len(text) >= min_chars else ""

    @staticmethod
    def _ground_prompt_with_ocr(prompt: str, ocr_text: str) -> str:
        """Append a raw OCR transcript to the receipt prompt as a CROSS-CHECK.

        The transcript is noisy (Tesseract on a phone photo), so for amounts,
        dates and row layout the model's own reading wins on conflict — the OCR
        is there to catch a hallucinated total/date, never to override what the
        model clearly sees.

        IDENTIFIER strings are the deliberate exception (2026-07-28, mareco-fix).
        A blanket "TRUST THE IMAGE" is wrong exactly where the vision model is
        the weaker reader: unfamiliar legal names and article codes, which it
        smooths into plausible-looking words. Measured on a real invoice — the
        transcript carried ``Marcco AB`` + ``CMP873395AANOD`` and the model
        emitted ``Marin Meco AB`` + ``CMP873359SANOD``, overriding correct
        evidence under this directive. Note the transcript was ALSO imperfect
        there, so it is not promoted to ground truth either: a disagreement on
        an identifier means neither reading is safe, and the instruction is to
        re-read that region rather than to pick a winner. Empty transcript →
        prompt unchanged.
        """
        if not ocr_text:
            return prompt
        return (
            f"{prompt}\n\n"
            "RAW OCR TRANSCRIPT (Tesseract — an INDEPENDENT, noisy second "
            "reading of the same document). Cross-check what you read against "
            "it:\n"
            "- AMOUNTS, DATES, ROW LAYOUT: the transcript garbles digits and "
            "drops rows. When it conflicts with what you clearly see, TRUST "
            "THE IMAGE.\n"
            "- IDENTIFIER STRINGS (the seller's legal name, article/item "
            "codes, tax, registration and invoice numbers): a disagreement "
            "here means NEITHER reading is safe. These strings are unfamiliar, "
            "and a plausible-looking name or code is exactly what a first-pass "
            "misreading produces. Go back to that region of the image and read "
            "it character by character before answering. Do NOT settle the "
            "conflict by preferring whichever reading looks more like a real "
            "word — the printed string often is not one.\n"
            "Never copy OCR garbage (mojibake, stray punctuation) into a "
            "field.\n"
            "<<<OCR\n"
            f"{ocr_text[:4000]}\n"
            "OCR>>>\n"
        )

    async def _extract_from_text(
        self,
        text: str,
        *,
        merchant_hints: str = "",
        completeness: bool = False,
        model: str | None = None,
        file_type_skill: str = "receipt-pdf",
        fail_kind: str = "pdf_text_call_failed",
        allow_paid_fallback: bool = True,
    ) -> dict | ExtractionFailure:
        """Run the multi-country receipt prompt over already-extracted TEXT.

        Shared by the digital-PDF path (pdfplumber text) and the OCR-text
        fallback (Tesseract transcript when a vision call fails/times out).
        The LLM call is bounded by ``_llm_timeout("receipt_text")``; a timeout
        or call failure returns an ``ExtractionFailure`` tagged with
        ``fail_kind`` (the caller decides whether to retry/enqueue). A timeout
        is marked in ``raw_excerpt`` so transient failures are distinguishable
        from hard ones. A local model that cannot run is retried on the free
        pin when that is a different installed tag, then on the paid reader
        in cloud mode.
        """
        from agntspace.llm.base import Message
        from agntspace.llm.provider import suppress_llm_failure_event

        if allow_paid_fallback and self._model_unusable(model):
            nxt = self._alternate_receipt_model(model)
            if nxt is not None:
                return await self._extract_from_text(
                    text,
                    merchant_hints=merchant_hints,
                    completeness=completeness,
                    model=nxt or None,
                    file_type_skill=file_type_skill,
                    fail_kind=fail_kind,
                    allow_paid_fallback=nxt != "",
                )
        will_retry = (
            allow_paid_fallback and self._alternate_receipt_model(model) is not None
        )

        messages: list = [Message(role="user", content=text[:32000])]  # 32k cap
        # First-pass exemplar pre-emption (Phase 3) — match approved lessons
        # against the PDF / OCR text when no merchant is known yet. Off by
        # default; folded into the merchant_hints envelope.
        hints = merchant_hints
        if not hints:
            fp_block = self._resolve_first_pass_exemplar_block(text)
            if fp_block:
                hints = fp_block
        prompt = self._receipt_prompt(
            file_type_skill, merchant_hints=hints, completeness=completeness,
        )
        # Output budget ladder (2026-08-04) — same principle as the image
        # path: a long invoice's JSON overruns the budget mid-object, and the
        # cheapest correct fix is to re-ask with more output room. The retry
        # fires ONLY on `truncated` (the model read it fine, the answer didn't
        # fit); every other failure returns immediately.
        base_tokens, retry_tokens = self._resolve_output_budget()
        timeout_s = self._llm_timeout("receipt_text", model=model)
        text_failure: ExtractionFailure | None = None
        try:
            with suppress_llm_failure_event() if will_retry else nullcontext():
                resp = await asyncio.wait_for(
                    self._llm.complete(
                        messages=messages,
                        system=prompt,
                        max_tokens=base_tokens,
                        temperature=0.1,
                        model=model,
                    ),
                    timeout=timeout_s,
                )
        except TimeoutError:
            log.warning("Text LLM call timed out (%ss)", timeout_s)
            text_failure = ExtractionFailure(
                kind=fail_kind,
                reason="Text extraction timed out (the model may be slow or offline).",
                suggested_action=(
                    "This retries automatically when the model is responsive; "
                    "or add this receipt manually via /finance."
                ),
                raw_excerpt="timeout:TimeoutError",
            )
        except Exception as exc:
            rejected = _provider_rejection(exc, fail_kind=fail_kind)
            if rejected is not None:
                log.warning("Text LLM call rejected (%s): %s", fail_kind, rejected.reason)
                return rejected
            log.exception("Text LLM call failed")
            text_failure = ExtractionFailure(
                kind=fail_kind,
                reason=_call_failure_reason(
                    exc, model=model, what="Text extraction call failed",
                ),
                suggested_action=(
                    "Check /llm status for that model. Re-send the receipt once "
                    "it can run, or add it manually via /finance."
                ),
                raw_excerpt=str(exc)[:400],
            )
        if text_failure is not None:
            nxt = self._alternate_receipt_model(model) if allow_paid_fallback else None
            if nxt is not None:
                self._note_receipt_reader_switch(
                    model, nxt, kind=text_failure.kind, reason=text_failure.reason,
                )
                return await self._extract_from_text(
                    text,
                    merchant_hints=merchant_hints,
                    completeness=completeness,
                    model=nxt or None,
                    file_type_skill=file_type_skill,
                    fail_kind=fail_kind,
                    allow_paid_fallback=nxt != "",
                )
            return text_failure
        parsed = self._handle_extracted_response(resp.content)
        if isinstance(parsed, dict):
            stamp_answered_model(parsed, getattr(resp, "model", ""), model)
        if (
            isinstance(parsed, ExtractionFailure)
            and parsed.kind == "truncated"
            and retry_tokens > base_tokens
        ):
            log.info(
                "text extraction truncated at %d output tokens — retrying at %d",
                base_tokens, retry_tokens,
            )
            try:
                resp2 = await asyncio.wait_for(
                    self._llm.complete(
                        messages=messages,
                        system=prompt,
                        max_tokens=retry_tokens,
                        temperature=0.1,
                        model=model,
                    ),
                    timeout=self._llm_timeout("receipt_text", model=model),
                )
            except Exception:
                log.debug("raised-budget text retry failed", exc_info=True)
                return parsed  # surface the ORIGINAL truncation, honestly
            retried = self._handle_extracted_response(resp2.content)
            if isinstance(retried, dict):
                return stamp_answered_model(
                    retried, getattr(resp2, "model", ""), model,
                )
            return retried if retried.kind != "truncated" else parsed
        return parsed

    @staticmethod
    def _is_transient_failure(failure: ExtractionFailure) -> bool:
        """A failure worth auto-retrying via the work queue: a timeout or an
        unreachable/failed model call. NOT a content refusal, a missing vision
        model (needs a user install), a parse error (re-reading the same
        image yields the same bad output), or a provider rejection the LLM
        layer already marked non-retryable (invalid key, quota, unknown model)."""
        if not getattr(failure, "retryable", True):
            return False
        return getattr(failure, "kind", "") in (
            "vision_call_failed", "ocr_text_call_failed", "pdf_text_call_failed",
        )

    def _maybe_enqueue_reextract_retry(
        self, draft: TransactionDraft, failure: ExtractionFailure,
    ) -> None:
        """Enqueue a ``receipt_reextract`` work-queue retry when a re-read FAILED
        TRANSIENTLY (timeout / unreachable model), so a corrupted draft doesn't
        sit frozen in Pending until the user notices. The job is ``needs_llm``,
        so it drains when the LLM is healthy again and re-reads with the
        strongest installed model. No-op when the queue isn't wired, we're
        already inside a queue retry, or the failure is non-transient.
        """
        if self._work_queue is None or self._called_from_queue:
            return
        if not self._is_transient_failure(failure):
            return
        try:
            asyncio.create_task(
                self._work_queue.enqueue(
                    "receipt_reextract",
                    {"draft_id": draft.draft_id, "reason": "timeout"},
                    max_attempts=5,
                    deduplicate=True,
                ),
            )
            log.info(
                "enqueued receipt_reextract retry for %s (%s)",
                draft.draft_id, failure.kind,
            )
        except Exception:
            log.debug(
                "failed to enqueue receipt_reextract for %s",
                draft.draft_id, exc_info=True,
            )

    def _resolve_escalation_model(self) -> str:
        """The model to retry a FAILED read with, or ``""`` for none.

        ``_resolve_strongest_vision_model`` ranks INSTALLED OLLAMA models — it
        has no notion of cloud tiers — so using it unconditionally escalates a
        cloud install DOWNWARD. Measured in production on 2026-08-05: a vault
        running ``openai/gpt-5.6-terra`` (already the top tier) logged
        ``failed (empty_response) — escalating to ollama/gemma3:27b`` three
        times, spending a call per attempt on a weaker model that the worker
        process could not even reach.

        Same gate as the ``ollama.receipt_vision_model`` pin one method down:
        an Ollama-ranked answer is only meaningful in local mode. In cloud mode
        there is no stronger local option, so return ``""`` and let the ladder
        move on to segmentation rather than burn a call.
        """
        if not self._local_mode:
            return ""
        return self._resolve_strongest_vision_model()

    def _resolve_strongest_vision_model(self) -> str:
        """The strongest installed Ollama vision model (``ollama/<name>``), or
        ``""``. Used to ESCALATE a troubled receipt re-read past the cheap
        VRAM-fitting auto-pick (gemma3:4b on a 16GB box) to the best model the
        user has installed (gemma3:27b). Low-volume receipts justify the spill.

        Returns ``""`` when no skill loader, Ollama unreachable, or no vision
        model installed — callers fall back to the configured receipt model or
        the provider's default routing. Never raises.
        """
        if self._skill_loader is None:
            return ""
        try:
            from agntspace.llm.factory import resolve_strongest_vision_model
            skills_dir = getattr(self._skill_loader, "skills_dir", None)
            return resolve_strongest_vision_model(skills_dir) or ""
        except Exception:
            return ""

    def _resolve_user_name(self) -> str:
        """The owner's full name from USER.md, or ``""`` when unavailable.

        Reads the ``- **Name**: <value>`` field. Skips unfilled placeholder
        values (``[Your name]``). Cached after first read — identity rarely
        changes mid-session, and the cache stores ``""`` for "read but no
        usable name" so a missing field isn't re-probed every receipt.

        Used ONLY by the merchant-is-buyer detector in ``_validate``. Kept
        DELIBERATELY self-contained — finance must not import from the memory
        layer (``memory.dream._resolve_user_name`` has the same shape but
        different caching semantics and a module dependency we don't want).
        Returns ``""`` when no reader is wired, the file is missing, or the
        Name field is a placeholder. Never raises.
        """
        if self._user_name_cache is not None:
            return self._user_name_cache
        name = ""
        reader = self._reader
        if reader is not None:
            try:
                doc = reader.read("system/identity/USER.md")
                text = (
                    getattr(doc, "content", None)
                    or getattr(doc, "raw", "")
                    or str(doc)
                )
                m = re.search(r"\*\*Name\*\*:\s*(.+)", text or "")
                if m:
                    candidate = m.group(1).strip()
                    # Skip unfilled placeholder markers like "[Your name]".
                    if candidate and not candidate.startswith("["):
                        name = candidate
            except Exception:
                name = ""
        self._user_name_cache = name
        return name

    @staticmethod
    def _normalize_vision_model(model: str | None) -> str | None:
        """Bare Ollama model names — ``gemma3:27b`` from the UI picker or from
        YAML ``receipt_vision_model`` — must carry the ``ollama/`` provider
        prefix or LiteLLM won't route them to the local Ollama endpoint
        (``_effective_api_base`` + ``_ollama_kwargs`` both gate on the prefix).
        Cloud models already carry a provider prefix (``openai/...`` /
        ``anthropic/...``), so any prefix-less name is assumed to be a local
        Ollama model. Idempotent on already-prefixed names. Empty → ``None``.
        """
        m = (model or "").strip()
        if not m:
            return None
        return m if "/" in m else f"ollama/{m}"

    async def reextract_draft(
        self, draft_id: str, *, model: str | None = None, commit: bool = True,
    ) -> ReextractResult:
        """Re-read an existing pending draft's receipt and replace it in place.

        The user-facing "Re-extract" action: load the draft from the ledger,
        resolve its attached receipt file (now in ``finance/library/``), run
        extraction again (with the completeness directive + any merchant
        hints), rebuild the draft preserving the stable identity fields
        (``draft_id`` / ``source_file`` / ``content_hash`` / ``merchant_slug``
        / ``project_slug``), re-validate — which fires the deterministic
        discount-sign repair so a misread discount row reconciles to the
        printed total — and overwrite BOTH the pending markdown and the
        ledger row in place via ``replace_draft_extraction``.

        ``model`` — when non-empty, an explicit vision model override for THIS
        re-read (the "re-extract with a stronger model" picker). When omitted,
        falls back to the YAML ``receipt_vision_model`` default, then to the
        provider's general vision routing. A bogus model name surfaces as the
        normal extraction failure, never a crash.

        Never raises. Returns a ``ReextractResult`` carrying the outcome.
        On an extraction failure OR a ledger refusal the existing draft is
        left UNTOUCHED — re-extraction only ever improves, never destroys.
        """
        try:
            if not draft_id:
                return ReextractResult(error="empty_draft_id")
            if self._ledger is None:
                return ReextractResult(error="ledger_unavailable")
            if self._vault_paths is None:
                return ReextractResult(error="vault_paths_unavailable")

            existing = await self._ledger.get_transaction(draft_id)
            if existing is None:
                return ReextractResult(error="not_found")
            if existing.status != TransactionStatus.DRAFT:
                return ReextractResult(
                    error="not_a_draft", status=existing.status.value,
                )

            source_logical = existing.source_file or ""
            if not source_logical:
                return ReextractResult(error="no_source_file")
            try:
                physical = self._vault_paths.resolve(source_logical)
            except Exception:
                log.exception("reextract: cannot resolve source %r", source_logical)
                return ReextractResult(error="source_unresolvable")
            if not physical.exists() or not physical.is_file():
                return ReextractResult(error="source_missing")

            ext = physical.suffix.lower()
            if ext not in _IMAGE_EXTS and ext not in _PDF_EXTS:
                return ReextractResult(error=f"unsupported_filetype: {ext}")

            # Merchant hints help the re-read just like the conditional
            # in-pipeline pass — resolve them if the draft already has a slug.
            hints = ""
            if existing.merchant_slug and self._merchants is not None:
                try:
                    merchant = await self._merchants.get(existing.merchant_slug)
                except Exception:
                    merchant = None
                hints = (
                    (getattr(merchant, "extraction_hints", "") or "").strip()
                    if merchant else ""
                )

            # Resolve the vision model. The user clicked "Re-extract" because
            # the first read was wrong, so default to the BEST model available
            # (reliability over speed — receipts are low-volume + high-stakes):
            #   explicit picker arg → configured receipt model → strongest
            #   installed → "" (provider's general routing).
            # An explicitly-configured receipt model still wins over the
            # auto-strongest so a user who pinned a model keeps it.
            # `_extract` normalizes bare names → ``ollama/<name>`` (the
            # provider-prefix LiteLLM needs for local routing), so resolve to
            # the raw name here.
            resolved_model = (
                (model or "").strip()
                or self._resolve_receipt_vision_model()
                or self._resolve_escalation_model()
            )

            # Always pass completeness=True — the user explicitly asked for a
            # better read, so transcribe every row (including discount lines).
            re_extracted = await self._extract(
                physical, ext, merchant_hints=hints, completeness=True,
                model=resolved_model or None,
            )
            # The completeness directive demands every row, which on a dense
            # receipt makes the answer long — and on a REASONING model a long
            # answer can come back EMPTY (the budget goes to thinking) no
            # matter how high the ceiling is raised. Measured 2026-08-05 on
            # the 35-row Stora Coop receipt: the completeness pass returned
            # `empty_response` at 4096, 8192 AND 16384, while a plain read of
            # the same file returned all 35 rows with the total, VAT and date
            # correct. A good ordinary read beats a failed exhaustive one, so
            # drop the directive and try once more before giving up.
            if (
                isinstance(re_extracted, ExtractionFailure)
                and re_extracted.kind in _PARSE_FAILURE_KINDS
            ):
                log.info(
                    "reextract of %s failed under the completeness directive "
                    "(%s) — retrying without it",
                    draft_id, re_extracted.kind,
                )
                plain = await self._extract(
                    physical, ext, merchant_hints=hints, completeness=False,
                    model=resolved_model or None,
                )
                if isinstance(plain, dict):
                    re_extracted = plain
            if isinstance(re_extracted, ExtractionFailure):
                # The model couldn't re-read the file. Leave the draft as-is.
                self._emit_activity(
                    action="receipt_reextract_failed",
                    summary=(
                        f"Re-extract failed for draft {draft_id} "
                        f"({existing.merchant_slug or '?'}): "
                        f"{re_extracted.kind}: {re_extracted.reason}"
                    ),
                    details={
                        "draft_id": draft_id,
                        "failure_kind": re_extracted.kind,
                        "failure_reason": re_extracted.reason,
                        "suggested_action": re_extracted.suggested_action,
                        "source_file": source_logical,
                    },
                    importance="medium",
                )
                return ReextractResult(failure=re_extracted)

            # Rebuild preserving the stable identity fields + the
            # already-resolved merchant + project (the user may have set them).
            rebuilt = self._build_draft(
                draft_id=draft_id,
                extracted=re_extracted,
                source_file=source_logical,
                content_hash=existing.content_hash,
            )
            rebuilt = replace(rebuilt, project_slug=existing.project_slug)

            # Merchant binding (2026-07-28, mareco-fix). This used to pin
            # `merchant_slug=existing.merchant_slug` unconditionally, on the
            # reasoning that "the user may have set it". True for a binding the
            # user CHOSE — and exactly wrong for one carrying
            # `merchant_auto_created`, which was inferred by the very
            # extraction we are re-running. Pinning that meant a re-read could
            # correctly recover the name ("Marin Meco AB" -> "Mareco AB") and
            # STILL leave the draft attached to the misread merchant, so the
            # card kept showing the wrong vendor and looked like the re-read
            # had failed. Worse, the flag recording that provenance was dropped
            # here (unlike the in-pipeline re-read, which preserves
            # `merchant_*` flags), so after one re-extract nothing downstream
            # could tell an inferred binding from a chosen one.
            first_pass_flags = list(existing.audit_flags or ())
            was_inferred = "merchant_auto_created" in first_pass_flags
            merchant_flags: list[str] = []
            if was_inferred:
                rebuilt, merchant_flags = await self._bind_merchant(
                    replace(rebuilt, merchant_slug=""), inferred=True,
                )
                if rebuilt.merchant_slug != existing.merchant_slug:
                    log.info(
                        "reextract %s: re-bound inferred merchant %s -> %s (%r)",
                        draft_id, existing.merchant_slug or "(none)",
                        rebuilt.merchant_slug or "(none)", rebuilt.merchant_raw,
                    )
            else:
                # A binding the user chose outranks a re-read. Keep it.
                rebuilt = replace(rebuilt, merchant_slug=existing.merchant_slug)

            # Validate → discount-sign repair → re-validate (mirrors the
            # in-pipeline step 6 + 6.a). The repair is the whole point of a
            # re-extract for a totals_mismatch draft.
            flags = self._validate(rebuilt)
            if _DISCOUNT_SIGN_REPAIR_ENABLED and "totals_mismatch" in flags:
                repaired = self._repair_discount_signs(rebuilt)
                if repaired is not None:
                    rebuilt = repaired
                    flags = self._validate(rebuilt)
                    flags.append("discount_sign_corrected")
            # Article-code verification against the OCR pool (see step 5.a in
            # `ingest`). A re-read is exactly when a code is most likely to
            # have shifted, so it earns the same cross-check.
            if ext in _IMAGE_EXTS:
                rebuilt, code_flags = self._verify_item_codes(rebuilt, physical)
                for _cf in code_flags:
                    if _cf not in flags:
                        flags.append(_cf)

            # Carry the merchant-resolution provenance. `_validate` recomputes
            # from the extraction alone and cannot know whether the binding was
            # inferred or chosen — and losing that is what let an inferred
            # binding masquerade as a user decision on the NEXT re-extract.
            # Mirrors the in-pipeline re-read's flag preservation.
            for _mf in merchant_flags:
                if _mf not in flags:
                    flags.append(_mf)
            if not was_inferred:
                for _pf in first_pass_flags:
                    if _pf.startswith("merchant_") and _pf != "merchant_is_buyer" and _pf not in flags:
                        flags.append(_pf)
            try:
                flags.extend(await self._check_duplicates(rebuilt))
            except Exception:
                pass
            if flags:
                rebuilt = replace(rebuilt, audit_flags=tuple(flags))

            # Reconcile-guided correction loop — if the re-read STILL doesn't
            # add up to the printed total, iterate with the discrepancy fed
            # back (printed total = ground truth) before we return the result.
            if "totals_mismatch" in (rebuilt.audit_flags or ()):
                rebuilt = await self._reconcile_correction_loop(
                    draft=rebuilt, path=physical, ext=ext,
                    content_hash=existing.content_hash, merchant_hints=hints,
                )

            # Snapshot the BEFORE values for the UI's before→after diff.
            prior = {
                "merchant_raw": getattr(existing, "merchant_raw", "") or "",
                "merchant_slug": existing.merchant_slug or "",
                "total": existing.total,
                "currency": existing.currency,
                "item_count": len(existing.items or ()),
            }

            # Review-before-apply PREVIEW: return the proposed re-read WITHOUT
            # persisting. The caller renders the diff; "Apply" re-runs with
            # commit=True to write it.
            if not commit:
                return ReextractResult(draft=rebuilt, prior=prior)

            # Persist: replace the ledger row in place (refuses non-draft /
            # missing rows → returns False, which we surface as a 409 race),
            # then overwrite the pending markdown. The ledger replace re-raises
            # on lock contention; the outer try/except turns that into an
            # honest error result rather than a silent no-op.
            replaced = await self._replace_draft_rows(rebuilt)
            if not replaced:
                # Row vanished or was approved between read + replace.
                return ReextractResult(error="ledger_replace_refused")
            write_draft(self._writer, rebuilt)

            self._emit_activity(
                action="receipt_reextracted",
                summary=(
                    f"Re-extracted draft {draft_id}: "
                    f"{rebuilt.merchant_raw or existing.merchant_slug or '(merchant)'} "
                    f"{rebuilt.total} {rebuilt.currency}"
                ),
                details={
                    "draft_id": draft_id,
                    "merchant_slug": rebuilt.merchant_slug,
                    "item_count": len(rebuilt.items),
                    "total": rebuilt.total,
                    "currency": rebuilt.currency,
                    "audit_flags": list(rebuilt.audit_flags or ()),
                    "discount_corrected": "discount_sign_corrected" in (rebuilt.audit_flags or ()),
                    "source_file": source_logical,
                },
                importance="medium",
            )
            return ReextractResult(draft=rebuilt, prior=prior)
        except Exception as exc:
            log_llm_failure(log, "reextract_draft failed for %s", draft_id, exc=exc)
            return ReextractResult(
                error=f"unexpected: {type(exc).__name__}: {exc}",
            )

    # ------------------------------------------------------------------
    # VAT backfill — re-read a receipt on disk and NON-DESTRUCTIVELY fill
    # missing VAT/MOMS fields on an existing (incl. verified) transaction.
    # ------------------------------------------------------------------
    @staticmethod
    def _describe_vat_fills(existing: Transaction, patch: dict) -> dict:
        """Human-readable before->after per filled field for the dry-run report."""
        out: dict = {}
        for k, v in patch.items():
            if k == "tax_breakdown":
                before = "[]" if not existing.tax_breakdown else f"{len(existing.tax_breakdown)} bracket(s)"
                after = " · ".join(f"{tl.rate}% on {tl.taxable_base}" for tl in v)
                out["tax_breakdown"] = f"{before} -> {after}"
            elif k == "reverse_charge":
                out["reverse_charge"] = f"{existing.reverse_charge} -> {v}"
            else:
                out[k] = f"{getattr(existing, k, '') or '(empty)'} -> {v}"
        return out

    async def backfill_vat_from_attachment(
        self, txn_id: str, *, model: str | None = None, commit: bool = False,
    ) -> dict:
        """Re-read one transaction's receipt and NON-DESTRUCTIVELY fill empty
        VAT fields (tax / subtotal / tax_breakdown / vendor_tax_id /
        buyer_tax_id / reverse_charge).

        Guardrails: (a) only fills fields that are currently EMPTY — never
        overwrites a user-verified value; (b) only proceeds when the re-read
        total + currency MATCH the stored record, so filled VAT is consistent
        with the verified amount; (c) never touches total / merchant / date /
        items / status. Dry-run (``commit=False``) computes the patch without
        writing. Never raises.
        """
        from decimal import Decimal, InvalidOperation
        try:
            if not txn_id:
                return {"txn_id": txn_id, "status": "empty_id"}
            if self._ledger is None or self._vault_paths is None:
                return {"txn_id": txn_id, "status": "not_wired"}
            existing = await self._ledger.get_transaction(txn_id)
            if existing is None:
                return {"txn_id": txn_id, "status": "not_found"}
            source_logical = existing.source_file or ""
            if not source_logical:
                return {"txn_id": txn_id, "status": "no_source"}
            try:
                physical = self._vault_paths.resolve(source_logical)
            except Exception:
                return {"txn_id": txn_id, "status": "source_unresolvable"}
            if not physical.exists() or not physical.is_file():
                return {"txn_id": txn_id, "status": "source_missing"}
            ext = physical.suffix.lower()
            if ext not in _IMAGE_EXTS and ext not in _PDF_EXTS:
                return {"txn_id": txn_id, "status": "unsupported_filetype", "ext": ext}

            resolved_model = (
                (model or "").strip()
                or self._resolve_receipt_vision_model()
                or self._resolve_escalation_model()
            )
            re_extracted = await self._extract(
                physical, ext, completeness=True, model=resolved_model or None,
            )
            if isinstance(re_extracted, ExtractionFailure):
                return {
                    "txn_id": txn_id, "status": "extract_failed",
                    "failure_kind": re_extracted.kind, "reason": re_extracted.reason,
                }
            candidate = self._build_draft(
                draft_id=txn_id, extracted=re_extracted,
                source_file=source_logical, content_hash=existing.content_hash,
            )

            base = {
                "txn_id": txn_id,
                "merchant": existing.merchant_slug or getattr(existing, "merchant_raw", "") or "",
                "status": existing.status.value,
                "total": existing.total, "currency": existing.currency,
            }

            # Consistency guard — the filled VAT must belong to the SAME receipt
            # as the verified record (matching currency + total).
            if (existing.currency or "").upper() != (candidate.currency or "").upper():
                return {**base, "status": "currency_mismatch",
                        "reextracted_currency": candidate.currency}
            try:
                et = Decimal(existing.total or "0")
                ct = Decimal(candidate.total or "0")
            except InvalidOperation:
                return {**base, "status": "guard_error"}
            if et == 0 or abs(et - ct) > Decimal(str(self._currency_precision)):
                return {**base, "status": "total_mismatch",
                        "reextracted_total": candidate.total}

            patch = compute_backfill_patch(
                existing, candidate, currency_precision=self._currency_precision,
            )
            if not patch:
                return {**base, "status": "nothing_to_fill"}
            fills = self._describe_vat_fills(existing, patch)
            if not commit:
                return {**base, "status": "would_fill", "fills": fills}

            ok = await self._ledger.patch_vat_fields(
                txn_id,
                tax=patch.get("tax"),
                subtotal=patch.get("subtotal"),
                tax_breakdown=patch.get("tax_breakdown"),
                vendor_tax_id=patch.get("vendor_tax_id"),
                buyer_tax_id=patch.get("buyer_tax_id"),
                reverse_charge=patch.get("reverse_charge"),
            )
            if not ok:
                return {**base, "status": "db_patch_failed", "fills": fills}
            # Regenerate the on-disk markdown export from the patched record.
            markdown_written = True
            try:
                patched = replace(existing, **patch)
                if existing.status == TransactionStatus.DRAFT:
                    write_draft(self._writer, self._txn_to_draft(patched))
                elif existing.status == TransactionStatus.VERIFIED:
                    write_transaction(self._writer, patched)
                else:
                    markdown_written = False  # archived/rejected — DB-only
            except Exception:
                log.exception("VAT backfill: markdown regen failed for %s", txn_id)
                markdown_written = False
            self._emit_activity(
                action="receipt_vat_backfilled",
                summary=f"Backfilled VAT on {base['merchant'] or txn_id}: {', '.join(fills.keys())}",
                details={"txn_id": txn_id, "fills": fills,
                         "status": existing.status.value,
                         "markdown_written": markdown_written},
                importance="medium",
            )
            return {**base, "status": "filled", "fills": fills,
                    "markdown_written": markdown_written}
        except Exception as exc:
            log.exception("backfill_vat_from_attachment failed for %s", txn_id)
            return {"txn_id": txn_id, "status": "error",
                    "error": f"{type(exc).__name__}: {exc}"}

    async def backfill_vat_batch(
        self, *, commit: bool = False, limit: int | None = None,
        model: str | None = None, txn_ids: list[str] | None = None,
    ) -> dict:
        """Backfill VAT across every transaction whose receipt file is still on
        disk under ``finance/library/`` (excluding dot-dir backups). Dry-run by
        default (``commit=False``). Bounded, per-row isolated, idempotent
        (re-running fills nothing already present).

        ``txn_ids`` targets a specific subset (e.g. re-run only the receipts a
        dry-run flagged, or retry the ones that failed with a stronger
        ``model``) — skips the library scan entirely."""
        if self._vault_paths is None or self._ledger is None:
            return {"commit": commit, "total": 0, "counts": {"not_wired": 1}, "results": []}
        if txn_ids:
            ids = sorted({t for t in txn_ids if t})
        else:
            try:
                lib = self._vault_paths.resolve("finance/library")
            except Exception:
                return {"commit": commit, "total": 0, "counts": {"no_library": 1}, "results": []}
            ids = []
            if lib.is_dir():
                for f in lib.rglob("*"):
                    if not f.is_file():
                        continue
                    if f.suffix.lower() not in _IMAGE_EXTS and f.suffix.lower() not in _PDF_EXTS:
                        continue
                    rel = f.relative_to(lib)
                    if any(part.startswith(".") for part in rel.parts):
                        continue  # skip dot-dir backups + hidden files
                    ids.append(f.stem)
            ids = sorted(set(ids))
        if limit is not None and limit >= 0:
            ids = ids[:limit]
        # Re-extractions are independent per receipt (each reads its own row,
        # re-reads its own file, patches its own row under the ledger lock), so
        # run them with bounded concurrency — 47 sequential vision calls take
        # ~10 min (past any HTTP timeout); ~6-wide finishes in ~1-2 min.
        sem = asyncio.Semaphore(6)

        async def _one(txn_id: str) -> dict:
            async with sem:
                try:
                    return await self.backfill_vat_from_attachment(
                        txn_id, model=model, commit=commit,
                    )
                except Exception as exc:
                    return {"txn_id": txn_id, "status": "error", "error": str(exc)}

        results: list[dict] = list(await asyncio.gather(*[_one(i) for i in ids]))
        from collections import Counter
        counts = dict(Counter(r.get("status", "?") for r in results))
        self._emit_activity(
            action="receipt_vat_backfill_batch",
            summary=(
                f"VAT backfill {'APPLIED' if commit else 'dry-run'}: "
                f"{counts.get('filled', 0) if commit else counts.get('would_fill', 0)} "
                f"of {len(results)} receipts"
            ),
            details={"commit": commit, "counts": counts},
            importance="high" if commit else "low",
        )
        return {"commit": commit, "total": len(results), "counts": counts, "results": results}

    async def repair_draft_discounts(self, draft_id: str) -> ReextractResult:
        """Apply the deterministic discount-sign repair to a draft IN PLACE.

        The retroactive fix for a draft whose STRUCTURE is already correct but
        whose discount was transcribed with the wrong sign (a ``+`` line that
        should be ``-``, leaving a ``totals_mismatch``). Unlike
        ``reextract_draft`` this NEVER re-reads the receipt image — it operates
        on the draft's already-extracted line items, so a weaker local vision
        model can't degrade a correctly-structured draft. The deterministic
        single-flip reconciliation (``_repair_discount_signs``, which also
        handles the Swedish double-stated Kundklubb form) flips the unique line
        that reconciles to the printed total.

        Reads the draft from its durable pending markdown (``read_draft``)
        rather than the ledger: the markdown is the source of truth for a
        pending draft, and writing back re-syncs the ledger row. For a normal
        draft the two are identical; reading markdown is also what lets this
        heal a draft whose ledger row drifted (e.g. after a degrading
        re-extract was rolled back to the snapshot).

        Never raises. Returns a ``ReextractResult``. When no single sign-flip
        reconciles the draft to its total the draft is left UNTOUCHED and the
        result carries ``error="no_reconciling_flip"`` (the user must correct
        the line items by hand).
        """
        try:
            if not draft_id:
                return ReextractResult(error="empty_draft_id")
            if self._ledger is None:
                return ReextractResult(error="ledger_unavailable")
            if self._reader is None:
                return ReextractResult(error="reader_unavailable")

            existing = await self._ledger.get_transaction(draft_id)
            if existing is None:
                return ReextractResult(error="not_found")
            if existing.status != TransactionStatus.DRAFT:
                return ReextractResult(
                    error="not_a_draft", status=existing.status.value,
                )

            # Read the draft from its durable markdown — the source of truth
            # for a pending draft. Writing back re-syncs the ledger row.
            draft = read_draft(self._reader, draft_id)
            if draft is None:
                return ReextractResult(error="draft_markdown_missing")

            flags = self._validate(draft)
            if "totals_mismatch" not in flags:
                # Already reconciles — nothing to repair. Re-sync the ledger
                # from the markdown (idempotent; heals any prior drift) and
                # return without claiming a correction.
                if flags:
                    draft = replace(draft, audit_flags=tuple(flags))
                replaced = await self._replace_draft_rows(draft)
                if not replaced:
                    return ReextractResult(error="ledger_replace_refused")
                write_draft(self._writer, draft)
                self._emit_activity(
                    action="receipt_discounts_repaired",
                    summary=(
                        f"Draft {draft_id} already reconciles — re-synced "
                        f"from markdown ({existing.merchant_slug or '?'})"
                    ),
                    details={
                        "draft_id": draft_id,
                        "repaired": False,
                        "audit_flags": list(flags),
                    },
                    importance="low",
                )
                return ReextractResult(draft=draft)

            if not _DISCOUNT_SIGN_REPAIR_ENABLED:
                return ReextractResult(error="discount_repair_disabled")

            repaired = self._repair_discount_signs(draft)
            if repaired is None:
                # No unique single sign-flip reconciles to the printed total.
                # Leave the draft UNTOUCHED — a manual correction is needed.
                self._emit_activity(
                    action="receipt_discount_repair_no_match",
                    summary=(
                        f"Discount repair found no reconciling flip for draft "
                        f"{draft_id} ({existing.merchant_slug or '?'})"
                    ),
                    details={"draft_id": draft_id, "audit_flags": list(flags)},
                    importance="medium",
                )
                return ReextractResult(error="no_reconciling_flip")

            rebuilt = repaired
            flags = self._validate(rebuilt)
            flags.append("discount_sign_corrected")
            try:
                flags.extend(await self._check_duplicates(rebuilt))
            except Exception:
                pass
            if flags:
                rebuilt = replace(rebuilt, audit_flags=tuple(flags))

            replaced = await self._replace_draft_rows(rebuilt)
            if not replaced:
                return ReextractResult(error="ledger_replace_refused")
            write_draft(self._writer, rebuilt)

            self._emit_activity(
                action="receipt_discounts_repaired",
                summary=(
                    f"Repaired discount signs for draft {draft_id}: "
                    f"{rebuilt.merchant_raw or existing.merchant_slug or '(merchant)'} "
                    f"{rebuilt.total} {rebuilt.currency}"
                ),
                details={
                    "draft_id": draft_id,
                    "repaired": True,
                    "merchant_slug": rebuilt.merchant_slug,
                    "item_count": len(rebuilt.items),
                    "total": rebuilt.total,
                    "currency": rebuilt.currency,
                    "audit_flags": list(rebuilt.audit_flags or ()),
                },
                importance="medium",
            )
            return ReextractResult(draft=rebuilt)
        except Exception as exc:
            log.exception("repair_draft_discounts failed for %s", draft_id)
            return ReextractResult(
                error=f"unexpected: {type(exc).__name__}: {exc}",
            )

    async def correct_draft(
        self,
        draft_id: str,
        *,
        merchant_raw: str | None = None,
        txn_date: str | None = None,
        currency: str | None = None,
        total: str | None = None,
        tax: str | None = None,
        subtotal: str | None = None,
        discount_total: str | None = None,
        discount_description: str | None = None,
        payment_method: str | None = None,
        vendor_tax_id: str | None = None,
        vendor_address: str | None = None,
        receipt_number: str | None = None,
        items: list[LineItem] | None = None,
        tax_breakdown: list[TaxLine] | None = None,
    ) -> ReextractResult:
        """User-driven correction of a draft's extracted fields, IN PLACE.

        The catch-all for when receipt extraction got the CORE data wrong
        (merchant / date / currency / total / line items) — not merely a
        discount sign. Three deliberate contrasts:
          - Unlike ``reextract_draft`` this NEVER re-reads the receipt image,
            so a weak local vision model can't degrade the user's correction.
          - Unlike ``repair_draft_discounts`` it does NOT require the draft to
            already reconcile — the user supplies the truth.
          - The user is the source; the engine merges, re-resolves the merchant
            when ``merchant_raw`` changes, re-validates from scratch (so
            ``totals_mismatch`` clears when the numbers are fixed), and re-syncs
            BOTH the durable pending markdown and the ledger row.

        Reads the draft from its durable markdown (source of truth) with a
        ledger-row fallback so a correction is ALWAYS possible even if the
        markdown was lost (more robust than ``repair_draft_discounts``, which
        errors on missing markdown). Every field is optional: provided
        overrides, omitted keeps the existing value. When ``items`` is given it
        REPLACES the whole line-item list (the UI sends the full edited list,
        supporting add / remove / edit; new rows without an ``item_id`` get one).
        ``tax_breakdown`` is the same shape: provided REPLACES the whole list,
        an empty list CLEARS it — so a stale/hallucinated VAT breakdown that
        re-fires ``vat_breakdown_mismatch`` is correctable here, not only by
        hand-editing the markdown.

        Never raises. Draft-only — refuses verified/archived with
        ``error="not_a_draft"`` (caller → 409, "reopen it first").
        """
        try:
            if not draft_id:
                return ReextractResult(error="empty_draft_id")
            if self._ledger is None:
                return ReextractResult(error="ledger_unavailable")

            existing_txn = await self._ledger.get_transaction(draft_id)
            if existing_txn is None:
                return ReextractResult(error="not_found")
            if existing_txn.status != TransactionStatus.DRAFT:
                return ReextractResult(
                    error="not_a_draft", status=existing_txn.status.value,
                )

            # Source of truth for a pending draft = its markdown. Fall back to
            # reconstructing from the ledger row so the edit works even when the
            # markdown was lost — a correction must always be possible.
            draft = (
                read_draft(self._reader, draft_id)
                if self._reader is not None else None
            )
            if draft is None:
                draft = self._txn_to_draft(existing_txn)

            # Build the patch — only the fields the caller actually provided.
            patch: dict[str, Any] = {}
            if txn_date is not None:
                patch["txn_date"] = txn_date.strip()
            if currency is not None:
                patch["currency"] = currency.strip().upper()
            if total is not None:
                patch["total"] = _normalize_amount(total)
            if tax is not None:
                patch["tax"] = _normalize_amount(tax)
            if subtotal is not None:
                patch["subtotal"] = subtotal.strip()
            if discount_total is not None:
                patch["discount_total"] = discount_total.strip()
            if discount_description is not None:
                patch["discount_description"] = discount_description.strip()
            if payment_method is not None:
                patch["payment_method"] = payment_method.strip()
            if vendor_tax_id is not None:
                patch["vendor_tax_id"] = vendor_tax_id.strip()
            if vendor_address is not None:
                patch["vendor_address"] = vendor_address.strip()
            if receipt_number is not None:
                patch["receipt_number"] = strip_control_chars(receipt_number).strip()
            new_merchant_raw = (
                merchant_raw.strip() if merchant_raw is not None else None
            )
            if new_merchant_raw is not None:
                patch["merchant_raw"] = new_merchant_raw
            if items is not None:
                # Hand-made marks and the user's ruling on them SURVIVE a field
                # correction (2026-07-15). This endpoint corrects what the model
                # MISREAD — description, amount, dates. It is not where a strike
                # on the paper gets rescinded (that's the annotation resolve
                # endpoint), and the correction DTO carries no annotation field
                # at all: without this carry-forward, a user fixing one typo'd
                # description would silently erase every mark on the receipt and
                # unblock approval. Same silent-loss bug as the original, just
                # triggered by the user instead of the model.
                prior = {
                    it.item_id: it for it in (existing_txn.items or ()) if it.item_id
                }
                rebuilt: list[LineItem] = []
                for it in items:
                    was = prior.get(it.item_id) if it.item_id else None
                    rebuilt.append(
                        replace(
                            it,
                            item_id=it.item_id or uuid.uuid4().hex[:12],
                            amount=_normalize_amount(it.amount),
                            # A caller that explicitly sets an annotation wins;
                            # the common case (DTO leaves it empty) inherits.
                            annotation=it.annotation or (was.annotation if was else ""),
                            annotation_note=(
                                it.annotation_note or (was.annotation_note if was else "")
                            ),
                            annotation_resolution=(
                                it.annotation_resolution
                                or (was.annotation_resolution if was else "")
                            ),
                        ),
                    )
                patch["items"] = tuple(rebuilt)
            # tax_breakdown REPLACES the whole list when provided; an empty
            # list CLEARS it (the user removing a stale/hallucinated breakdown
            # so `vat_breakdown_mismatch` can clear). Amounts + taxable_base go
            # through the same normaliser the extract path uses; rate is kept
            # verbatim (a percent label, not summed by the validator).
            if tax_breakdown is not None:
                patch["tax_breakdown"] = tuple(
                    replace(
                        tl,
                        amount=(
                            _normalize_amount(tl.amount)
                            if str(tl.amount).strip() else ""
                        ),
                        taxable_base=(
                            _normalize_amount(tl.taxable_base)
                            if str(tl.taxable_base).strip() else ""
                        ),
                    )
                    for tl in tax_breakdown
                )

            if not patch:
                return ReextractResult(error="empty_patch")

            corrected = replace(draft, **patch)

            # Re-resolve the merchant when merchant_raw changed — fixing
            # "OXXO" → "JYSK AB" should yield the jysk slug + register the
            # graph entity (same resolve-or-auto-create gate as ingest step 5).
            if new_merchant_raw and self._merchants is not None:
                corrected = await self._resolve_merchant_for_draft(corrected)

            # Re-validate from scratch — fixing the total clears
            # totals_mismatch; a newly-introduced mismatch re-flags. Honest
            # either way. The user explicitly typed the merchant, so we do NOT
            # re-add merchant_auto_created (that flag is for inferred merchants).
            flags = self._validate(corrected)
            corrected = replace(corrected, audit_flags=tuple(flags))

            replaced = await self._replace_draft_rows(corrected)
            if not replaced:
                return ReextractResult(error="ledger_replace_refused")
            if self._writer is not None:
                write_draft(self._writer, corrected)

            self._emit_activity(
                action="receipt_draft_corrected",
                summary=(
                    f"Corrected draft {draft_id}: "
                    f"{corrected.merchant_raw or corrected.merchant_slug or '(merchant)'} "
                    f"{corrected.total} {corrected.currency}"
                ),
                details={
                    "draft_id": draft_id,
                    "fields_changed": sorted(patch.keys()),
                    "merchant_slug": corrected.merchant_slug,
                    "item_count": len(corrected.items),
                    "total": corrected.total,
                    "currency": corrected.currency,
                    "audit_flags": list(corrected.audit_flags or ()),
                },
                importance="medium",
            )
            # Self-learning: record this correction + auto-propose a
            # per-merchant extraction hint when the user keeps correcting
            # this merchant the same way. Suggest-only — never auto-writes a
            # hint. Wrapped so it can NEVER break the correction itself.
            await self._maybe_propose_hint(before=draft, after=corrected)
            # Sibling learner: the merchant-identity (buyer-vs-seller) class
            # that hint-learning cannot learn. Also suggest-only, also fail-soft.
            await self._maybe_propose_exemplar(before=draft, after=corrected)
            return ReextractResult(draft=corrected)
        except Exception as exc:
            log.exception("correct_draft failed for %s", draft_id)
            return ReextractResult(
                error=f"unexpected: {type(exc).__name__}: {exc}",
            )

    # ────────────────────────────────────────────────────────────────────
    # Hand-made marks on a row — ask, then act (2026-07-15)
    # ────────────────────────────────────────────────────────────────────

    def _annotation_tolerance(self, currency: str):
        from decimal import Decimal

        return Decimal(str(_currency_tolerance(
            currency, default=self._currency_precision,
        )))

    async def annotation_questions(self, draft_id: str) -> AnnotationQuestionsResult:
        """The marks on this draft still awaiting the user's word.

        Read-only. Each question carries the options the receipt's OWN
        arithmetic permits, plus the evidence for why — so the user answers
        against fact rather than memory of a shop trip weeks ago.
        """
        try:
            if not draft_id:
                return AnnotationQuestionsResult(error="empty_draft_id")
            if self._ledger is None:
                return AnnotationQuestionsResult(error="ledger_unavailable")
            existing_txn = await self._ledger.get_transaction(draft_id)
            if existing_txn is None:
                return AnnotationQuestionsResult(error="not_found")

            draft = (
                read_draft(self._reader, draft_id)
                if self._reader is not None else None
            )
            if draft is None:
                draft = self._txn_to_draft(existing_txn)

            cfg = _ann.load_options(self._skill_loader)
            questions = _ann.open_questions(
                draft, cfg, tolerance=self._annotation_tolerance(draft.currency),
            )
            return AnnotationQuestionsResult(
                questions=questions,
                blocks_approval=_ann.blocks_approval(cfg),
                status=existing_txn.status.value,
            )
        except Exception as exc:
            log.exception("annotation_questions failed for %s", draft_id)
            return AnnotationQuestionsResult(
                error=f"unexpected: {type(exc).__name__}: {exc}",
            )

    async def resolve_annotation(
        self, draft_id: str, item_id: str, option_id: str,
    ) -> ReextractResult:
        """Apply the user's ruling on one marked row.

        The user's word is authoritative and this NEVER re-reads the image —
        same posture as ``correct_draft``. Re-validates from scratch afterwards
        so the row's flag clears (and any newly-created mismatch re-flags —
        honest either way).
        """
        try:
            if not draft_id:
                return ReextractResult(error="empty_draft_id")
            if self._ledger is None:
                return ReextractResult(error="ledger_unavailable")
            existing_txn = await self._ledger.get_transaction(draft_id)
            if existing_txn is None:
                return ReextractResult(error="not_found")
            if existing_txn.status != TransactionStatus.DRAFT:
                return ReextractResult(
                    error="not_a_draft", status=existing_txn.status.value,
                )

            draft = (
                read_draft(self._reader, draft_id)
                if self._reader is not None else None
            )
            if draft is None:
                draft = self._txn_to_draft(existing_txn)

            item = next((i for i in draft.items if i.item_id == item_id), None)
            if item is None:
                return ReextractResult(error="item_not_found")
            if not item.annotation:
                return ReextractResult(error="item_not_annotated")

            cfg = _ann.load_options(self._skill_loader)
            if not cfg:
                # No spec → we cannot know what the chosen id was supposed to
                # mean. Refuse rather than guess: the row stays blocked, which
                # is the safe direction (Rule 12 — no hardcoded fallback).
                return ReextractResult(error="annotation_config_unavailable")
            option = _ann.find_option(cfg, item, option_id)
            if option is None:
                return ReextractResult(error="unknown_option")

            outcome = _ann.resolve(
                draft, item_id, option,
                tolerance=self._annotation_tolerance(draft.currency),
                refund_expected_days=self._resolve_refund_expected_days(cfg),
            )
            resolved = outcome.draft
            # Re-validate from scratch: this row's needs-decision flag clears,
            # and if excluding it broke the totals the user hears about that
            # now rather than at approval.
            resolved = replace(resolved, audit_flags=tuple(self._validate(resolved)))

            # Follow-ups FIRST, and a failure aborts before anything mutates.
            # "Returned — refund tracked separately" is only a safe answer
            # because something nags afterwards; if the nag can't be recorded,
            # accepting the ruling would tell the user a refund is tracked when
            # nothing tracks it. That is the fabrication (Rule 16) this whole
            # substrate exists to prevent, so it must not be the thing we do on
            # the way to preventing it. Capture is idempotent by loop text, so
            # ordering it first costs nothing on the retry path.
            try:
                self._capture_follow_ups(outcome.follow_ups)
            except OSError as exc:
                log.exception("annotation follow-up capture failed for %s", draft_id)
                return ReextractResult(error=f"follow_up_capture_failed: {exc}")

            replaced = await self._replace_draft_rows(resolved)
            if not replaced:
                return ReextractResult(error="ledger_replace_refused")
            if self._writer is not None:
                write_draft(self._writer, resolved)

            self._emit_activity(
                action="receipt_annotation_resolved",
                summary=(
                    f"{outcome.summary} (draft {draft_id}, "
                    f"{draft.merchant_raw or draft.merchant_slug or 'merchant'})"
                ),
                details={
                    "draft_id": draft_id,
                    "item_id": item_id,
                    "annotation": item.annotation,
                    "option_id": option_id,
                    "effect": outcome.effect,
                    "total_before": draft.total,
                    "total_after": resolved.total,
                    "tax_before": draft.tax,
                    "tax_after": resolved.tax,
                    "flags_added": list(outcome.flags_added),
                },
                # The user just told us something about their money that the
                # receipt could not. That belongs in the agent's world model
                # (Rule 13), not buried in a debug log.
                importance="medium",
            )
            return ReextractResult(draft=resolved)
        except Exception as exc:
            log.exception("resolve_annotation failed for %s/%s", draft_id, item_id)
            return ReextractResult(
                error=f"unexpected: {type(exc).__name__}: {exc}",
            )

    def _resolve_refund_expected_days(self, cfg: dict) -> int:
        block = cfg.get("open_loop") if isinstance(cfg, dict) else None
        if isinstance(block, dict):
            try:
                return int(block.get("refund_expected_days", 30))
            except (TypeError, ValueError):
                pass
        return 30

    def _capture_follow_ups(self, follow_ups) -> None:
        """Turn the resolution's declared follow-ups into open loops.

        An expected refund that nothing tracks is an expected refund that gets
        forgotten — the whole reason "keep the total, expect a refund" is a safe
        answer is that something nags afterwards.

        Called synchronously ON the event loop, deliberately: ``add_captured_loops``
        documents that its read-modify-write over the loop ledger is atomic ONLY
        because it never yields. Handing it to a worker thread would reintroduce
        the lost-update window it exists to avoid. It is a small JSON file.

        RAISES ``OSError`` when a loop is genuinely new and cannot be persisted —
        deliberately, and the caller aborts on it. Swallowing it would leave the
        user told "expecting a refund" with nothing anywhere expecting it.
        """
        if not follow_ups or self._writer is None:
            return
        from agntspace.infra.timezone import now_local
        from agntspace.memory.open_loops import OpenLoop, add_captured_loops

        # The user's calendar day, not the OS's — a refund raised at 01:00
        # local must not be dated yesterday on the list they read.
        today = now_local().date().isoformat()
        loops = [
            OpenLoop(
                text=f.text,
                category="followup",
                source_line=f.text,
                source_date=today,
            )
            for f in follow_ups
        ]
        # The READER carries the public ``paths`` the ledger path resolves
        # through; VaultWriter keeps its VaultPaths private, so passing only
        # the writer makes the path unresolvable and every capture raise.
        # Same wiring the chat + tool callers use.
        with self._writer.trusted_scope("finance_annotation_follow_up"):
            add_captured_loops(self._writer, loops, vault_reader=self._reader)

    async def _resolve_merchant_for_draft(
        self, draft: TransactionDraft,
    ) -> TransactionDraft:
        """Resolve ``merchant_raw`` → ``merchant_slug`` for a user correction.

        Thin wrapper over ``_bind_merchant`` with ``inferred=False``: the user
        TYPED this merchant, so an auto-create is user-authored and must NOT be
        stamped ``merchant_auto_created`` — that flag is what tells a later
        re-extract it may re-bind. Never raises.
        """
        out, _flags = await self._bind_merchant(draft, inferred=False)
        return out

    async def _maybe_propose_hint(
        self, *, before: TransactionDraft, after: TransactionDraft,
    ) -> None:
        """Self-learning: record the correction + auto-propose a per-merchant
        extraction hint when the same correction recurs.

        Suggest-only — writes a ``merchant-hint`` proposal to the unified
        /proposals inbox; NEVER writes ``merchant.extraction_hints`` directly
        (the user approves first). Gated behind the
        ``_meta/finance-hint-learning`` skill config. Requires
        ``vault_paths`` + a merchant slug; a no-op otherwise (tests / legacy
        boot). Never raises — a broken hint-learner must not break the
        correction.
        """
        try:
            from datetime import UTC, datetime

            from agntspace.automation import capability_proposals as cap

            from . import hint_learning as hl

            slug = (after.merchant_slug or "").strip()
            if self._vault_paths is None or not slug:
                return
            cfg = hl.resolve_config(self._skill_loader)
            if not cfg.get("enabled", True):
                return

            delta = hl.compute_correction_delta(before, after)
            if not hl.delta_is_learnable(delta):
                return

            corrections_dir = self._vault_paths.resolve(
                "system/finance-hint-learning/corrections",
            )
            cooldown_path = self._vault_paths.resolve(
                "system/finance-hint-learning/cooldowns.json",
            )
            root = self._vault_paths.root_dir
            now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

            hl.record_correction(
                corrections_dir, slug, delta,
                when=now_iso, cap=int(cfg.get("max_corrections_tracked", 50)),
            )

            existing_hints = ""
            if self._merchants is not None:
                try:
                    merchant = await self._merchants.get(slug)
                    existing_hints = (
                        getattr(merchant, "extraction_hints", "") or ""
                    )
                except Exception:
                    log.debug("hint-learning: merchant.get failed", exc_info=True)

            events = hl.load_corrections(corrections_dir, slug)
            candidates = hl.analyze_corrections(
                events,
                merchant_slug=slug,
                min_occurrences=int(cfg.get("min_occurrences", 2)),
                existing_hints=existing_hints,
                format_min_occurrences=int(cfg.get("format_min_occurrences", 1)),
            )

            for cand in candidates:
                if hl.is_rejected(cooldown_path, slug, cand.signature, now=now_iso):
                    continue
                target = f"{slug}:{cand.signature}"
                pid = cap.stable_proposal_id("merchant-hint", target)
                already = cap.get_proposal(root, "merchant-hint", pid) is not None
                proposal, err = cap.write_proposal(
                    root,
                    "merchant-hint",
                    target=target,
                    title=(
                        f"Learn extraction hint for '{slug}' "
                        f"({cand.evidence_count}× corrected)"
                    ),
                    description=cand.hint_text,
                    rationale=(
                        f"You corrected this merchant the same way "
                        f"{cand.evidence_count} times "
                        f"({cand.pattern_kind}). Approve to add this hint so "
                        f"future receipts extract correctly the first time."
                    ),
                    proposed_by="finance-hint-learning",
                    examples=list(cand.examples),
                    payload={
                        "merchant_slug": slug,
                        "hint_text": cand.hint_text,
                        "pattern_kind": cand.pattern_kind,
                        "signature": cand.signature,
                        "evidence_count": cand.evidence_count,
                        "examples": list(cand.examples),
                    },
                )
                if proposal is None or err:
                    continue
                # Only emit on a genuinely NEW proposal — re-running on a
                # later correction refreshes evidence_count silently.
                if not already:
                    self._emit_activity(
                        action="merchant_hint_proposed",
                        summary=(
                            f"Learned a possible extraction hint for '{slug}' "
                            f"after {cand.evidence_count} similar corrections"
                        ),
                        details={
                            "merchant_slug": slug,
                            "pattern_kind": cand.pattern_kind,
                            "evidence_count": cand.evidence_count,
                            "proposal_id": proposal.proposal_id,
                        },
                        importance="medium",
                    )
        except Exception:
            log.debug("_maybe_propose_hint failed (non-fatal)", exc_info=True)

    async def _maybe_propose_exemplar(
        self, *, before: TransactionDraft, after: TransactionDraft,
    ) -> None:
        """Self-learning: record a merchant-identity correction + propose an
        injectable buyer-vs-seller exemplar when the same misread recurs.

        Complements ``_maybe_propose_hint`` — covers the ``merchant_raw``
        identity class hint-learning excludes. Keyed on the MISREAD (before)
        merchant slug so the lesson can fire the next time extraction repeats
        the mistake. Suggest-only — writes a ``receipt-exemplar`` proposal,
        NEVER an injectable exemplar (the user approves first). Gated behind
        the ``receipt-exemplars`` skill config. Never raises.
        """
        try:
            from datetime import UTC, datetime

            from agntspace.automation import capability_proposals as cap

            from . import exemplar_store as ex

            if self._vault_paths is None:
                return
            cfg = ex.resolve_config(self._skill_loader)
            if not cfg.get("enabled", True):
                return

            facet = ex.mine_identity_facet(before, after)
            if facet is None:
                return

            evidence_dir = self._vault_paths.resolve(
                "system/finance-exemplars/evidence",
            )
            cooldown_path = self._vault_paths.resolve(
                "system/finance-exemplars/cooldowns.json",
            )
            root = self._vault_paths.root_dir
            now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

            ex.record_evidence(
                evidence_dir, facet,
                when=now_iso, cap=int(cfg.get("max_exemplars_tracked", 50)),
            )

            events = ex.load_evidence(evidence_dir, facet.key_slug)
            candidates = ex.analyze_evidence(
                events,
                key_slug=facet.key_slug,
                min_occurrences=int(cfg.get("min_occurrences", 2)),
                misread_similarity=float(cfg.get("misread_similarity", 0.62)),
            )

            for cand in candidates:
                if ex.is_rejected(cooldown_path, cand.key_slug, cand.signature, now=now_iso):
                    continue
                target = f"{cand.key_slug}:{cand.signature}"
                pid = cap.stable_proposal_id("receipt-exemplar", target)
                already = cap.get_proposal(root, "receipt-exemplar", pid) is not None
                # The two error classes have opposite causes and opposite fixes
                # — word the proposal for the one actually detected, or the
                # user approves a lesson that states something untrue about
                # their own document (Rule 16).
                is_misread = cand.error_class == ex.ERROR_MISREAD
                if is_misread:
                    title = (
                        f"Learn that '{cand.wrong_name}' is a misread name "
                        f"({cand.evidence_count}× corrected)"
                    )
                    rationale = (
                        f"Extraction read the seller's name as "
                        f"'{cand.wrong_name}' {cand.evidence_count} times and you "
                        f"corrected it each time to a near-identical name — the "
                        f"mark of a stylized logo being read as text rather than "
                        f"the wrong party being picked. Approve to teach "
                        f"extraction to read this seller's name from the "
                        f"plain-text legal name instead of the logo."
                    )
                else:
                    title = (
                        f"Learn that '{cand.wrong_name}' is a buyer, not a seller "
                        f"({cand.evidence_count}× corrected)"
                    )
                    rationale = (
                        f"Extraction picked '{cand.wrong_name}' as the merchant "
                        f"{cand.evidence_count} times and you corrected it each "
                        f"time. Approve to teach extraction that this name is the "
                        f"buyer/recipient so it finds the real seller next time."
                    )
                proposal, err = cap.write_proposal(
                    root,
                    "receipt-exemplar",
                    target=target,
                    title=title,
                    description=cand.lesson,
                    rationale=rationale,
                    proposed_by="receipt-exemplars",
                    examples=list(cand.correct_examples),
                    payload={
                        "exemplar_id": cand.exemplar_id,
                        "key_slug": cand.key_slug,
                        "doc_type": cand.doc_type,
                        "signature": cand.signature,
                        "wrong_name": cand.wrong_name,
                        "correct_examples": list(cand.correct_examples),
                        "lesson": cand.lesson,
                        "evidence_count": cand.evidence_count,
                        "error_class": cand.error_class,
                    },
                )
                if proposal is None or err:
                    continue
                if not already:
                    self._emit_activity(
                        action="receipt_exemplar_proposed",
                        summary=(
                            f"Learned that '{cand.wrong_name}' is a misread "
                            f"name after {cand.evidence_count} corrections"
                            if is_misread else
                            f"Learned that '{cand.wrong_name}' is a buyer (not a "
                            f"seller) after {cand.evidence_count} corrections"
                        ),
                        details={
                            "key_slug": cand.key_slug,
                            "wrong_name": cand.wrong_name,
                            "evidence_count": cand.evidence_count,
                            "error_class": cand.error_class,
                            "proposal_id": proposal.proposal_id,
                        },
                        importance="medium",
                    )
        except Exception:
            log.debug("_maybe_propose_exemplar failed (non-fatal)", exc_info=True)

    def _resolve_exemplar_block(self, merchant_slug: str, document_type: str) -> str:
        """Render the approved buyer-vs-seller exemplar block for a merchant.

        Returns "" when the merchant has no approved exemplars, the feature is
        disabled, or the paths aren't wired. Bounded by the skill's count +
        char caps. Never raises — a broken exemplar store must not break a
        re-extraction.
        """
        try:
            if self._vault_paths is None or not merchant_slug:
                return ""
            from . import exemplar_store as ex

            cfg = ex.resolve_config(self._skill_loader)
            if not cfg.get("enabled", True):
                return ""
            approved_dir = self._vault_paths.resolve("system/finance-exemplars/approved")
            approved = ex.load_approved(approved_dir, merchant_slug)
            lessons = ex.select_for_injection(
                approved,
                doc_type=document_type or "",
                max_exemplars=int(cfg.get("max_exemplars_per_prompt", 3)),
                max_chars=int(cfg.get("max_exemplar_chars", 800)),
            )
            return ex.render_injection_block(lessons)
        except Exception:
            log.debug("_resolve_exemplar_block failed (non-fatal)", exc_info=True)
            return ""

    def _resolve_first_pass_exemplar_block(self, source_text: str) -> str:
        """Pre-empt the misread on the FIRST extraction pass (Phase 3).

        The merchant isn't resolved yet, so this matches approved exemplars'
        misread names against the raw OCR / PDF text — when the document shows
        a party we keep misreading as the merchant, inject the lesson up front
        so extraction picks the seller on the FIRST try instead of needing a
        correction-triggered re-read.

        Gated behind ``inject_on_first_pass`` (default off). Returns "" when
        disabled, no text, or no match. Never raises.
        """
        try:
            if self._vault_paths is None or not source_text:
                return ""
            from . import exemplar_store as ex

            cfg = ex.resolve_config(self._skill_loader)
            if not cfg.get("enabled", True) or not cfg.get("inject_on_first_pass", False):
                return ""
            approved = ex.list_all_approved(
                self._vault_paths.resolve("system/finance-exemplars/approved"),
            )
            lessons = ex.select_for_injection_by_text(
                approved,
                source_text,
                max_exemplars=int(cfg.get("max_exemplars_per_prompt", 3)),
                max_chars=int(cfg.get("max_exemplar_chars", 800)),
            )
            return ex.render_injection_block(lessons)
        except Exception:
            log.debug("_resolve_first_pass_exemplar_block failed (non-fatal)", exc_info=True)
            return ""

    @staticmethod
    def _txn_to_draft(txn: Transaction) -> TransactionDraft:
        """Reconstruct a ``TransactionDraft`` from a ledger ``Transaction`` row.

        Reverse of ``_draft_to_txn``. Used by ``correct_draft`` as a fallback
        when the pending markdown is missing. Delegates to the single shared
        mapper in storage.py (the reopen route re-materialises the pending
        file through the same function — two copies would drift).
        """
        from agntspace.finance.storage import draft_from_transaction

        return draft_from_transaction(txn)

    @staticmethod
    def _draft_to_txn(draft: TransactionDraft) -> Transaction:
        """Build a status=draft ``Transaction`` from a ``TransactionDraft``.

        Single source for the draft → ledger-row mapping, shared by
        ``_persist_draft_to_ledger`` (initial insert) and
        ``reextract_draft`` (in-place replace). Preserves every accounting
        field through the boundary — keeping the two paths in lockstep so a
        re-extract never silently drops a field the initial ingest carried.
        """
        return Transaction(
            txn_id=draft.draft_id,
            txn_date=draft.txn_date,
            merchant_slug=draft.merchant_slug,
            # The draft's merchant was READ OFF the document by the
            # extraction pass. A later hand-correction restamps it "user"
            # through the reassign route; nothing else writes this here.
            merchant_source=(
                MERCHANT_SOURCE_EXTRACTED if draft.merchant_slug else ""
            ),
            currency=draft.currency,
            total=draft.total,
            tax=draft.tax,
            project_slug=draft.project_slug,
            status=TransactionStatus.DRAFT,
            items=draft.items,
            payment_method=draft.payment_method,
            source_file=draft.source_file,
            content_hash=draft.content_hash,
            correlation_id=draft.correlation_id,
            notes=draft.notes,
            receipt_number=draft.receipt_number,
            document_type=draft.document_type,
            subtotal=draft.subtotal,
            vendor_tax_id=draft.vendor_tax_id,
            vendor_address=draft.vendor_address,
            due_date=draft.due_date,
            discount_total=draft.discount_total,
            discount_description=draft.discount_description,
            tip=draft.tip,
            rounding=draft.rounding,
            tax_breakdown=draft.tax_breakdown,
            buyer_tax_id=draft.buyer_tax_id,
            reverse_charge=draft.reverse_charge,
            audit_flags=draft.audit_flags,
            txn_type=draft.txn_type,
            extraction_model=draft.extraction_model,
        )

    def _emit_activity(
        self,
        *,
        action: str,
        summary: str,
        details: dict | None = None,
        importance: str = "medium",
    ) -> None:
        """Write to ``ActivityLogger`` if wired. Never raises.

        The activity logger buffers in-memory before persisting to
        SQLite, so this surface is resilient to the same lock
        contention that swallows ledger commits. Closes the
        silent-dashboard failure mode where every observability
        surface was itself one of the silently-failed substrates
        (BAUHAUS receipt, 2026-04-29).
        """
        if self._activity is None:
            return
        try:
            self._activity.log(  # type: ignore[union-attr]
                category="finance",
                action=action,
                summary=summary,
                details=details or {},
                importance=importance,
            )
        except Exception:
            # Broken activity logger must never break ingest. The
            # rotating Python log will still capture it.
            log.debug(
                "Finance ingest: activity_logger.log raised (non-fatal)",
                exc_info=True,
            )

    async def _replace_draft_rows(self, draft: TransactionDraft) -> bool:
        """Replace a draft's rows in the ledger AND re-run categorization.

        **The ONLY sanctioned way to swap a draft's extracted rows.** Call
        ``FinanceLedger.replace_draft_extraction`` directly and you re-open the
        2026-08-06 bug: categorization was wired to a CALLER (``ingest``) rather
        than to the state transition, so it held for exactly one of the five
        methods that replace a row set. The other four — ``reextract_draft``,
        ``repair_draft_discounts`` (twice), ``correct_draft`` and
        ``resolve_annotation`` — are the Re-extract / Repair discounts / Edit
        fields / resolve buttons on the draft card, i.e. every path where the
        user is looking straight at the result. Re-extract in particular mints
        NEW ``item_id``s, so no prior category can survive it: the user pressed
        a button and got 36 blank category cells back.

        Nothing was permanently lost — ``UncategorizedDraftSweep`` re-queues
        drafts with unplaced lines — but that is a repair loop with a 30-minute
        age floor and a 6-hour cadence, and the requirement is "items are never
        uncategorized", which is a write-time property. A sweep can bound the
        damage; it cannot deliver "never". So the schedule belongs HERE, beside
        the write, where a sixth writer inherits it for free.

        Scheduling on every replace is cheap and idempotent: ``suggest_all``
        only classifies lines that are still unplaced, so a repair/edit that
        changed nothing about categories enqueues a near no-op, deduplicated
        job. Gated on the ledger actually accepting the replace, exactly as the
        ingest path gates on ``ledger_persisted`` — ``suggest_all`` READS the
        row it is about to classify.

        Enforced by ``tests/arch/test_draft_rows_reschedule.py``.
        """
        if self._ledger is None:
            return False
        replaced = await self._ledger.replace_draft_extraction(
            self._draft_to_txn(draft),
        )
        await self._schedule_suggestion(draft.draft_id, replaced)
        return replaced

    async def _schedule_suggestion(self, draft_id: str, ledger_persisted: bool) -> None:
        """Schedule the post-ingest categorize + attribute pass with GUARANTEED
        completion (Rule 10 + Rule 15d).

        The ``SuggestionEngine``'s Layer B is an LLM call. Previously this was a
        fire-and-forget ``asyncio.create_task`` that VANISHED if the process
        restarted mid-call or the LLM blipped — leaving a receipt's categories
        silently empty with nothing ever retrying (the exact bug that left the
        OXXO / Bauhaus drafts uncategorized). Now it enqueues a durable,
        deduplicated ``finance_suggest`` work-queue job: a ``needs_llm`` job that
        survives a restart, defers while the LLM is unhealthy, drains the moment
        it recovers, and retries on failure until the categories land. The job is
        idempotent — ``suggest_all`` only LLM-classifies still-uncategorized
        lines, so a re-run after a partial success is a near no-op.

        Gated on ``ledger_persisted`` because ``suggest_all`` READS the ledger
        row. Falls back to the legacy inline fire-and-forget pass ONLY when the
        work queue isn't wired (minimal / test setups) so behavior degrades
        gracefully rather than dropping categorization entirely. Never raises.
        """
        if self._suggestions is None or not ledger_persisted:
            return
        if self._work_queue is not None:
            try:
                await self._work_queue.enqueue(
                    "finance_suggest",
                    {"draft_id": draft_id},
                    deduplicate=True,
                )
                return
            except Exception:
                log.exception(
                    "Failed to enqueue finance_suggest for %s; "
                    "falling back to inline pass", draft_id,
                )
        # No queue (or enqueue raised) → legacy inline best-effort.
        try:
            asyncio.create_task(self._safe_suggest_all(draft_id))
        except Exception:
            log.exception("Failed to schedule inline suggestion for %s", draft_id)

    async def _safe_suggest_all(self, draft_id: str) -> None:
        """Wrap ``SuggestionEngine.suggest_all`` so its exceptions never
        leak into the asyncio task layer (would print a noisy
        ``Task exception was never retrieved`` traceback at GC time).
        """
        try:
            await self._suggestions.suggest_all(draft_id)  # type: ignore[union-attr]
        except Exception as exc:
            log_llm_failure(
                log, "Suggestion pass failed for draft %s", draft_id, exc=exc,
            )

    # ────────────────────────────────────────────────────────────────────
    # Extraction — image vs PDF
    # ────────────────────────────────────────────────────────────────────
    @staticmethod
    def _currency_looks_invalid(currency: str) -> bool:
        """ISO 4217 codes are exactly 3 ASCII letters. Anything else means
        the first extraction pass didn't read the currency cleanly."""
        c = (currency or "").strip()
        return len(c) != 3 or not c.isascii() or not c.isalpha()

    @staticmethod
    def _items_look_synthesized(draft: TransactionDraft) -> bool:
        """True when the draft carries ONLY the engine's synthesised fallback
        line (``_build_draft`` creates one ``description=merchant, amount=total``
        row when the model read no items). Used to surface the honest
        ``no_line_items_read`` flag. Conservative — requires the exact fallback
        signature so a real single-row receipt isn't mistaken for synthesised.
        """
        items = draft.items
        if len(items) != 1:
            return False
        it = items[0]
        return (
            it.amount == draft.total
            and it.description == (draft.merchant_raw or "Receipt total")
            and not it.quantity
            and not it.unit_price
            and not it.item_code
        )

    async def _maybe_reextract_with_hints(
        self,
        *,
        draft: TransactionDraft,
        path: Path,
        ext: str,
        content_hash: str,
        source_logical_path: str,
        first_pass_flags: list[str],
        first_pass_item_count: int = -1,
    ) -> TransactionDraft:
        """Re-read the receipt once when the first pass shows trouble.

        Returns the (possibly improved) draft. Never raises — any failure
        leaves the first-pass draft untouched. Two trouble classes, at most
        ONE extra LLM call:

          A) **hint-guided** (F2): the resolved merchant carries non-empty
             ``extraction_hints`` AND the first pass shows currency/
             reconciliation trouble. The hints are prepended to the prompt.
          B) **completeness** (2026-06-06): the first pass read ZERO line
             items on a receipt with a real total. Re-read with the
             ``_COMPLETENESS_DIRECTIVE`` so the model transcribes every row.
             Fires INDEPENDENT of merchant hints, and the re-read is adopted
             ONLY when it genuinely reads more items — never a regression.

        The re-extracted draft keeps the original ``draft_id`` +
        ``source_file`` + resolved ``merchant_slug``. Audit flags are
        recomputed on the new content. Emits a low-importance activity event.
        """
        if not _REEXTRACT_WITH_HINTS_ENABLED:
            return draft
        # A segmented read is already the deepest, most expensive strategy —
        # one header pass plus one call per band. Re-running it through the
        # generic re-read machinery multiplies that by every trouble class
        # (measured 2026-08-04: 4 full segmented reads = 28 vision calls for a
        # single receipt, ~14 min on a local model). It also cannot help:
        # re-reading the SAME bands with the SAME model converges to the same
        # answer, which is the lesson the reconcile loop itself is built on.
        # A segmented draft that doesn't reconcile keeps `totals_mismatch` +
        # `segmented_extraction` for the user to review — surfacing a bad
        # merge is the safety net's job, not silently re-grinding it.
        if "segmented_extraction" in (first_pass_flags or ()):
            return draft

        # Resolve merchant hints (may be empty — the completeness class needs
        # no merchant at all).
        hints = ""
        if draft.merchant_slug and self._merchants is not None:
            try:
                merchant = await self._merchants.get(draft.merchant_slug)
            except Exception:
                merchant = None
            hints = (
                (getattr(merchant, "extraction_hints", "") or "").strip()
                if merchant else ""
            )

        # Approved buyer-vs-seller exemplars for the (misread) first-pass
        # merchant. Folded into the merchant_hints block so the existing
        # injection envelope carries them. Keyed on draft.merchant_slug — the
        # name extraction picked, which the exemplar store keys on too.
        identity_block = self._resolve_exemplar_block(draft.merchant_slug, draft.document_type)
        identity_trouble = bool(identity_block)
        if identity_block:
            hints = f"{hints}\n\n{identity_block}".strip() if hints else identity_block

        # Trouble class A — hint-guided (merchant has extraction_hints AND
        # currency/reconciliation trouble).
        hint_trouble = bool(hints) and (
            self._currency_looks_invalid(draft.currency)
            or bool(_REEXTRACT_TROUBLE_FLAGS.intersection(first_pass_flags))
        )
        # Trouble class B — completeness (the model read no items).
        no_items_trouble = first_pass_item_count == 0 and draft.total != "0.00"
        # Trouble class C — summary-field (2026-06-17). The cheap first-pass
        # model misread a load-bearing summary field (total / VAT / totals
        # reconciliation). Fires INDEPENDENT of merchant hints — the BAUHAUS
        # class where the auto-routed small model reads every line item but
        # returns total=0.00 on a receipt whose total is printed in plain view.
        summary_trouble = bool(_SUMMARY_TROUBLE_FLAGS.intersection(first_pass_flags))
        if (
            not hint_trouble and not no_items_trouble
            and not summary_trouble and not identity_trouble
        ):
            return draft

        # Escalate the model when the summary fields are the problem — the
        # strongest installed vision model is far likelier to read the
        # total/VAT/discount-sign the cheap auto-pick fumbled. An explicitly
        # configured receipt model still wins (the user pinned it on purpose);
        # otherwise reach for the strongest installed. Other trouble classes
        # keep the cheap default (a missing-items re-read doesn't need the heavy
        # model). `_extract` normalizes bare names → ``ollama/<name>``.
        if summary_trouble or identity_trouble:
            reread_model = (
                self._resolve_receipt_vision_model()
                or self._resolve_escalation_model()
                or None
            )
        else:
            reread_model = self._resolve_receipt_vision_model() or None

        try:
            re_extracted = await self._extract(
                path, ext, merchant_hints=hints,
                completeness=(no_items_trouble or summary_trouble),
                model=reread_model,
            )
        except Exception as exc:
            log_llm_failure(
                log, "re-extraction failed for %s — keeping first pass",
                draft.draft_id, exc=exc,
            )
            return draft
        if isinstance(re_extracted, ExtractionFailure):
            # Re-read produced nothing usable — keep the first-pass draft, but
            # if the re-read failed TRANSIENTLY (timeout / unreachable model)
            # enqueue a work-queue retry so the corrupted draft doesn't sit
            # frozen in Pending until the user notices. The retry re-reads with
            # the strongest installed model once the LLM is healthy again.
            # (2026-06-25 — the Plantagen freeze: the summary-trouble re-read
            # timed out and the bad first pass was kept with no retry.)
            log.info(
                "re-extraction returned a failure for %s (%s) — keeping first pass",
                draft.draft_id,
                re_extracted.kind,
            )
            self._maybe_enqueue_reextract_retry(draft, re_extracted)
            return draft

        # Count the real items the re-read produced.
        _re_raw = re_extracted.get("line_items") or re_extracted.get("items") or []
        re_item_count = len(_re_raw) if isinstance(_re_raw, list) else 0

        # Rebuild the draft from the re-read, preserving the stable identity
        # fields + the already-resolved merchant. Built BEFORE the adoption
        # decision so the summary class can compare the re-read's audit flags.
        rebuilt = self._build_draft(
            draft_id=draft.draft_id,
            extracted=re_extracted,
            source_file=draft.source_file,
            content_hash=content_hash,
        )
        rebuilt = replace(rebuilt, merchant_slug=draft.merchant_slug)
        # Recompute audit flags on the new content, preserving the
        # merchant-resolution flags that aren't recomputable from extraction
        # alone (e.g. merchant_auto_created).
        new_flags = self._validate(rebuilt)

        # NEVER regress — adoption rule per trouble class:
        #  - hint_trouble: always adopt (it's fixing currency/totals).
        #  - no_items_trouble: adopt only if it read strictly more items.
        #  - summary_trouble: adopt if the total became readable OR the count
        #    of summary-trouble flags strictly dropped. A re-read that still
        #    can't read the total (and didn't reduce summary trouble) must not
        #    overwrite the first pass.
        adopt = hint_trouble
        if no_items_trouble and re_item_count > first_pass_item_count:
            adopt = True
        if summary_trouble:
            first_summary = _SUMMARY_TROUBLE_FLAGS.intersection(first_pass_flags)
            new_summary = _SUMMARY_TROUBLE_FLAGS.intersection(new_flags)
            if (draft.total == "0.00" and rebuilt.total != "0.00") or (
                len(new_summary) < len(first_summary)
            ):
                adopt = True
            # Merchant-clear: if the first pass read the buyer as the merchant
            # and the re-read no longer does, adopt — the stronger model + the
            # seller-not-buyer prompt recovered the real vendor. (The count
            # check above usually covers this, but make the merchant-fix
            # explicit so a re-read that swaps one summary flag for another
            # still adopts when it fixed the merchant.)
            if (
                "merchant_is_buyer" in first_pass_flags
                and "merchant_is_buyer" not in new_flags
            ):
                adopt = True
        if not adopt:
            log.info(
                "re-read of %s did not improve (items %d→%d, total %s→%s) — "
                "keeping first pass",
                draft.draft_id, first_pass_item_count, re_item_count,
                draft.total, rebuilt.total,
            )
            return draft
        # Carry over merchant-resolution flags that aren't recomputable from
        # extraction alone (e.g. merchant_auto_created). EXCLUDE
        # merchant_is_buyer — it IS recomputed by _validate on the re-read, so
        # preserving the first-pass value would wrongly re-flag a draft whose
        # merchant the re-read just corrected.
        preserved = [
            f for f in first_pass_flags
            if f not in _REEXTRACT_TROUBLE_FLAGS
            and f.startswith("merchant_")
            and f != "merchant_is_buyer"
        ]
        for f in preserved:
            if f not in new_flags:
                new_flags.append(f)
        try:
            dupe_flags = await self._check_duplicates(rebuilt)
            new_flags.extend(dupe_flags)
        except Exception:
            pass
        if new_flags:
            rebuilt = replace(rebuilt, audit_flags=tuple(new_flags))

        # Branch the action name so the feed shows which lever fired. The
        # hint-guided class keeps its established ``receipt_reextracted_with_hints``
        # action (consumers + tests rely on it); the summary class (model
        # escalation for a missed total) and the completeness class each get
        # their own action.
        if hint_trouble:
            action = "receipt_reextracted_with_hints"
            trouble = "hints"
            blurb = f"with {draft.merchant_slug} extraction hints"
        elif summary_trouble:
            action = "receipt_reextracted_summary"
            trouble = "summary"
            blurb = "with a stronger model to recover the total/VAT"
        else:
            action = "receipt_reextracted_for_items"
            trouble = "no_items"
            blurb = "for missing line items"
        self._emit_activity(
            action=action,
            summary=f"Re-read {getattr(path, 'name', str(path))} {blurb}",
            details={
                "draft_id": draft.draft_id,
                "merchant_slug": draft.merchant_slug,
                "trouble": trouble,
                "reread_model": reread_model or "(provider default)",
                "first_pass_item_count": first_pass_item_count,
                "reread_item_count": re_item_count,
                "first_pass_currency": draft.currency,
                "reread_currency": rebuilt.currency,
                "first_pass_total": draft.total,
                "reread_total": rebuilt.total,
                "source_logical_path": source_logical_path,
            },
            importance="low",
        )
        return rebuilt

    def _line_items_reconcile_gap(self, draft: TransactionDraft):
        """Smallest ``|sum(line items) − target|`` across the US / EU / subtotal
        conventions, or ``None`` when it can't be computed (no items, zero
        total, parse failure). The SINGLE definition of "do the line items add
        up" — shared by ``_validate`` (to flag ``totals_mismatch``) and
        ``_reconcile_correction_loop`` (to decide whether to retry + pick the
        best attempt). Returns a ``Decimal`` on success.
        """
        from decimal import Decimal, InvalidOperation

        if not draft.items or draft.total == "0.00":
            return None
        try:
            items_sum = Decimal(sum(Decimal(it.amount) for it in draft.items))
        except (InvalidOperation, ArithmeticError, ValueError):
            return None
        # The convention math itself lives in ``annotations`` so the
        # annotation verdict ("does the printed total include this row?") is
        # computed against the SAME definition this flags against — two
        # definitions of "do the items add up" would eventually disagree, and
        # the disagreement would surface as a contradiction to the user.
        return _reconcile_gap_for_sum(items_sum, draft)

    def _resolve_reconcile_loop(self) -> tuple[bool, int, str]:
        """``(enabled, max_attempts, directive_template)`` for the reconcile
        loop, from ``extraction.yaml::reconcile_loop``. Fail-open to the in-code
        defaults (enabled, 2 attempts, fallback template). Never raises.
        """
        enabled, max_attempts, template = True, 2, _RECONCILE_DIRECTIVE_FALLBACK
        if self._skill_loader is None:
            return enabled, max_attempts, template
        try:
            cfg = self._skill_loader.load_skill_config_file(
                "receipt-ingest", "extraction.yaml",
            )
        except Exception:
            return enabled, max_attempts, template
        block = cfg.get("reconcile_loop") if isinstance(cfg, dict) else None
        if not isinstance(block, dict):
            return enabled, max_attempts, template
        if "enabled" in block:
            enabled = bool(block["enabled"])
        try:
            v = int(block.get("max_attempts", max_attempts))
            if v >= 0:
                max_attempts = v
        except (TypeError, ValueError):
            pass
        tpl = block.get("directive_template")
        if isinstance(tpl, str) and tpl.strip():
            template = tpl
        return enabled, max_attempts, template

    def _build_reconcile_directive(self, draft: TransactionDraft, gap, template: str) -> str:
        """Render the correction directive: the discrepancy between the line
        items and the printed total, plus targeted re-read hints. Degrades to
        the fallback template if the configured one can't be formatted."""
        from decimal import Decimal

        try:
            items_sum = sum(Decimal(it.amount) for it in draft.items)
        except Exception:
            items_sum = Decimal("0")
        fields = {
            "items_sum": f"{items_sum:.2f}",
            "total": draft.total,
            "currency": draft.currency or "",
            "gap": f"{gap:.2f}",
        }
        try:
            return template.format(**fields)
        except (KeyError, IndexError, ValueError):
            return _RECONCILE_DIRECTIVE_FALLBACK.format(**fields)

    async def _reconcile_correction_loop(
        self, *, draft: TransactionDraft, path: Path, ext: str,
        content_hash: str, merchant_hints: str = "",
    ) -> TransactionDraft:
        """Iteratively re-read when the line items don't reconcile to the
        PRINTED TOTAL, feeding the specific discrepancy back each round so the
        model fixes the amounts it misread instead of re-guessing blind. The
        printed total is ground truth.

        Adopts ONLY an attempt that actually RECONCILES within tolerance and
        doesn't drop line items; otherwise keeps the first pass (the
        ``totals_mismatch`` flag stays for the user). Bounded by
        ``max_attempts``. Never raises — a broken loop must not break ingest.
        """
        from decimal import Decimal

        try:
            enabled, max_attempts, template = self._resolve_reconcile_loop()
            if not enabled or max_attempts <= 0:
                return draft
            if not draft.items or draft.total == "0.00":
                return draft
            # Same bound as the hint/completeness re-read: a segmented draft is
            # already the deep path, and re-reading identical bands with the
            # same model converges to the same numbers. Leave `totals_mismatch`
            # standing so the user reviews the merge.
            if "segmented_extraction" in (draft.audit_flags or ()):
                return draft
            tolerance = Decimal(str(_currency_tolerance(
                draft.currency, default=self._currency_precision,
            )))
            gap = self._line_items_reconcile_gap(draft)
            if gap is None or gap <= tolerance:
                return draft  # already reconciles (or can't compute)
            # Don't loop on a legitimately truncated / summarized item list —
            # mirrors the _validate suppression.
            if len(draft.items) >= self._resolve_max_line_items():
                return draft

            # Precision-critical re-read → strongest available vision model
            # (an explicitly-pinned receipt model still wins).
            model = (
                self._resolve_receipt_vision_model()
                or self._resolve_escalation_model()
                or None
            )
            directive = self._build_reconcile_directive(draft, gap, template)
            combined = (
                f"{merchant_hints}\n\n{directive}" if merchant_hints else directive
            )
            orig_count = len(draft.items)
            best_draft: TransactionDraft | None = None
            best_gap = gap
            attempts_made = 0
            for _ in range(max_attempts):
                try:
                    re_extracted = await self._extract(
                        path, ext, merchant_hints=combined,
                        completeness=True, model=model,
                    )
                except Exception as exc:
                    log_llm_failure(
                        log, "reconcile loop: re-extract failed for %s",
                        draft.draft_id, exc=exc,
                    )
                    break
                attempts_made += 1
                if isinstance(re_extracted, ExtractionFailure):
                    break
                rebuilt = self._build_draft(
                    draft_id=draft.draft_id, extracted=re_extracted,
                    source_file=draft.source_file, content_hash=content_hash,
                )
                rebuilt = replace(
                    rebuilt, merchant_slug=draft.merchant_slug,
                    project_slug=draft.project_slug,
                )
                if _DISCOUNT_SIGN_REPAIR_ENABLED:
                    repaired = self._repair_discount_signs(rebuilt)
                    if repaired is not None:
                        rebuilt = repaired
                new_gap = self._line_items_reconcile_gap(rebuilt)
                if new_gap is None:
                    continue
                # Adopt only a reconciling attempt that didn't drop items —
                # never accept a "reconciliation" achieved by losing lines.
                if (
                    new_gap <= tolerance
                    and len(rebuilt.items) >= orig_count
                    and new_gap < best_gap
                ):
                    best_draft, best_gap = rebuilt, new_gap
                    break  # reconciled — stop
            if best_draft is None:
                return draft  # no attempt reconciled — keep first pass + flag

            # Recompute flags on the adopted re-read; carry merchant-resolution
            # flags _validate can't recompute, add dupe flags.
            new_flags = self._validate(best_draft)
            preserved = [
                f for f in (draft.audit_flags or ())
                if f.startswith("merchant_") and f != "merchant_is_buyer"
                and f not in new_flags
            ]
            new_flags.extend(preserved)
            try:
                new_flags.extend(await self._check_duplicates(best_draft))
            except Exception:
                pass
            best_draft = replace(best_draft, audit_flags=tuple(new_flags))
            self._emit_activity(
                action="receipt_reconciled",
                summary=(
                    f"Re-read {getattr(path, 'name', str(path))} {attempts_made}x "
                    f"to reconcile line items to the printed total"
                ),
                details={
                    "draft_id": draft.draft_id,
                    "merchant_slug": draft.merchant_slug,
                    "attempts": attempts_made,
                    "reread_model": model or "(provider default)",
                    "first_pass_gap": f"{gap:.2f}",
                    "final_gap": f"{best_gap:.2f}",
                    "total": draft.total,
                    "currency": draft.currency,
                },
                importance="low",
            )
            return best_draft
        except Exception:
            log.debug("reconcile loop failed (non-fatal)", exc_info=True)
            return draft

    # ────────────────────────────────────────────────────────────────────
    # Multi-receipt split (2026-08-16)
    # ────────────────────────────────────────────────────────────────────
    def _park_failed_crop(self, crop_path: Path, sub: IngestResult, *, n: int, total: int) -> None:
        """Move a split crop whose ingest failed into ``finance/inbox/quarantine/``
        with a ``.reason.txt`` sidecar in the watcher's format (Failure kind /
        Reason / What to do), so the quarantine surface lists it. Never
        raises; a park that fails just logs — the crop then stays where the
        split left it, which was the previous (invisible) behaviour."""
        if self._vault_paths is None:
            return
        try:
            if not crop_path.exists():
                return
            qdir = self._vault_paths.resolve("finance/inbox/quarantine")
            qdir.mkdir(parents=True, exist_ok=True)
            dest = qdir / crop_path.name
            seq = 1
            while dest.exists():
                dest = qdir / f"{crop_path.stem}-{seq}{crop_path.suffix}"
                seq += 1
            shutil.move(str(crop_path), str(dest))
            failure = getattr(sub, "failure", None)
            lines = [f"Split crop {n}/{total} could not be read as a receipt."]
            if failure is not None and getattr(failure, "kind", ""):
                lines += [
                    f"Failure kind: {failure.kind}",
                    f"Reason: {getattr(failure, 'reason', '') or 'unknown'}",
                    f"What to do: {getattr(failure, 'suggested_action', '') or 'unknown'}",
                ]
            else:
                lines.append(f"Last error: {sub.error or 'unknown'}")
            lines += [
                "",
                "This image is one region cut out of a photo that held several "
                "receipts. If it is not a receipt at all, delete it; if the split cut "
                "it wrong, undo the split on one of the sibling drafts and re-send "
                "the photo.",
            ]
            dest.with_suffix(dest.suffix + ".reason.txt").write_text(
                "\n".join(lines) + "\n", encoding="utf-8",
            )
            log.info("parked failed split crop %s -> quarantine", crop_path.name)
        except Exception:
            log.debug("could not park failed split crop %s", crop_path, exc_info=True)

    def _emit_split_detection(
        self, *, outcome: str, path: Path, decision: Any, forced: bool,
        content_hash: str,
    ) -> None:
        """Hardening #3 (2026-08-16): ONE low-importance event per detection
        outcome so the confidence floor can be tuned on EVIDENCE. Without a
        counter there is no way to know whether 0.75 is right for this
        user's photos. ``outcome`` ∈ split · consensus_split · suspected ·
        single · failed. Every field is measured (Rule 20) — nothing here is
        an estimate. Never raises."""
        raw = getattr(decision, "raw", {}) or {}
        self._emit_activity(
            action="receipt_split_detection",
            summary=f"Multi-receipt detection: {outcome} ({getattr(path, 'name', path)})",
            details={
                "outcome": outcome,
                "count": int(getattr(decision, "count", 0) or 0),
                "confidence": round(float(getattr(decision, "confidence", 0.0) or 0.0), 3),
                "confident": bool(getattr(decision, "confident", False)),
                "reason": str(getattr(decision, "reason", "") or ""),
                "suspected_count": int(raw.get("suspected_count", 0) or 0),
                "consensus": raw.get("consensus") or [],
                "forced": bool(forced),
                "parent_hash": (content_hash or "")[:12],
                "filename": getattr(path, "name", str(path)),
            },
            importance="low",
        )

    async def _maybe_split_multi_receipt(
        self, path: Path, ext: str, *, content_hash: str, source_logical_path: str,
        force: bool = False, inherit_flags: tuple[str, ...] = (),
    ) -> IngestResult | list[str]:
        """Detect several receipts in ONE image; split + ingest each, or
        return the audit flags the single-draft path should carry.

        Returns an ``IngestResult`` (``drafts`` = one per receipt, ``draft``
        = the first) when a CONFIDENT split happened, else a list of flags:
        ``[]`` for a plain single receipt, ``["multiple_receipts_suspected"]``
        when the model claimed >= 2 but not confidently enough to act on.
        Never raises — every failure is "don't split".

        ``force`` (the manual Split route) ignores the YAML ``enabled``
        switch and the confidence floor: the user has ASKED for the split, so
        the only remaining refusals are structural (fewer than 2 usable
        regions, crop failure).

        Engine: ``finance/receipt_split.py``; strategy:
        ``receipt-split/config/split.yaml``.
        """
        from agntspace.finance import receipt_split as rs

        cfg = rs.load_split_config(self._skill_loader)
        if not force and not cfg.enabled:
            return []
        if self._llm is None:
            return []
        try:
            image_bytes = path.read_bytes()
        except OSError:
            return []
        media_type = self._mime_for_ext(ext)
        decision = await rs.detect_regions(
            self._llm, image_bytes, media_type, cfg,
            timeout_s=float(self._llm_timeout("receipt_vision")),
        )
        confident = decision.confident or (
            force and decision.count >= 2 and len(decision.regions) == decision.count
        )
        if not confident:
            # The HIGHEST count any sample claimed — a hint seen on sample 1
            # survives an empty reply on sample 2 (measured: 0.86 / no_json /
            # 0.72 on one real photo). A ">= 2" that was ever said is never
            # silently dropped; the card gets the flag + the Split button.
            suspected = max(decision.count, int(decision.raw.get("suspected_count", 0) or 0))
            if suspected >= 2:
                log.info(
                    "multi-receipt suspected but not split for %s (count=%d suspected=%d conf=%.2f reason=%s)",
                    getattr(path, "name", path), decision.count, suspected, decision.confidence, decision.reason,
                )
                self._emit_split_detection(outcome="suspected", path=path, decision=decision,
                                           forced=force, content_hash=content_hash)
                return ["multiple_receipts_suspected"]
            failed = decision.reason.startswith("call_failed") or decision.reason in ("no_json", "bad_json", "no_llm")
            self._emit_split_detection(outcome="failed" if failed else "single", path=path,
                                       decision=decision, forced=force, content_hash=content_hash)
            return []
        self._emit_split_detection(
            outcome="consensus_split" if decision.raw.get("consensus") else "split",
            path=path, decision=decision, forced=force, content_hash=content_hash,
        )

        # Crop each receipt to its own file BESIDE the original (same folder,
        # `<stem>-<n>.jpg`) so the library keeps them adjacent, then recurse.
        try:
            crops = rs.crop_regions(image_bytes, decision.regions, pad_ratio=cfg.pad_ratio)
        except Exception:
            log.exception("receipt-split cropping failed for %s", path)
            return ["multiple_receipts_suspected"]
        if len(crops) != len(decision.regions):
            # A degenerate box dropped a crop — splitting now would lose a
            # receipt. Keep the whole photo as one draft + let the user decide.
            return ["multiple_receipts_suspected"]

        parent_short = (content_hash or "")[:12] or getattr(path, "stem", "img")
        crop_paths: list[Path] = []
        crop_logicals: list[str] = []
        stem = path.stem
        for n, data in enumerate(crops, start=1):
            crop_path = path.with_name(f"{stem}-{n}.jpg")
            try:
                crop_path.write_bytes(data)
            except OSError:
                log.exception("could not write crop %d for %s", n, path)
                for cp in crop_paths:
                    try:
                        cp.unlink(missing_ok=True)
                    except OSError:
                        pass
                return ["multiple_receipts_suspected"]
            crop_paths.append(crop_path)
            if source_logical_path:
                base = source_logical_path.replace("\\", "/")
                parent_dir = base.rsplit("/", 1)[0] if "/" in base else ""
                crop_logicals.append(f"{parent_dir}/{crop_path.name}" if parent_dir else crop_path.name)
            else:
                crop_logicals.append("")

        total = len(crop_paths)
        drafts: list[TransactionDraft] = []
        failures: list[str] = []
        for n, (crop_path, crop_logical) in enumerate(zip(crop_paths, crop_logicals, strict=True), start=1):
            lineage = f"split_from_multi_receipt:{parent_short}:{n}/{total}"
            sub = await self.ingest(
                crop_path, source_logical_path=crop_logical,
                _split_depth=1, _split_flags=(lineage, *inherit_flags),
            )
            if sub.draft is not None and not sub.error:
                drafts.append(sub.draft)
            else:
                failures.append(f"{n}/{total}: {sub.error or 'no draft'}")
                # Hardening #4 (2026-08-16): a crop the extractor refused
                # (the envelope in a 4-document photo → not_a_receipt) used to
                # be listed in the split event and then LEFT wherever it lay —
                # invisible on every surface. Park it in quarantine with the
                # same sidecar the watcher writes, so the "needs attention"
                # card shows it with View / Restore / Delete and the user can
                # see what the detector thought was a receipt.
                self._park_failed_crop(crop_path, sub, n=n, total=total)

        # The ORIGINAL stays: attach it to the library beside the crops so
        # the user can always see the whole photo. Not a draft of its own.
        if self._vault_paths is not None and source_logical_path and drafts:
            try:
                original_logical = attach_receipt_to_library(
                    self._vault_paths, source_logical_path=source_logical_path,
                    source_physical_path=path, draft_id=f"{drafts[0].draft_id}-original",
                    txn_date=drafts[0].txn_date,
                )
            except Exception:
                original_logical = ""
                log.debug("original attach after split failed for %s", path, exc_info=True)
            # The chat link names the photo the user sent — the whole one.
            await self.record_photo_move(
                source_logical_path, original_logical, drafts[0].draft_id,
            )

        self._emit_activity(
            action="receipt_split_multi",
            summary=(
                f"Split one photo into {len(drafts)} receipt draft(s)"
                + (f" ({len(failures)} failed)" if failures else "")
            ),
            details={
                "parent_hash": content_hash, "count": decision.count,
                "confidence": decision.confidence, "drafts": [d.draft_id for d in drafts],
                "failures": failures, "source_logical_path": source_logical_path,
                "forced": force,
            },
            importance="medium",
        )
        if not drafts:
            # Every crop failed — surface the first failure as THE failure so
            # the caller's honest-reply path renders it; the original is
            # untouched and can be re-sent.
            return IngestResult(error=f"split_all_failed: {'; '.join(failures)[:300]}")
        return IngestResult(draft=drafts[0], drafts=drafts)

    async def split_draft(self, draft_id: str) -> SplitResult:
        """Manual Split (the card's button / `agntspace finance-split`).

        Re-runs multi-receipt detection on an EXISTING draft's source image,
        forcing past the YAML ``enabled`` switch and the confidence floor
        (the user asked). On >= 2 usable regions: crops + ingests each as a
        new draft, marks the merged draft REJECTED (audit trail, never
        deleted), and returns the new ids. The merged draft is left
        untouched on ANY refusal — a split that cannot happen must not cost
        the receipt the user already has.
        """
        draft_id = (draft_id or "").strip()
        if not draft_id:
            return SplitResult(error="empty_draft_id")
        if self._ledger is None:
            return SplitResult(error="ledger_unavailable")
        if self._vault_paths is None:
            return SplitResult(error="vault_paths_unavailable")
        existing = await self._ledger.get_transaction(draft_id)
        if existing is None:
            return SplitResult(error="not_found")
        if existing.status != TransactionStatus.DRAFT:
            return SplitResult(error="not_a_draft", status=existing.status.value)
        source_logical = existing.source_file or ""
        if not source_logical:
            return SplitResult(error="no_source_file")
        try:
            physical = self._vault_paths.resolve(source_logical)
        except Exception:
            return SplitResult(error="source_unresolvable")
        if not physical.exists() or not physical.is_file():
            return SplitResult(error="source_missing")
        ext = physical.suffix.lower()
        if ext not in _IMAGE_EXTS:
            return SplitResult(error=f"unsupported_filetype: {ext}")

        # The children must not dedup against the PARENT's hash (different
        # bytes anyway) nor against each other; and re-ingesting the crops
        # goes through the normal path, so their originals move to library/.
        #
        # A project the USER set on the merged draft is one trip's worth of
        # context every child should be OFFERED (2026-08-16 hardening #1) —
        # it rode on the parent and would otherwise die with it. Carried as
        # `split_parent_project:<slug>`, read by the sibling-context overlay
        # as a fallback offer, never stamped (an offer the user accepts with
        # one click is what makes it a decision, Rule 27). Engine stamps are
        # not context (Rule 27d).
        inherit: tuple[str, ...] = ()
        if existing.project_slug and (existing.project_source or "") in USER_DECIDED_SOURCES:
            inherit = (f"split_parent_project:{existing.project_slug}",)
        outcome = await self._maybe_split_multi_receipt(
            physical, ext, content_hash=existing.content_hash or "",
            source_logical_path=source_logical, force=True, inherit_flags=inherit,
        )
        if not isinstance(outcome, IngestResult):
            # A flag list = "did not split". Say precisely why.
            return SplitResult(
                error="not_splittable",
                reason=(
                    "The detector could not find two or more separate receipts "
                    "in this image with usable boundaries."
                ),
            )
        if outcome.error or not outcome.drafts:
            return SplitResult(error="split_failed", reason=outcome.error)

        # Retire the merged draft — REJECTED, never deleted (audit trail).
        ok = await self._ledger.update_transaction_status(draft_id, TransactionStatus.REJECTED)
        return SplitResult(
            drafts=list(outcome.drafts), parent_id=draft_id, parent_rejected=bool(ok),
        )

    async def unsplit_draft(self, parent_id: str) -> SplitResult:
        """UNDO a split (hardening #2, 2026-08-16): put the merged draft back
        and retire its children.

        The symmetric operation Rule 29 wants — before this, recovering from
        a wrong split meant rejecting N children by hand and re-sending the
        photo. Rules, each a refusal with its own code so the card can say
        why (Rule 26):

        * the parent must exist and be REJECTED (that is what split left it as);
        * children are found by the lineage flag on the parent's content hash;
        * **any VERIFIED child refuses the undo** (409 ``child_verified``) —
          the user made a decision downstream, and an undo that quietly
          rejected an approved receipt would destroy it. Reopen that child
          first if the undo is really wanted;
        * children that are already rejected are left alone (idempotent).

        On success: parent → DRAFT (its pending/ working copy is
        re-materialised by the route, same as reopen), every draft child →
        REJECTED with reason ``unsplit``. Nothing is deleted.
        """
        parent_id = (parent_id or "").strip()
        if not parent_id:
            return SplitResult(error="empty_draft_id")
        if self._ledger is None:
            return SplitResult(error="ledger_unavailable")
        parent = await self._ledger.get_transaction(parent_id)
        if parent is None:
            return SplitResult(error="not_found")
        if parent.status != TransactionStatus.REJECTED:
            return SplitResult(error="parent_not_rejected", status=parent.status.value)
        parent_short = (parent.content_hash or "")[:12]
        if not parent_short:
            return SplitResult(error="no_lineage", reason="This draft has no split lineage to undo.")
        children = await self._ledger.split_children(parent_short)
        children = [(cid, st) for cid, st in children if cid != parent_id]
        if not children:
            return SplitResult(error="no_children", reason="No receipts were split from this photo.")
        verified = [cid for cid, st in children if st == TransactionStatus.VERIFIED.value]
        if verified:
            return SplitResult(
                error="child_verified",
                reason=(
                    f"{len(verified)} of the split receipts were already approved "
                    f"({', '.join(verified)}). Reopen those first if you really want to undo the split."
                ),
            )
        rejected_children: list[str] = []
        for cid, st in children:
            if st == TransactionStatus.DRAFT.value:
                if await self._ledger.update_transaction_status(cid, TransactionStatus.REJECTED):
                    rejected_children.append(cid)
        ok = await self._ledger.update_transaction_status(parent_id, TransactionStatus.DRAFT)
        if not ok:
            return SplitResult(error="restore_failed", reason="Could not restore the merged draft.")
        self._emit_activity(
            action="receipt_unsplit",
            summary=f"Undid a split: restored {parent_id}, retired {len(rejected_children)} child draft(s)",
            details={"parent": parent_id, "children_rejected": rejected_children,
                     "children_seen": [c for c, _ in children]},
            importance="medium",
        )
        restored = await self._ledger.get_transaction(parent_id)
        return SplitResult(
            drafts=[restored] if restored is not None else [],
            parent_id=parent_id, parent_rejected=False,
        )

    async def _extract(
        self, path: Path, ext: str, *, merchant_hints: str = "",
        completeness: bool = False, model: str | None = None,
    ) -> dict | ExtractionFailure:
        """Dispatch by file type. Returns parsed JSON dict on success,
        ``ExtractionFailure`` on any failure (closed-enum kind + reason +
        suggested action). Callers translate the failure into
        ``IngestResult(failure=...)`` which carries through to the
        Telegram intercept + watcher + activity event.

        ``merchant_hints`` (F2) — when non-empty, prepended to the
        extraction prompt for the conditional re-extraction pass. Empty on
        the first pass (the merchant isn't known yet).

        ``completeness`` — when True, prepend the ``_COMPLETENESS_DIRECTIVE``
        so the model is told to transcribe every itemised row. Used only by
        the completeness re-extraction pass (first pass passes False).

        ``model`` — when non-empty, an explicit vision/text model override
        for this extraction (the "re-extract with a stronger model" path).
        None/empty = inherit the provider's default vision routing. Bare Ollama
        names (from the picker / YAML) are normalized to ``ollama/<name>`` here
        — the single chokepoint — so LiteLLM routes them to the local endpoint.
        """
        model = self._normalize_vision_model(model)
        if ext in _IMAGE_EXTS:
            return await self._extract_image(
                path, merchant_hints=merchant_hints, completeness=completeness,
                model=model,
            )
        if ext in _PDF_EXTS:
            return await self._extract_pdf(
                path, merchant_hints=merchant_hints, completeness=completeness,
                model=model,
            )
        return ExtractionFailure(
            kind="unsupported_filetype",
            reason=f"File extension {ext!r} is not a supported receipt format.",
            suggested_action="Send the receipt as a JPG, PNG, HEIC, WEBP, or PDF.",
        )

    async def _extract_image(
        self, path: Path, *, merchant_hints: str = "", completeness: bool = False,
        model: str | None = None,
    ) -> dict | ExtractionFailure:
        """Vision LLM call with the multi-country receipt prompt.

        Returns the parsed JSON dict on success, an ``ExtractionFailure``
        on any failure path. When the model honors the prompt's
        structured-refusal envelope (``{"error": "unreadable", ...}``),
        the failure carries the model's own reason/suggested_action
        verbatim — that's the cleanest user-facing message we can produce.

        Big-receipt recovery ladder (2026-08-04): a parse-level failure no
        longer surfaces immediately. In order — (A) ``truncated`` retries once
        at the raised output budget, (B) drift/refusal retries once with the
        strongest installed vision model, (C) a LONG receipt (tall aspect or
        many OCR lines) re-reads band-by-band via
        ``_extract_image_segmented``; extreme geometry goes segmented FIRST.
        Call-level failures keep the pre-ladder semantics (OCR-text fallback
        + upstream work-queue retry).
        """
        from agntspace.llm.base import ImageContent

        try:
            image_bytes = path.read_bytes()
        except OSError:
            log.exception("Failed to read image %s", path)
            return ExtractionFailure(
                kind="file_read_failed",
                reason="Could not read the photo from disk.",
                suggested_action="Re-upload the photo (it may have been corrupted).",
            )
        media_type = self._mime_for_ext(path.suffix.lower())
        # Auto-orientation (2026-06-28): straighten a sideways/rotated receipt
        # before BOTH the OCR grounding and the vision model read it — a receipt
        # photographed on its side makes the model hallucinate items wholesale
        # (the Stora Coop case). EXIF + Tesseract OSD; best-effort, keeps the
        # original bytes on any failure.
        oriented = None
        try:
            ori_enabled, ori_min_gain = self._resolve_orientation()
            if ori_enabled:
                from agntspace.llm.ocr import normalized_image_bytes
                oriented = normalized_image_bytes(path, min_gain=ori_min_gain)
        except Exception:
            log.debug("orientation normalization skipped for %s", path, exc_info=True)
        if oriented is not None:
            image_bytes, media_type = oriented
            log.info(
                "auto-oriented receipt %s before extraction",
                getattr(path, "name", path),
            )
        # Full-resolution (post-orientation, PRE-upscale) copy for the
        # segmented path — bands are cropped from the original pixels and
        # upscaled per band, which restores far more legibility than
        # upscaling the whole tall image ever could.
        banding_bytes, banding_media = image_bytes, media_type
        # Bands may use a DIFFERENT view than the header pass (see the
        # crop-orientation note below); default them to the same bytes.
        band_bytes, band_media = image_bytes, media_type
        # Small-capture upscale for the MODEL'S OWN EYES (2026-07-28,
        # mareco-fix). A vision model tiles the image into fixed-size patches;
        # on a 720x1280 capture the vendor's plain-text legal name in the
        # footer falls below patch resolution, so the model reads the one thing
        # that IS legible — the large stylized logo — and reports it
        # confidently. Fixing only the OCR transcript is not enough: the prompt
        # tells the model to re-read the region character by character, and it
        # cannot re-read what it cannot resolve. Same principle as the OCR
        # upscale, separate knob because this one costs image tokens per call.
        vis_enabled, vis_below, vis_max = self._resolve_vision_upscale()
        if vis_enabled:
            try:
                from agntspace.llm.ocr import upscaled_image_bytes

                bigger = upscaled_image_bytes(
                    image_bytes, below_px=vis_below, max_upscale=vis_max,
                )
                if bigger is not None:
                    image_bytes, media_type = bigger
            except Exception:
                log.debug("vision upscale skipped for %s", path, exc_info=True)

        b64 = base64.b64encode(image_bytes).decode("ascii")
        image = ImageContent(base64_data=b64, media_type=media_type)

        # Deterministic Tesseract OCR pass (optional — "" when unavailable).
        # Grounds the vision prompt as a cross-check AND becomes the text-LLM
        # fallback below if the vision call fails/times out. (2026-06-25). When
        # we auto-oriented, OCR the STRAIGHTENED bytes so the transcript matches
        # what the model sees (else a sideways transcript poisons the prompt).
        ocr_text = (
            self._ocr_transcript_bytes(image_bytes)
            if oriented is not None
            else self._ocr_transcript(path)
        )
        # First-pass exemplar pre-emption (Phase 3): when the merchant isn't
        # known yet (no merchant_hints), match approved buyer-vs-seller lessons
        # against the OCR text so a recurring misread is corrected on the FIRST
        # try. Folded into the merchant_hints envelope. Off by default.
        hints = merchant_hints
        if not hints:
            fp_block = self._resolve_first_pass_exemplar_block(ocr_text)
            if fp_block:
                hints = fp_block
        prompt = self._ground_prompt_with_ocr(
            self._receipt_prompt(
                "receipt-image", merchant_hints=hints,
                completeness=completeness,
            ),
            ocr_text,
        )

        # ── Big-receipt geometry + ladder config (2026-08-04) ──
        base_tokens, retry_tokens = self._resolve_output_budget()
        seg_cfg = self._resolve_segmented()
        # Crop to the document before measuring OR banding. A receipt
        # photographed on a desk is a narrow bright strip in a wider frame:
        # measured on the real 2026-08-04 Stora Coop capture, the IMAGE is
        # 720x1280 (aspect 1.78 — under any sane "long receipt" threshold)
        # while the RECEIPT is 262x1116 (aspect 4.26) and only 32% of the
        # area. Judging length by the frame therefore misses exactly the
        # receipts this path exists for, and banding the frame bands the
        # desk. Declines to crop whenever it isn't confident (Rule 16 —
        # never destroy data on a guess).
        if bool(seg_cfg.get("auto_crop", True)):
            try:
                from agntspace.llm.ocr import cropped_image_bytes, detect_document_region

                # Pass the SAME language spec the grounding transcript uses.
                # The crop is decided by where Tesseract reads words, and it
                # reads a Swedish receipt better with the swe pack loaded —
                # a missed word is a word the crop is free to cut off.
                box = detect_document_region(
                    banding_bytes,
                    text_lang=self._ocr_lang(),
                    text_min_conf=float(seg_cfg["crop_text_min_conf"]),
                    text_min_words=int(seg_cfg["crop_text_min_words"]),
                )
                if box is not None:
                    cropped = cropped_image_bytes(banding_bytes, box)
                    if cropped is not None:
                        banding_bytes, banding_media = cropped
                        band_bytes, band_media = cropped
                        # Re-score orientation on the CROP. The frame-level
                        # pass above scores a photo that is mostly background
                        # at a 1000px probe, so a sideways receipt in a large
                        # bright scene can score ~0 in every rotation and be
                        # left alone — measured on the real 2026-08-05
                        # landscape capture, whose text ran sideways into
                        # every band. The crop is nearly all document, so the
                        # same scorer becomes decisive, and text direction is
                        # what a vision model is most sensitive to.
                        ori_enabled2, ori_gain2 = self._resolve_orientation()
                        if ori_enabled2:
                            from agntspace.llm.ocr import oriented_document_bytes

                            upright = oriented_document_bytes(
                                banding_bytes, min_gain=ori_gain2,
                            )
                            if upright is not None:
                                # BANDS only. Measured A/B on the real
                                # 2026-08-05 landscape capture: rotating
                                # tripled the item read (5 -> 17 rows) but the
                                # header pass got WORSE on the rotated view
                                # (total 1821.48 -> 1827.48, date
                                # 2026-07-11 -> 2026-02-02). The two passes
                                # want different things — bands read many
                                # small rows and need upright text; the header
                                # reads a few large fields and did better on
                                # the view the frame-level orientation chose.
                                band_bytes, band_media = upright
            except Exception:
                log.debug("document crop skipped for %s", path, exc_info=True)

        dims: tuple[int, int] | None = None
        try:
            from agntspace.llm.ocr import image_size

            dims = image_size(banding_bytes)
        except Exception:
            dims = None
        # ELONGATION (long side / short side), not height/width. The
        # auto-orientation step rotates the image before we ever see it — on
        # the real 2026-08-04 Stora Coop capture it chose 90°, turning the
        # receipt into a 1116x262 HORIZONTAL strip. Measuring height/width
        # there reads 0.23 and the receipt looks square-ish, so segmentation
        # never fires on exactly the receipt it exists for. A strip is a strip
        # whichever way it lies.
        aspect = (
            max(dims) / min(dims)
            if dims and min(dims) > 0
            else 0.0
        )
        ocr_lines = sum(1 for ln in (ocr_text or "").splitlines() if ln.strip())
        long_receipt = bool(seg_cfg["enabled"]) and (
            aspect >= float(seg_cfg["min_aspect"])
            or ocr_lines >= int(seg_cfg["min_ocr_lines"])
        )
        proactive = bool(seg_cfg["enabled"]) and (
            aspect >= float(seg_cfg["proactive_min_aspect"])
            or ocr_lines >= int(seg_cfg["proactive_min_ocr_lines"])
        )

        # Proactive segmented read for EXTREME geometry — a single shot on a
        # very long receipt burns a full vision call (up to 300s local) to
        # fail; band it first. Falls through to the single shot when banding
        # isn't possible or the segmented read fails.
        seg_declined = False
        if proactive:
            seg = await self._extract_image_segmented(
                image_bytes=banding_bytes, media_type=banding_media,
                band_bytes=band_bytes, band_media=band_media,
                merchant_hints=hints, ocr_text=ocr_text, model=model,
                seg_cfg=seg_cfg, base_tokens=base_tokens, path=path,
            )
            if isinstance(seg, dict):
                return seg
            # None = the segmented read declined (not readable, or it read so
            # little of the receipt that shipping it would be a lie). The
            # single-shot read below is the fallback, and re-banding the SAME
            # bytes with the SAME model afterwards would only reach the same
            # verdict — at the cost of another header pass plus one call per
            # band. Remember it and skip the rescue.
            seg_declined = seg is None

        result = await self._vision_call_once(
            image=image, prompt=prompt, model=model,
            max_tokens=base_tokens, path=path,
        )
        if isinstance(result, dict):
            # A LONG receipt that parsed but returned almost no rows is the
            # OTHER way this fails, and it is the dangerous one: it produces a
            # confident draft rather than an error. Measured 2026-08-04 on the
            # real 48-article Stora Coop receipt — the single shot returned
            # ONE line item, and every downstream check treated that as a
            # successful read. Segmentation is exactly the fix, so try it and
            # adopt only a strictly better read (never a regression).
            if long_receipt and not seg_declined:
                raw = result.get("line_items") or result.get("items") or []
                count = len(raw) if isinstance(raw, list) else 0
                if count < int(seg_cfg["min_items_for_long"]):
                    log.info(
                        "receipt %s looks long but read only %d item(s) — "
                        "trying a segmented read",
                        getattr(path, "name", path), count,
                    )
                    seg = await self._extract_image_segmented(
                        image_bytes=banding_bytes, media_type=banding_media,
                band_bytes=band_bytes, band_media=band_media,
                        merchant_hints=hints, ocr_text=ocr_text, model=model,
                        seg_cfg=seg_cfg, base_tokens=base_tokens, path=path,
                    )
                    if isinstance(seg, dict):
                        seg_raw = seg.get("line_items") or []
                        seg_count = len(seg_raw) if isinstance(seg_raw, list) else 0
                        if seg_count > count:
                            return seg
                        log.info(
                            "segmented read of %s did not read more items "
                            "(%d vs %d) — keeping the single-shot result",
                            getattr(path, "name", path), seg_count, count,
                        )
            return result
        failure = result

        # ── Recovery ladder for parse-level failures (2026-08-04) ──
        # A) `truncated` or `empty_response` → ONE same-model retry at the
        #    raised output budget.
        #      * truncated: the model read the receipt, the JSON didn't fit.
        #      * empty_response: on a REASONING model (this vault runs
        #        openai/gpt-5.6-terra, the top tier) an empty completion is the
        #        signature of the budget being consumed by internal reasoning
        #        with nothing left for content — not of a model with nothing to
        #        say. Measured 2026-08-05: the same receipt that read perfectly
        #        at the base budget returned `empty_response` on the
        #        completeness pass, whose directive makes the prompt longer.
        if failure.kind in ("truncated", "empty_response") and retry_tokens > base_tokens:
            log.info(
                "receipt %s truncated at %d output tokens — retrying at %d",
                getattr(path, "name", path), base_tokens, retry_tokens,
            )
            r2 = await self._vision_call_once(
                image=image, prompt=prompt, model=model,
                max_tokens=retry_tokens, path=path,
            )
            if isinstance(r2, dict):
                return r2
            if r2.kind in _PARSE_FAILURE_KINDS:
                failure = r2

        # B) drift/refusal → ONE retry with the strongest installed vision
        #    model, skipped when that's the model that just failed.
        # ``escalated_model`` carries forward to rung C: once the strong model
        # has also failed on the whole image, re-reading the BANDS with the
        # weak one would be reaching for the worse tool on the harder receipt.
        escalated_model: str | None = None
        if failure.kind in _PARSE_FAILURE_KINDS and self._resolve_escalation_enabled():
            strongest = self._normalize_vision_model(
                self._resolve_escalation_model(),
            )
            if strongest and strongest != (model or ""):
                escalated_model = strongest
                log.info(
                    "receipt %s failed (%s) — escalating to %s",
                    getattr(path, "name", path), failure.kind, strongest,
                )
                esc_tokens = (
                    retry_tokens
                    if failure.kind in ("truncated", "empty_response")
                    and retry_tokens > base_tokens
                    else base_tokens
                )
                r3 = await self._vision_call_once(
                    image=image, prompt=prompt, model=strongest,
                    max_tokens=esc_tokens, path=path,
                )
                if isinstance(r3, dict):
                    return r3
                if r3.kind in _PARSE_FAILURE_KINDS:
                    failure = r3

        # C) long receipt still failing → segmented band-by-band read (the
        #    mechanism fix: cropping restores per-line resolution AND splits
        #    the output across calls). Skipped when the proactive pass above
        #    already tried it.
        if (
            failure.kind in _PARSE_FAILURE_KINDS
            and long_receipt
            and not proactive
        ):
            seg = await self._extract_image_segmented(
                image_bytes=banding_bytes, media_type=banding_media,
                band_bytes=band_bytes, band_media=band_media,
                merchant_hints=hints, ocr_text=ocr_text,
                model=(escalated_model or model),
                seg_cfg=seg_cfg, base_tokens=base_tokens, path=path,
            )
            if isinstance(seg, dict):
                return seg

        # Call-level failure → OCR-text fallback (same semantics as before
        # the ladder existed: parse-level failures return directly; only a
        # failed/blind/slow vision CALL degrades to "read the OCR text").
        # On success the draft is stamped ``extracted_from_ocr_fallback`` so
        # the user knows it wasn't read from the image directly.
        if (
            failure.kind in ("no_vision_model", "vision_call_failed")
            and ocr_text
            and getattr(failure, "retryable", True)
        ):
            log.info(
                "Vision failed for %s (%s) — falling back to OCR-text extraction",
                path, failure.kind,
            )
            fallback = await self._extract_from_text(
                ocr_text,
                merchant_hints=merchant_hints,
                completeness=completeness,
                model=None,
                file_type_skill="receipt-image",
                fail_kind="ocr_text_call_failed",
            )
            if isinstance(fallback, dict):
                fallback["_extracted_from_ocr_fallback"] = True
                return fallback
            # OCR fallback ALSO failed — surface the ORIGINAL vision failure
            # (more actionable, and timeout-tagged so the caller can enqueue a
            # retry) rather than the secondary text-call failure.

        return failure

    async def _vision_call_once(
        self, *, image: object, prompt: str, model: str | None,
        max_tokens: int, path: Path, allow_paid_fallback: bool = True,
    ) -> dict | ExtractionFailure:
        """ONE bounded vision call + structured parse.

        Returns the parsed dict, or an ``ExtractionFailure`` whose kind is
        either call-level (``no_vision_model`` / ``vision_call_failed`` — the
        call itself failed; the OCR-text fallback + work-queue retry apply)
        or parse-level (``_PARSE_FAILURE_KINDS`` — the model answered but the
        answer was unusable; the recovery ladder applies). The reason/action
        texts are unchanged from the pre-ladder single-call implementation.

        A local model that cannot run is retried on the free pin when that
        is a different installed tag, then on the paid reader in cloud mode.
        The failed attempt does not emit the user-facing LLM-error event
        when another reader will try; that toast is for a read that did
        not recover.
        """
        from agntspace.llm.base import VisionUnavailableError
        from agntspace.llm.provider import suppress_llm_failure_event

        if allow_paid_fallback and self._model_unusable(model):
            nxt = self._alternate_receipt_model(model)
            if nxt is not None:
                return await self._vision_call_once(
                    image=image, prompt=prompt, model=nxt or None,
                    max_tokens=max_tokens, path=path, allow_paid_fallback=nxt != "",
                )
        will_retry = (
            allow_paid_fallback and self._alternate_receipt_model(model) is not None
        )

        timeout_s = self._llm_timeout("receipt_vision", model=model)
        failure: ExtractionFailure | None = None
        try:
            with suppress_llm_failure_event() if will_retry else nullcontext():
                resp = await asyncio.wait_for(
                    self._llm.complete_vision(
                        prompt=prompt,
                        images=[image],
                        max_tokens=max_tokens,
                        temperature=0.1,
                        model=model,
                    ),
                    # Generous on a local model (gemma3:27b can spill to CPU on a
                    # 16GB GPU), including when cloud mode chose that free model.
                    # Tight on a paid cloud call. A timeout no longer freezes a
                    # draft — it falls back to OCR text and/or enqueues a retry.
                    timeout=timeout_s,
                )
            parsed = self._handle_extracted_response(resp.content)
            if isinstance(parsed, dict):
                stamp_answered_model(parsed, getattr(resp, "model", ""), model)
            return parsed
        except VisionUnavailableError as exc:
            # No vision-capable model available — the provider declined to
            # send the image to a blind model. Surface a SPECIFIC, correct
            # next-step instead of the blind model's fabricated "retake photo".
            log.info("No vision model available for %s: %s", path, exc.reason)
            failure = ExtractionFailure(
                kind="no_vision_model",
                reason=exc.reason,
                suggested_action=(
                    f"Install the free local vision model (`{self._free_receipt_install_hint()}`), "
                    "make sure Ollama is running, then re-send the receipt — "
                    "or add it manually via /finance."
                ),
            )
        except TimeoutError:
            log.warning(
                "Vision LLM call timed out (%ss) for %s",
                timeout_s, path,
            )
            failure = ExtractionFailure(
                kind="vision_call_failed",
                reason=(
                    "Vision model call timed out — the model may be slow or "
                    "spilling to CPU."
                ),
                suggested_action=(
                    "This retries automatically when the model is responsive; "
                    "or add this receipt manually via /finance."
                ),
                raw_excerpt="timeout:TimeoutError",
            )
        except Exception as exc:
            rejected = _provider_rejection(exc, fail_kind="vision_call_failed")
            if rejected is not None:
                log.warning(
                    "Vision LLM call rejected for %s: %s", path, rejected.reason,
                )
                return rejected
            log.exception("Vision LLM call failed for %s", path)
            failure = ExtractionFailure(
                kind="vision_call_failed",
                reason=_call_failure_reason(
                    exc, model=model, what="Vision model call failed",
                ),
                suggested_action=(
                    "Check /llm status for that model. Re-send the receipt once "
                    "it can run, or add it manually via /finance."
                ),
                raw_excerpt=str(exc)[:400],
            )
        if failure is not None:
            nxt = self._alternate_receipt_model(model) if allow_paid_fallback else None
            if nxt is not None:
                self._note_receipt_reader_switch(
                    model, nxt, kind=failure.kind, reason=failure.reason,
                )
                return await self._vision_call_once(
                    image=image, prompt=prompt, model=nxt or None,
                    max_tokens=max_tokens, path=path,
                    allow_paid_fallback=nxt != "",
                )
        assert failure is not None
        return failure

    async def _extract_image_segmented(
        self, *, image_bytes: bytes, media_type: str, merchant_hints: str,
        ocr_text: str, model: str | None, seg_cfg: dict, base_tokens: int,
        path: Path, band_bytes: bytes | None = None,
        band_media: str | None = None,
    ) -> dict | ExtractionFailure | None:
        """Band-by-band read of a LONG receipt.

        Returns the merged parsed dict on success, an ``ExtractionFailure``
        when the read genuinely failed (header unreadable, or every band
        failed), or ``None`` when banding isn't possible (no Pillow, or the
        image doesn't actually need bands) — the caller falls back to the
        single-shot path, so this is never worse than the status quo.

        Two-pass strategy: a HEADER pass over the full image reads the
        summary fields (merchant identity and the totals/VAT/payment block —
        printed large at the top and bottom, legible even when the item rows
        are not), then one ITEM pass per band transcribes only the rows fully
        visible in that band. Bands overlap, so a row cut at one band's edge
        is whole in the next; the deterministic seam merge
        (``_merge_band_items``) drops the double-reads. The existing totals
        reconciliation then audits the merged result — sum(items) vs the
        printed total is exactly the check that catches a bad merge, so a
        wrong merge surfaces as ``totals_mismatch``, never silently.
        """
        from agntspace.llm.base import ImageContent

        try:
            from agntspace.llm.ocr import band_image_bytes, upscaled_image_bytes
        except Exception:
            return None
        bands = band_image_bytes(
            band_bytes if band_bytes is not None else image_bytes,
            band_aspect=float(seg_cfg["band_aspect"]),
            overlap_ratio=float(seg_cfg["overlap_ratio"]),
            max_bands=int(seg_cfg["max_bands"]),
        )
        if not bands or len(bands) < 2:
            return None
        name = getattr(path, "name", str(path))
        log.info(
            "segmented read of %s: %d bands (model=%s)",
            name, len(bands), model or "(provider default)",
        )

        # Header pass — full image, summary fields only. Grounded with the
        # full OCR transcript (the totals live there too); completeness is
        # deliberately NOT passed (the header pass must not transcribe rows).
        header_directive = (
            str(seg_cfg.get("header_directive") or "").strip()
            or _SEGMENT_HEADER_DIRECTIVE_FALLBACK.strip()
        )
        header_prompt = self._ground_prompt_with_ocr(
            header_directive + "\n\n" + self._receipt_prompt(
                "receipt-image", merchant_hints=merchant_hints,
            ),
            ocr_text,
        )
        header_b64 = base64.b64encode(image_bytes).decode("ascii")
        header_result = await self._vision_call_once(
            image=ImageContent(base64_data=header_b64, media_type=media_type),
            prompt=header_prompt, model=model, max_tokens=base_tokens,
            path=path,
        )
        if isinstance(header_result, ExtractionFailure):
            log.info(
                "segmented header pass failed for %s (%s)",
                name, header_result.kind,
            )
            return header_result

        # Item passes — one per band, items-only schema, small output budget.
        #
        # Each band IS OCR-grounded, with a transcript read from that band's
        # OWN pixels (2026-08-05). The earlier code deliberately sent no
        # transcript, reasoning that the full-image transcript "cannot be
        # sliced reliably per band" — true, and beside the point: nothing has
        # to be sliced, because the band's bytes can simply be OCR'd. That
        # left the item rows — the part of a receipt that most needs textual
        # precision — as the ONLY pass in the whole pipeline reading blind,
        # while the header pass beside it was grounded. Measured on the real
        # 2026-08-05 Erlandsons Brygga capture, the asymmetry is stark: every
        # grounded header field (merchant, org-nr, receipt no, subtotal, VAT,
        # total) came back correct and every ungrounded item row came back
        # useless. Tesseract is local and deterministic, so this costs no
        # tokens and no model latency — only a few hundred ms per band.
        band_template = (
            str(seg_cfg.get("band_prompt") or "").strip()
            or _SEGMENT_BAND_PROMPT_FALLBACK.strip()
        )
        vis_enabled, vis_below, vis_max = self._resolve_vision_upscale()
        per_band_tokens = int(seg_cfg["per_band_max_tokens"])
        band_lists: list[list[dict]] = []
        band_models: list[str] = []
        failed_bands: list[int] = []
        first_band_failure: ExtractionFailure | None = None
        # NB: distinct names from the ``band_bytes`` PARAMETER above — that one
        # is the whole strip to be cut, these are the individual slices.
        for i, (slice_bytes, slice_media) in enumerate(bands):
            if vis_enabled:
                try:
                    bigger = upscaled_image_bytes(
                        slice_bytes, below_px=vis_below, max_upscale=vis_max,
                    )
                    if bigger is not None:
                        slice_bytes, slice_media = bigger
                except Exception:
                    log.debug("band %d upscale skipped", i + 1, exc_info=True)
            # str.replace, not str.format — JSON braces in the template (and
            # in user-supplied YAML templates) must never need escaping.
            band_prompt = (
                band_template
                .replace("{index}", str(i + 1))
                .replace("{count}", str(len(bands)))
            )
            if merchant_hints:
                band_prompt = (
                    "MERCHANT-SPECIFIC EXTRACTION HINTS (user-authored — trust "
                    "these for THIS merchant's receipt layout):\n"
                    f"{merchant_hints}\n\n{band_prompt}"
                )
            # Ground on THIS band's own pixels — by construction the transcript
            # covers exactly the rows the model is being asked to read, so the
            # "mismatched transcript" risk that kept bands blind cannot arise.
            band_prompt = self._ground_prompt_with_ocr(
                band_prompt, self._ocr_transcript_bytes(slice_bytes),
            )
            band_b64 = base64.b64encode(slice_bytes).decode("ascii")
            band_result = await self._vision_call_once(
                image=ImageContent(base64_data=band_b64, media_type=slice_media),
                prompt=band_prompt, model=model, max_tokens=per_band_tokens,
                path=path,
            )
            if isinstance(band_result, ExtractionFailure):
                # An "unreadable" refusal on a single band is normal at the
                # receipt's edges (logo header, barcode footer) — treat it as
                # an empty band. Real failures are recorded and the merge
                # continues; the totals audit flags any resulting gap.
                if band_result.kind == "model_refused_unreadable":
                    band_lists.append([])
                    continue
                # Log the KIND. Until 2026-08-06 a failed band was recorded as
                # a bare index and nothing else, so "why did band 2 fail?" was
                # unanswerable after the fact — the 2026-08-06 root cause (an
                # empty completion from a too-small reasoning budget) was only
                # findable by re-running the band calls by hand.
                log.info(
                    "segmented band %d/%d of %s failed (%s): %s",
                    i + 1, len(bands), name, band_result.kind,
                    (band_result.reason or "")[:160],
                )
                failed_bands.append(i + 1)
                if first_band_failure is None:
                    first_band_failure = band_result
                band_lists.append([])
                continue
            answered = stated_model(band_result.get("_extraction_model"))
            if answered:
                band_models.append(answered)
            raw = band_result.get("line_items") or band_result.get("items") or []
            band_lists.append(
                [e for e in raw if isinstance(e, dict)]
                if isinstance(raw, list) else [],
            )
        if first_band_failure is not None and len(failed_bands) == len(bands):
            return first_band_failure  # nothing readable at all — be honest

        merged_items = _merge_band_items(
            band_lists,
            seam_window=int(seg_cfg["seam_window"]),
            min_desc_similarity=float(seg_cfg["min_desc_similarity"]),
        )
        # A read that produced rows but NO money is not a read (2026-08-05).
        # When the printed total is non-zero and not one merged row carries an
        # amount, the bands saw descriptions and no money column — the
        # signature of a crop that sliced the amounts off, or of a model
        # echoing the schema example back. Declining returns None, and the
        # caller falls back to the single-shot path, which is OCR-grounded
        # against the WHOLE receipt. Shipping these rows instead is the worse
        # outcome by far: the user gets a confident-looking draft in which
        # every line reads "0.00" — a fabricated number (Rule 16), and one
        # that also blinds the seam merge, whose amount check is its only
        # exact signal for telling two rows apart.
        if merged_items:
            header_total = _normalize_amount(header_result.get("total") or "0")
            if header_total not in ("", "0.00") and all(
                _normalize_amount(e.get("amount") or "0") == "0.00"
                for e in merged_items
            ):
                log.info(
                    "segmented read of %s produced %d rows but no amounts "
                    "(printed total %s) — declining, falling back to the "
                    "single-shot read",
                    name, len(merged_items), header_total,
                )
                return None
        # A PARTIAL band failure is not a partial success (2026-08-06).
        #
        # Until now the only honesty gate here was "did EVERY band fail?", so
        # 2-of-4 failing shipped whatever the survivors happened to hold as an
        # ordinary draft. Measured on the real Stora Coop capture: bands 1 and
        # 2 carried all ~35 item rows and both failed; band 3's overlap caught
        # the 5 discount lines printed just above the totals, and those 5 rows
        # became "the receipt" — summing to -104.20 against a printed 1821.48.
        # Every row was real and faithfully transcribed, which is precisely why
        # it survived every downstream check and read to the owner as invented
        # data. `totals_mismatch` fired, but that flag says "check the maths",
        # not "35 rows are missing".
        #
        # So when a band failed AND the survivors cannot plausibly account for
        # the printed total, decline exactly as the amountless guard above
        # does: return None and let the caller fall back to the single-shot
        # read of the WHOLE image — the path that read this very receipt
        # correctly the day before, all 35 rows, summing to the total exactly.
        if failed_bands:
            header_total = _normalize_amount(header_result.get("total") or "0")
            min_cov = float(seg_cfg["min_band_coverage"])
            if header_total not in ("", "0.00"):
                total_val = abs(float(header_total))
                covered = sum(
                    float(_normalize_amount(e.get("amount") or "0") or 0)
                    for e in merged_items
                )
                if total_val > 0 and (covered / total_val) < min_cov:
                    log.info(
                        "segmented read of %s: %d of %d bands failed and the "
                        "surviving %d row(s) cover %.1f%% of the printed total "
                        "%s (need %.0f%%) — declining, falling back to the "
                        "single-shot read",
                        name, len(failed_bands), len(bands), len(merged_items),
                        100.0 * covered / total_val, header_total,
                        100.0 * min_cov,
                    )
                    self._emit_activity(
                        action="receipt_segmented_partial_declined",
                        summary=(
                            f"Declined a partial segmented read of {name}: "
                            f"{len(failed_bands)}/{len(bands)} bands failed, "
                            f"survivors covered "
                            f"{100.0 * covered / total_val:.0f}% of the total"
                        ),
                        details={
                            "filename": name,
                            "bands": len(bands),
                            "failed_bands": failed_bands,
                            "line_items": len(merged_items),
                            "printed_total": header_total,
                            "covered": round(covered, 2),
                        },
                        importance="medium",
                    )
                    return None
        merged = dict(header_result)
        merged["line_items"] = merged_items
        merged.pop("items", None)
        merged["_segmented_bands"] = len(bands)
        merged["_extraction_model"] = consensus_model(
            header_result, *band_models, fallback=model,
        )
        if failed_bands:
            merged["_segment_bands_failed"] = failed_bands
        self._emit_activity(
            action="receipt_segmented_read",
            summary=(
                f"Segmented read of {name}: {len(bands)} bands → "
                f"{len(merged_items)} line items"
            ),
            details={
                "filename": name,
                "bands": len(bands),
                "failed_bands": failed_bands,
                "line_items": len(merged_items),
                "model": merged.get("_extraction_model") or "(provider default)",
            },
            importance="low",
        )
        return merged

    # Scanned-PDF OCR ladder bounds. A receipt or invoice is 1–2 pages; a
    # 60-page scanned contract dropped in the finance inbox must not become
    # 60 vision calls. Rendering DPI is the quality/size trade-off — 200 is
    # enough for printed receipt type without producing images that blow the
    # vision model's input budget.
    _PDF_RENDER_MAX_PAGES = 3  # arch:deterministic — receipts are short; a bound, not a policy
    _PDF_RENDER_DPI = 200  # arch:deterministic — legible printed type at a sane byte size

    @classmethod
    def _render_pdf_pages(cls, path: Path) -> list[bytes]:
        """First pages of ``path`` as PNG bytes, or ``[]`` when unavailable.

        Uses pypdfium2 (BSD-3-Clause / Apache-2.0 — Tier 2 per Rule 6; PyMuPDF
        was NOT used because it is AGPL and would force re-licensing the
        wheel). Already present as a pdfplumber dependency.

        Never raises: a damaged PDF, a missing renderer or an unreadable page
        returns ``[]`` and the caller degrades to the honest failure.
        """
        try:
            import pypdfium2 as pdfium
        except Exception:
            log.info("pypdfium2 unavailable — scanned-PDF OCR ladder disabled")
            return []
        out: list[bytes] = []
        try:
            import io

            doc = pdfium.PdfDocument(str(path))
            try:
                # 72 dpi is pdfium's unit scale.
                scale = cls._PDF_RENDER_DPI / 72.0
                for i in range(min(len(doc), cls._PDF_RENDER_MAX_PAGES)):
                    try:
                        bitmap = doc[i].render(scale=scale)
                        buf = io.BytesIO()
                        bitmap.to_pil().save(buf, format="PNG")
                        out.append(buf.getvalue())
                    except Exception:
                        log.debug("PDF page %d render failed for %s", i, path, exc_info=True)
            finally:
                doc.close()
        except Exception:
            log.warning("PDF render failed for %s", path, exc_info=True)
            return []
        return out

    async def _extract_rendered_pdf(
        self, pages: list[bytes], *, source: Path, merchant_hints: str,
        completeness: bool, model: str | None,
    ) -> dict | ExtractionFailure:
        """Run the EXISTING image path over rendered PDF pages.

        Deliberately reuses ``_extract_image`` rather than adding a parallel
        vision path: the whole big-receipt recovery ladder (budget raise →
        strongest model → band-by-band segmented read) lives inside it, and a
        second entry point would silently lack all of it.

        Only the FIRST page is extracted today. A receipt's merchant, total
        and date are on page 1; merging line items across pages needs the
        same reconciliation the segmented reader does and is not something to
        improvise here. Extra pages are rendered and counted so the log says
        what was skipped rather than implying page 1 was the whole document.
        """
        import tempfile

        if len(pages) > 1:
            log.info(
                "PDF %s: %d pages rendered, reading page 1 only "
                "(multi-page merge not implemented)",
                source.name, len(pages),
            )
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix=".png", delete=False,
            ) as fh:
                fh.write(pages[0])
                tmp_path = Path(fh.name)
            result = await self._extract_image(
                tmp_path, merchant_hints=merchant_hints,
                completeness=completeness, model=model,
            )
        finally:
            if tmp_path is not None:
                try:
                    tmp_path.unlink()
                except OSError:
                    log.debug("could not remove rendered page %s", tmp_path, exc_info=True)
        return result

    async def _extract_pdf(
        self, path: Path, *, merchant_hints: str = "", completeness: bool = False,
        model: str | None = None,
    ) -> dict | ExtractionFailure:
        """Digital PDF → text → text LLM with the same multi-country prompt.

        Scanned PDFs (no text layer) currently surface a Phase-1 limitation
        with an actionable suggested action — the user re-shoots as a photo.
        """
        text = self._pdfplumber_text(path)
        if not text or len(text.strip()) < 30:
            # No text layer → RENDER the page and re-route through vision.
            # This is the ladder the old comment here described as "Phase 4"
            # and the remediation catalog already offered as its `code`
            # remedy ("the pages could be rendered to images and read the
            # same way a photo is, removing this whole class").
            #
            # Live motivation (2026-08-10): the owner dropped
            # `Kundfaktura_2035.pdf` — a scanned invoice — and asked why it
            # never reached the ledger. It had been retried 5× and
            # quarantined, with an honest message telling them to re-shoot a
            # PDF they already had as a file. Telling someone to redo work
            # the system could do is not a fix.
            log.info("PDF %s has no text layer — rendering pages for vision OCR", path)
            rendered = await asyncio.to_thread(self._render_pdf_pages, path)
            if rendered:
                return await self._extract_rendered_pdf(
                    rendered, source=path, merchant_hints=merchant_hints,
                    completeness=completeness, model=model,
                )
            # Rendering unavailable or failed — the honest dead end, now
            # naming the REAL blocker rather than a capability we have.
            return ExtractionFailure(
                # A DISTINCT kind, not a reworded `pdf_no_text_layer`.
                # Reusing that code would make one reason mean two different
                # situations, and every receipt quarantined BEFORE the OCR
                # ladder shipped carries it — those sidecars would then
                # render "the pages could not be rendered" about a render
                # that now works fine. A stored reason must keep meaning what
                # it meant when it was written.
                kind="pdf_render_failed",
                reason=(
                    "This PDF has no readable text layer and its pages could not be "
                    "rendered to images for OCR (the PDF renderer is unavailable or "
                    "the file is damaged or password-protected)."
                ),
                suggested_action=(
                    "Re-send the same receipt as a photo (JPG/PNG/HEIC) — "
                    "the image path runs vision OCR end-to-end."
                ),
            )

        # Shared text-LLM extraction (also used by the image OCR-text fallback).
        # Bounded by _llm_timeout("receipt_text"); failures return a tagged
        # ExtractionFailure the caller can retry/enqueue.
        return await self._extract_from_text(
            text,
            merchant_hints=merchant_hints,
            completeness=completeness,
            model=model,
            file_type_skill="receipt-pdf",
            fail_kind="pdf_text_call_failed",
        )

    @staticmethod
    def _handle_extracted_response(content: str) -> dict | ExtractionFailure:
        """Run the LLM response through structured parsing AND honor the
        prompt's structured-refusal envelope.

        When the model returned ``{"error": "unreadable", "reason": "...",
        "suggested_action": "..."}`` it's surfacing an honest limitation —
        we promote its reason/suggested_action verbatim to the
        ``ExtractionFailure`` so the user sees exactly what the model saw.
        """
        parsed_or_failure = ReceiptIngest._parse_json_response(content)
        if isinstance(parsed_or_failure, ExtractionFailure):
            return parsed_or_failure
        parsed = parsed_or_failure
        # Structured-refusal envelope: the prompt instructs the model to
        # return ``{"error": "unreadable", "reason": ..., "suggested_action": ...}``
        # rather than refuse in prose. Honor that contract — it's the
        # cleanest user-facing message we can produce.
        # ``not_a_receipt`` is a SEPARATE kind, not a flavour of unreadable:
        # "the image is fine, it just isn't a receipt" and "this receipt is
        # too blurry" need opposite answers, and only one of them is worth
        # re-reading at a higher budget.
        raw_error = parsed.get("error")
        error = raw_error.strip().lower() if isinstance(raw_error, str) else ""
        if error in ("unreadable", "not_a_receipt"):
            not_a_receipt = error == "not_a_receipt"
            reason = str(parsed.get("reason") or "").strip()
            action = str(parsed.get("suggested_action") or "").strip()
            if not reason:
                reason = (
                    "This image does not appear to be a receipt."
                    if not_a_receipt
                    else "The model could not read this receipt clearly."
                )
            if not action:
                action = (
                    "Tell me which project or knowledge base it belongs to and "
                    "I'll file it there instead."
                    if not_a_receipt
                    else "Retake the photo with better light or add the receipt manually via /finance."
                )
            return ExtractionFailure(
                kind="not_a_receipt" if not_a_receipt else "model_refused_unreadable",
                reason=reason,
                suggested_action=action,
                raw_excerpt=str(content)[:400],
            )
        return parsed

    # ────────────────────────────────────────────────────────────────────
    # Helpers
    # ────────────────────────────────────────────────────────────────────
    def _receipt_prompt(
        self, file_type_skill: str, *, merchant_hints: str = "",
        completeness: bool = False,
    ) -> str:
        """Read prompt_focus from the file-type skill, fall back to default.

        ``merchant_hints`` (F2) — when non-empty, a user-authored block of
        per-merchant guidance is PREPENDED so the model reads it before the
        generic instructions. Used only by the conditional re-extraction
        pass (first pass passes empty hints).

        ``completeness`` — when True, the ``_COMPLETENESS_DIRECTIVE`` is
        prepended (before any merchant hints) to demand every itemised row.
        Used only by the completeness re-extraction pass.
        """
        base: str
        if self._skill_loader is None:
            base = _FALLBACK_PROMPT
        else:
            try:
                cfg = self._skill_loader.get_skill_config(file_type_skill, "file-type")
            except Exception:
                cfg = None
            focus = cfg.get("prompt_focus") if isinstance(cfg, dict) else None
            # Always append the strict JSON schema reminder — skill YAML may
            # describe goals in prose, but we need parseable output.
            base = f"{focus}\n\n{_FALLBACK_PROMPT}" if focus else _FALLBACK_PROMPT
        hints = (merchant_hints or "").strip()
        if hints:
            base = (
                "MERCHANT-SPECIFIC EXTRACTION HINTS (user-authored — trust these "
                "for THIS merchant's receipt layout, they override generic "
                "assumptions):\n"
                f"{hints}\n\n"
            ) + base
        # The completeness directive goes FIRST (most prominent) so the model
        # reads it before everything else on the re-extraction pass.
        if completeness:
            base = _COMPLETENESS_DIRECTIVE + base
        return base

    @staticmethod
    def _mime_for_ext(ext: str) -> str:
        return {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".heic": "image/heic",
            ".webp": "image/webp",
        }.get(ext, "image/jpeg")

    @staticmethod
    def _hash_file(path: Path) -> str:
        """SHA-256 of file bytes — same family as KB ingest content_hash."""
        try:
            return hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            return ""

    def _register_merchant_entity(
        self,
        merchant_slug: str,
        canonical_name: str,
        aliases: list[str] | None = None,
    ) -> None:
        """Phase 4 second-brain — register a finance merchant as an
        ``organization`` entity in the knowledge graph's EntityRegistry.

        Lets the user navigate from a finance merchant page to the wiki
        entity page (and vice versa) — they share the same graph node
        when the registry's fuzzy matcher considers the names equivalent.

        No-op when the graph isn't wired (legacy boot paths, tests).
        Never raises — the merchant write to the ledger has already
        succeeded by the time we get here, so a graph hiccup MUST NOT
        block the receipt ingest.
        """
        graph = self._graph
        if graph is None or not canonical_name:
            return
        try:
            registry = getattr(graph, "registry", None) or getattr(graph, "_registry", None)
            if registry is None:
                return
            registry.add(
                canonical_name,
                entity_type="organization",
                aliases=list(aliases or []),
                authority="system",
            )
        except Exception:
            log.debug("merchant entity registration failed for %s", merchant_slug, exc_info=True)

    @staticmethod
    def _pdfplumber_text(path: Path) -> str:
        """Extract digital text from a PDF. Empty string on no text layer."""
        try:
            import pdfplumber  # type: ignore[import-untyped]
        except ImportError:
            log.warning("pdfplumber not installed — cannot extract PDF text")
            return ""
        try:
            with pdfplumber.open(path) as pdf:
                pages = [(page.extract_text() or "") for page in pdf.pages]
            return "\n\n".join(pages).strip()
        except Exception:
            log.exception("pdfplumber failed on %s", path)
            return ""

    @staticmethod
    def _parse_json_response(text: str) -> dict | ExtractionFailure:
        """Parse the LLM's structured response.

        Robust to common LLM artifacts:
        - leading/trailing prose
        - markdown code fences (``` or ```json)
        - embedded explanations after the JSON

        Returns a parsed ``dict`` on success or an ``ExtractionFailure``
        with a closed-enum ``kind`` on every failure path. The failure
        carries the first 400 chars of the original response so the
        Telegram intercept, watcher, and activity event can surface the
        actual model output (refusal, prose, malformed JSON) to the user
        — never a generic "extraction_failed".
        """
        if not text or not text.strip():
            return ExtractionFailure(
                kind="empty_response",
                reason="The model returned an empty response.",
                suggested_action=(
                    "Re-send the photo — this often means a transient model timeout. "
                    "If it keeps happening, add the receipt manually via /finance."
                ),
                raw_excerpt="",
            )
        excerpt = text.strip()[:400]
        cleaned = _clean_json_fences(_strip_think_blocks(text))
        start = cleaned.find("{")
        # Genuine prose / refusal: no opening brace anywhere. THIS is the only
        # "returned prose" case — a model that opened a JSON object but didn't
        # finish it was NOT writing prose, it ran out of tokens (handled below).
        if start == -1:
            return ExtractionFailure(
                kind="no_json_found",
                reason=(
                    "The model returned prose instead of the JSON receipt schema "
                    "(likely an explanation, refusal, or transcription in the receipt's language)."
                ),
                suggested_action=(
                    "Check /llm settings — small local models sometimes can't follow strict JSON instructions. "
                    "Try a higher tier, or add the receipt manually via /finance."
                ),
                raw_excerpt=excerpt,
            )
        # An object opened. Try the balanced span ending at the last '}'.
        end = cleaned.rfind("}")
        if end != -1 and end > start:
            candidate = cleaned[start : end + 1]
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass  # fall through to salvage — the span may be truncated
        # Either no closing brace at all, or the balanced-looking span failed to
        # parse. Salvage every COMPLETE top-level field before giving up.
        salvaged = _repair_truncated_receipt_json(text)
        if salvaged:
            return salvaged
        # Could not salvage. Distinguish truncation (NOT transient — raise the
        # output cap) from genuine malformed JSON (often clears on retry) so the
        # user gets an honest, actionable message instead of "returned prose".
        if _classify_receipt_parse_failure(text) == "truncated":
            return ExtractionFailure(
                kind="truncated",
                reason=(
                    "The model read the receipt and started the JSON, but ran out of output "
                    "space before finishing it (the receipt was unusually long). No complete "
                    "fields could be salvaged."
                ),
                suggested_action=(
                    "Re-send the photo — the output cap was raised, so most receipts now fit. "
                    "If it keeps happening on this receipt, add it manually via /finance."
                ),
                raw_excerpt=excerpt,
            )
        return ExtractionFailure(
            kind="json_decode_failed",
            reason=(
                "The model produced text that looked like JSON but couldn't be parsed "
                "(likely an unescaped character or trailing comma)."
            ),
            suggested_action=(
                "Re-send the photo — if it keeps happening, the receipt may have a "
                "character the model can't escape (try a sharper photo) or add via /finance."
            ),
            raw_excerpt=excerpt,
        )

    def _build_draft(
        self,
        *,
        draft_id: str,
        extracted: dict,
        source_file: str,
        content_hash: str,
    ) -> TransactionDraft:
        """Map LLM JSON to TransactionDraft. Conservative on every field."""
        from agntspace.activity.decisions import current_correlation_id

        items_raw = extracted.get("line_items") or extracted.get("items") or []
        items: list[LineItem] = []
        # Rows whose amount the model never read. ``_normalize_amount`` maps a
        # blank to "0.00" by design (the auditor reconciles), but that makes an
        # UNREAD amount indistinguishable from a genuine zero once it reaches
        # the UI — the user sees a confident "0.00" next to a real product and
        # has no way to tell it is a placeholder (Rule 16). Counted here, where
        # the raw value is still visible, and surfaced as its own audit flag.
        unread_amounts = 0
        if isinstance(items_raw, list):
            for entry in items_raw:
                if not isinstance(entry, dict):
                    continue
                if not str(entry.get("amount") or "").strip():
                    unread_amounts += 1
                # Normalise the line-level discount: empty stays empty (no
                # discount on this line), populated values get the same
                # decimal treatment as amounts.
                line_disc_raw = entry.get("discount") or ""
                line_disc = (
                    _normalize_amount(line_disc_raw)
                    if str(line_disc_raw).strip()
                    else ""
                )
                # Hand-made mark on the row (2026-07-15). Recorded verbatim as
                # the model SAW it — normalization to the skill's vocabulary
                # happens in ``annotations``, and an unrecognised kind still
                # asks the user rather than being dropped. Never interpreted
                # here: what a strike MEANS is the user's call, not ours.
                annotation = _normalize_annotation_kind(entry.get("annotation"))
                items.append(
                    LineItem(
                        item_id=uuid.uuid4().hex[:12],
                        description=str(entry.get("description") or "").strip(),
                        quantity=str(entry.get("quantity") or "").strip(),
                        unit_price=str(entry.get("unit_price") or "").strip(),
                        amount=_normalize_amount(entry.get("amount") or "0"),
                        category_slug="",  # categorize skill assigns later
                        project_slug="",
                        tax_deductible=False,
                        notes="",
                        item_code=str(entry.get("item_code") or "").strip(),
                        discount=line_disc,
                        tax_rate=str(entry.get("tax_rate") or "").strip(),
                        annotation=annotation,
                        annotation_note=str(entry.get("annotation_note") or "").strip(),
                        annotation_resolution="",  # "" = the user hasn't ruled yet
                    )
                )

        total = _normalize_amount(extracted.get("total") or "0")
        tax_norm = _normalize_amount(extracted.get("tax") or "0")

        # Rule-15 step b — deterministic structural-line safety net. The prompt
        # (Lever 1) tells the model not to extract total/tax/payment rows as
        # items; weak local models ignore it. Drop those rows here so the item
        # sum reconciles. Runs on model-extracted items ONLY — correct_draft
        # (user edits) never reaches this builder. Stamped as a flag so the
        # first pass surfaces it to the user.
        builder_flags: list[str] = []
        # OCR-text fallback marker (2026-06-25) — set by ``_extract_image`` when
        # the vision call failed and extraction fell back to a text-LLM read of
        # the Tesseract transcript. Surface it so the user knows the draft was
        # not read from the image directly (lower confidence than a clean vision
        # read). Stamped here so EVERY draft-build path (first pass, in-pipeline
        # re-read, user re-extract) carries it.
        if extracted.get("_extracted_from_ocr_fallback"):
            builder_flags.append("extracted_from_ocr_fallback")
        # Segmented-read marker (2026-08-04) — the receipt was too long to
        # read in one shot, so the items were assembled from overlapping
        # bands. Surfaced so the user knows to give the item list a closer
        # look than a clean single-shot read: a seam merge can in principle
        # drop or double a row, and the totals reconciliation is the check
        # that catches it.
        if extracted.get("_segmented_bands"):
            builder_flags.append("segmented_extraction")
        if unread_amounts:
            builder_flags.append(f"item_amounts_unread:{unread_amounts}")
        if extracted.get("_segment_bands_failed"):
            builder_flags.append("segment_bands_failed")
        items, _dropped_structural = _filter_structural_line_items(
            items, total=total, tax=tax_norm,
        )
        if _dropped_structural:
            builder_flags.append("structural_lines_dropped")
            log.info(
                "Dropped %d structural/payment line(s) from extraction: %s",
                len(_dropped_structural), _dropped_structural,
            )

        # If the LLM returned no line items but a total, synthesise a single
        # line so downstream skills always have something to categorise.
        if not items and total != "0.00":
            items.append(
                LineItem(
                    item_id=uuid.uuid4().hex[:12],
                    description=str(extracted.get("merchant_raw") or "").strip()
                    or "Receipt total",
                    amount=total,
                )
            )

        # Phase 1.5 accounting fields. Empty strings when the LLM didn't
        # find the field on the receipt — never invented. The auditor flag
        # surface picks up gaps the user cares about (e.g. unreadable_total).
        subtotal_raw = extracted.get("subtotal") or ""
        subtotal_str = (
            _normalize_amount(subtotal_raw) if str(subtotal_raw).strip() else ""
        )
        discount_total_raw = extracted.get("discount_total") or ""
        discount_total_str = (
            _normalize_amount(discount_total_raw)
            if str(discount_total_raw).strip()
            else ""
        )
        tip_raw = extracted.get("tip") or ""
        tip_str = (
            _normalize_amount(tip_raw) if str(tip_raw).strip() else ""
        )
        # Signed öre/cash rounding (Swedish "Avrundning"/"Öresavrundning" line).
        # Kept as a normalized signed decimal — negative when the total rounded
        # DOWN. Empty when the receipt has no rounding line (card payments etc.).
        rounding_raw = extracted.get("rounding") or ""
        rounding_str = (
            _normalize_amount(rounding_raw) if str(rounding_raw).strip() else ""
        )
        # VAT breakdown: list of {rate, amount, taxable_base}. Each rate is
        # a percent string ("25", "12", "6"); amounts go through the same
        # decimal normaliser as totals. Empty list when receipt has no
        # breakdown OR for reverse-charge invoices.
        breakdown_raw = extracted.get("tax_breakdown") or []
        tax_breakdown: list[TaxLine] = []
        if isinstance(breakdown_raw, list):
            for entry in breakdown_raw:
                if not isinstance(entry, dict):
                    continue
                rate = str(entry.get("rate") or "").strip()
                amount_raw = entry.get("amount") or ""
                base_raw = entry.get("taxable_base") or ""
                if not rate and not amount_raw and not base_raw:
                    continue
                tax_breakdown.append(
                    TaxLine(
                        rate=normalize_rate(rate),
                        amount=(
                            _normalize_amount(amount_raw)
                            if str(amount_raw).strip()
                            else ""
                        ),
                        taxable_base=(
                            _normalize_amount(base_raw)
                            if str(base_raw).strip()
                            else ""
                        ),
                    )
                )

        # Single-rate synthesis: the common Swedish receipt prints one "Moms
        # 25%" line — a scalar `tax` + net `subtotal`, no per-rate table — so
        # the LLM fills `tax` but leaves the breakdown empty. Derive the one
        # bracket from the numbers already on the draft so the structured MOMS
        # record is always present + auditable. The rate is COMPUTED from
        # tax/base (not a jurisdiction table), multi-rate receipts already have
        # a filled array, and reverse-charge invoices are 0% by design — all
        # left untouched.
        reverse_charge = bool(extracted.get("reverse_charge", False))
        if not tax_breakdown and not reverse_charge:
            synth = synthesize_single_rate_breakdown(
                tax=tax_norm, subtotal=subtotal_str, total=total,
            )
            if synth is not None:
                tax_breakdown = [synth]

        draft = TransactionDraft(
            draft_id=draft_id,
            txn_date=self._normalise_date(extracted.get("txn_date")),
            merchant_slug="",  # filled in by resolve step
            merchant_raw=str(extracted.get("merchant_raw") or "").strip(),
            currency=self._normalise_currency(extracted.get("currency")),
            total=total,
            tax=tax_norm,
            project_slug="",
            items=tuple(items),
            payment_method=str(extracted.get("payment_method") or "").strip(),
            source_file=source_file,
            content_hash=content_hash,
            correlation_id=current_correlation_id(),
            audit_flags=tuple(builder_flags),
            extracted_at=datetime.now(UTC).isoformat(timespec="seconds"),
            # A reader can emit a control byte inside the number
            # ("2402\x002808", measured 2026-12-11); it is never part of it.
            receipt_number=strip_control_chars(str(extracted.get("receipt_number") or "")).strip(),
            document_type=str(extracted.get("document_type") or "").strip().lower(),
            subtotal=subtotal_str,
            vendor_tax_id=str(extracted.get("vendor_tax_id") or "").strip(),
            vendor_address=str(extracted.get("vendor_address") or "").strip(),
            due_date=self._normalise_date(extracted.get("due_date")),
            discount_total=discount_total_str,
            discount_description=str(extracted.get("discount_description") or "").strip(),
            tip=tip_str,
            rounding=rounding_str,
            tax_breakdown=tuple(tax_breakdown),
            buyer_tax_id=str(extracted.get("buyer_tax_id") or "").strip(),
            reverse_charge=reverse_charge,
            extraction_model=stated_model(extracted.get("_extraction_model")),
        )
        # Infer öresavrundning when the receipt didn't print an explicit
        # rounding line but the total is a whole unit and the items miss it by a
        # sub-half-unit residual (the öre-rounding signature). Bounded + recorded
        # so it can never mask a real misread. No-op when rounding is already set.
        inferred = self._infer_cash_rounding(draft)
        if inferred:
            draft = replace(draft, rounding=inferred)
        return draft

    # Currencies whose CASH totals round to a whole unit (öre/cent withdrawn):
    # Sweden (öresavrundning, 2010) + Norway. Value = smallest cash unit as a
    # decimal string (converted to Decimal in-method; Decimal isn't a
    # module-level import here).
    _CASH_ROUNDING_UNIT = {  # arch:deterministic — legal cash-rounding units per ISO 4217 currency
        "SEK": "1",
        "NOK": "1",
    }

    def _infer_cash_rounding(self, draft: TransactionDraft) -> str:
        """Return a signed rounding string when the receipt's residual looks
        like cash rounding (öresavrundning), else ``""``.

        Only fires when: rounding is empty; currency rounds cash to a whole unit
        (SEK/NOK); the printed total IS a whole unit (the rounding signature);
        the items reconcile to the total EXCEPT for a residual that is > the
        normal tolerance but ≤ half the rounding unit. Bounded to ±0.50 for SEK,
        so a genuine >50-öre misread still flags as ``totals_mismatch``.
        """
        from decimal import Decimal, InvalidOperation
        if (draft.rounding or "").strip():
            return ""
        unit_str = self._CASH_ROUNDING_UNIT.get((draft.currency or "").upper())
        if unit_str is None or not draft.items or draft.total == "0.00":
            return ""
        try:
            unit = Decimal(unit_str)
            total = Decimal(draft.total)
            if total != total.to_integral_value():
                return ""  # total isn't a whole unit → not cash-rounded
            items_sum = sum(Decimal(it.amount) for it in draft.items)
            disc = Decimal(draft.discount_total or "0")
            tax = Decimal(draft.tax or "0")
            tip = Decimal(draft.tip or "0")
            tolerance = Decimal(str(_currency_tolerance(
                draft.currency, default=self._currency_precision,
            )))
            half = unit / 2
            # Signed residual for the best-fitting convention (US pre-tax / EU inc-tax).
            for net in (items_sum - disc + tax + tip, items_sum - disc + tip):
                residual = total - net
                if tolerance < abs(residual) <= half:
                    return f"{residual:.2f}"
        except (InvalidOperation, ArithmeticError, ValueError):
            return ""
        return ""

    @staticmethod
    def _normalise_date(value: Any) -> str:
        """Coerce to YYYY-MM-DD; empty string if it is not a real calendar day.

        The shape check alone was not enough: ``^\\d{4}-\\d{2}-\\d{2}`` matches
        ``2026-02-31``, which is not a day, and the value becomes the folder the
        record is filed under and the period every report groups by.
        ``date.fromisoformat`` is the calendar check.

        Deliberately does NOT enforce a plausible-YEAR window, even though
        ``finance.dates`` has one. An out-of-range year is already answered here
        by a MORE specific mechanism: ``_validate`` flags ``future_date`` /
        ``implausible_past_date`` and keeps the extracted value as evidence for
        the strongest-model self-heal re-read. Nulling the date instead would
        replace a precise signal with a vague one ("unreadable") and throw away
        the reading the re-read needs. The hard year bound belongs at the WRITE
        boundary — ``_validate_user_date`` in the finance routes — which is
        where an implausible year actually reached the store.

        Returning "" on failure is load-bearing: ``_validate`` turns an empty
        ``txn_date`` into the ``unreadable_date`` flag, already wired to the
        self-heal re-read.
        """
        if not value:
            return ""
        text = str(value).strip()
        candidate = ""
        # Already ISO? (tolerates a trailing timestamp)
        if re.match(r"^\d{4}-\d{2}-\d{2}", text):
            candidate = text[:10]
        else:
            # Common alternates: MM/DD/YYYY, DD/MM/YYYY (ambiguous — prefer ISO)
            m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", text)
            if m:
                # Heuristic: if first part > 12, it's DD/MM
                a, b, y = m.groups()
                ai, bi = int(a), int(b)
                candidate = (
                    f"{y}-{bi:02d}-{ai:02d}" if ai > 12 else f"{y}-{ai:02d}-{bi:02d}"
                )
        if not candidate:
            return ""
        # A real day, or nothing. "malformed" is the only verdict acted on here.
        return "" if txn_date_problem(candidate) == "malformed" else candidate

    @staticmethod
    def _normalise_currency(value: Any) -> str:
        """Coerce to ISO 4217 code (3 letters uppercase). Empty on miss."""
        if not value:
            return ""
        text = str(value).strip().upper()
        # Strip symbols if the LLM included them
        symbol_map = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "KR": "SEK"}
        if text in symbol_map:
            return symbol_map[text]
        if re.match(r"^[A-Z]{3}$", text):
            return text
        return ""

    def _validate(self, draft: TransactionDraft) -> list[str]:
        """Compute audit_flags. Empty list = clean draft."""
        flags: list[str] = []

        if not draft.merchant_raw:
            flags.append("unreadable_merchant")
        if not draft.txn_date:
            flags.append("unreadable_date")
        if not draft.currency:
            flags.append("unreadable_currency")
        if draft.total == "0.00":
            flags.append("unreadable_total")
        # Future-date guard (clock skew tolerance: 1 day) + implausible-past
        # guard (2026-06-25): a vision model can misread the year far into the
        # PAST (the Plantagen slip read 2026 as 2022). The future-date guard
        # never catches that. A receipt older than the configured ceiling is
        # flagged so the strongest-model self-heal re-read fires
        # (implausible_past_date is in _SUMMARY_TROUBLE_FLAGS).
        if draft.txn_date:
            try:
                from agntspace.infra.timezone import now_local

                txn_d = date.fromisoformat(draft.txn_date)
                # The user's calendar day, not the OS's: a false future_date
                # flag is serialized into the pending draft AND triggers the
                # strongest-model self-heal re-read.
                today = now_local().date()
                if (txn_d - today).days > 1:
                    flags.append("future_date")
                else:
                    # 366 days/year keeps an exactly-N-years-old receipt from
                    # borderline-flagging across leap years.
                    max_age_days = self._resolve_max_receipt_age_years() * 366
                    if (today - txn_d).days > max_age_days:
                        flags.append("implausible_past_date")
            except ValueError:
                pass

        # Totals reconciliation (Phase 1.5, EU/US-aware fix 2026-04-26):
        # Two receipt conventions exist in the wild:
        #   US-style:  line items are EX-VAT (pre-tax). Tax is a separate
        #              line that adds to the total.
        #              sum(items) − discount + tax + tip = total
        #   EU-style:  line items are INC-VAT (the price you actually paid
        #              for that line). The tax line is informational
        #              ("incl. VAT 32.00") and is NOT additive — it just
        #              reports what portion of the total was VAT.
        #              sum(items) − discount + tip = total
        # Swedish receipts (Byggmax, ICA, COOP, etc.) all use EU-style;
        # US grocery / restaurant receipts use US-style. We don't know
        # which a given merchant uses without per-merchant config, so we
        # try BOTH and flag only if NEITHER reconciles within tolerance.
        # Conservative: prefer false-negative ("no flag, user should still
        # check") over false-positive ("flag, but the totals are fine").
        if draft.items and draft.total != "0.00":
            try:
                from decimal import Decimal
                # Per-currency tolerance: JPY tolerates 1 unit (no minor),
                # BHD tolerates 0.005, default 0.02. Without this lookup a
                # 1500 JPY receipt rounding to 1499.98 would false-flag.
                tolerance = Decimal(str(_currency_tolerance(
                    draft.currency, default=self._currency_precision,
                )))
                # Do the LINE ITEMS add up? Shared helper — the SAME definition
                # the reconcile loop retries against. None = uncomputable (bad
                # total) → treat as OK here; unreadable_total covers that case.
                gap = self._line_items_reconcile_gap(draft)
                line_ok = gap is None or gap <= tolerance
                # A self-consistent HEADER (subtotal + tax + tip − discount =
                # total) is NOT proof the line items are right — it only proves
                # the summary block agrees with itself. It may stand in for the
                # line-items check ONLY when the items are plausibly TRUNCATED
                # (the extractor caps at max_line_items and summarizes the
                # rest). For a COMPLETE item list, garbage lines must NOT be
                # masked by a consistent header — the gap that let a Plantagen
                # draft pass with line items off by 79.60 SEK while
                # subtotal+tax==total reconciled to the cent.
                header_ok = False
                if draft.subtotal and draft.subtotal.strip():
                    subtotal = Decimal(draft.subtotal)
                    tax = Decimal(draft.tax or "0")
                    discount_total = Decimal(draft.discount_total or "0")
                    tip = Decimal(draft.tip or "0")
                    rnd = Decimal(draft.rounding or "0")  # signed öre/cash rounding
                    total = Decimal(draft.total)
                    header_ok = abs(
                        (subtotal - discount_total + tax + tip + rnd) - total,
                    ) <= tolerance
                likely_truncated = len(draft.items) >= self._resolve_max_line_items()
                if not line_ok and not (header_ok and likely_truncated):
                    flags.append("totals_mismatch")
            except Exception:
                # Decimal parse failure → don't add a flag here; the
                # individual unreadable_total flag handles the bad-total case
                pass

        # Hand-made marks on a row (2026-07-15). A struck row is the strongest
        # human signal on a receipt and it means something the print does not.
        # Everything else in this method flags a number that looks WRONG; this
        # flags a row that looks RIGHT and isn't — the 2026-07-03 BAUHAUS
        # receipt reconciled to the cent WITH its struck row included, so no
        # other check here could ever have caught it. Unresolved marks block
        # approval (Rule 21: an observed gap is never silently accepted).
        flags.extend(_annotation_flags(draft))

        # VAT breakdown cross-check (Phase 1.5):
        # When a breakdown is present, sum-of-amounts should equal the
        # top-level `tax`. Empty breakdown is fine (consumer receipts often
        # don't print one, and reverse_charge invoices have empty breakdown
        # by design). Reverse-charge invoices skip the check entirely.
        if draft.tax_breakdown and not draft.reverse_charge:
            try:
                from decimal import Decimal
                breakdown_sum = sum(
                    Decimal(tl.amount or "0") for tl in draft.tax_breakdown
                )
                top_tax = Decimal(draft.tax or "0")
                if abs(breakdown_sum - top_tax) > Decimal(str(self._currency_precision)):
                    flags.append("vat_breakdown_mismatch")
            except Exception:
                # Don't add a flag on parse failure — same conservative
                # posture as the totals check.
                pass

        # Merchant-is-buyer guard (2026-06-17) — a weak vision model can read
        # the invoice's CUSTOMER name (the buyer) as the merchant when the
        # "Faktureras till" / "Kund" block is more prominent than the issuing
        # "Butik" seller. The prompt rule (seller-not-buyer) is the primary
        # fix; this is the deterministic safety net that flags the misread so
        # ``_maybe_reextract_with_hints`` escalates to the strongest installed
        # vision model. High precision: only fires on an EXACT normalized
        # full-name match against the owner's USER.md name.
        if draft.merchant_raw and _merchant_is_buyer_name(
            draft.merchant_raw, self._resolve_user_name(),
        ):
            flags.append("merchant_is_buyer")

        return flags

    def _repair_discount_signs(self, draft: TransactionDraft) -> TransactionDraft | None:
        """Deterministic reconciliation repair for a misread discount line.

        A common vision-model error on multibuy/discount receipts: the
        discount row (printed with a minus sign, e.g. ``-99,60``) is
        transcribed as a POSITIVE line item, so ``sum(items)`` overshoots the
        printed total. The printed total is ground truth — if flipping EXACTLY
        ONE positive line item to negative makes the receipt reconcile within
        tolerance (under either the US-style or EU-style formula), that line IS
        the discount and the model dropped its sign. Flip it.

        Returns the repaired draft (the flipped line's ``amount`` negated) when
        a UNIQUE single-line flip reconciles, else ``None``. Conservative by
        design:
          - single-line flips only (no combinatorial search across rows);
          - only when EXACTLY ONE flip reconciles (ambiguity → no change);
          - only flips a POSITIVE line to negative (never the reverse).
        The caller adds the ``discount_sign_corrected`` audit flag and recomputes
        flags (``totals_mismatch`` clears) when this returns a repaired draft.
        """
        from decimal import Decimal, InvalidOperation

        if not draft.items or draft.total == "0.00":
            return None
        try:
            total = Decimal(draft.total)
            tax = Decimal(draft.tax or "0")
            discount_total = Decimal(draft.discount_total or "0")
            tip = Decimal(draft.tip or "0")
            rnd = Decimal(draft.rounding or "0")  # signed öre/cash rounding
            amounts = [Decimal(it.amount) for it in draft.items]
        except (InvalidOperation, ValueError):
            return None
        tolerance = Decimal(str(_currency_tolerance(
            draft.currency, default=self._currency_precision,
        )))

        def reconciles(items_sum: Decimal, *, disc: Decimal) -> bool:
            # Mirror _validate's two-convention check: US-style (items pre-tax,
            # tax additive) OR EU-style (items inc-VAT, tax informational).
            us = abs((items_sum - disc + tax + tip + rnd) - total)
            eu = abs((items_sum - disc + tip + rnd) - total)
            return min(us, eu) <= tolerance

        base_sum = sum(amounts)
        if reconciles(base_sum, disc=discount_total):
            # Already balances under one of the conventions — nothing to repair.
            return None
        # Flipping line i from +amt to -amt changes the sum by -2*amt.
        # Standard case: the discount is stated ONLY as a (misread positive)
        # line; ``discount_total`` is a separate summary that is still
        # subtracted in the reconciliation.
        standard = [
            i for i, amt in enumerate(amounts)
            if amt > 0 and reconciles(base_sum - amt - amt, disc=discount_total)
        ]
        # Double-stated case (Swedish loyalty / Kundklubb receipts, the exact
        # form the user reported): the discount is printed BOTH as a line AND
        # in the ``discount_total`` summary, so the misread positive line's
        # magnitude equals ``discount_total``. Flipping that line embodies the
        # discount IN the line items, so ``discount_total`` must NOT be
        # subtracted again — and we zero the now-redundant summary field on the
        # way out so ``_validate`` (which subtracts ``discount_total``) keeps
        # reconciling. Gated on ``discount_total > 0`` so the discount_total==0
        # path (every prior test fixture) is byte-identical to before.
        double_stated: list[int] = []
        if discount_total > 0:
            double_stated = [
                i for i, amt in enumerate(amounts)
                if amt > 0
                and abs(amt - discount_total) <= tolerance
                and reconciles(base_sum - amt - amt, disc=Decimal("0"))
            ]
        # Standard reconciliation takes precedence; the double-stated branch is
        # the fallback that only fires when the summary field double-counts.
        winners = standard if standard else double_stated
        clear_discount_total = not standard and bool(double_stated)
        if len(winners) != 1:
            # Zero reconciling flips, or ambiguous (more than one) — leave the
            # totals_mismatch flag so the user reviews rather than guessing.
            return None
        idx = winners[0]
        flipped = list(draft.items)
        old = flipped[idx]
        flipped[idx] = replace(old, amount=f"{-amounts[idx]:.2f}")
        repaired = replace(draft, items=tuple(flipped))
        if clear_discount_total:
            # The flipped line now carries the discount; the summary field would
            # double-count. Clear it (the discount_description stays as context).
            repaired = replace(repaired, discount_total="0.00")
        return repaired

    # ────────────────────────────────────────────────────────────────────
    # Skill-driven duplicate detection (Phase 1.5)
    # ────────────────────────────────────────────────────────────────────
    async def _check_duplicates(self, draft: TransactionDraft) -> list[str]:
        """Apply each skill-driven dedup rule against the ledger.

        Returns a list of audit-flag strings (one per matching rule).
        Empty list when ledger is unwired, no rules are configured, or no
        rule matched. Never raises — a broken dedup rule should NOT block
        ingest; it just doesn't produce a flag.

        Strategy lives in [transaction-audit/config/audit.yaml](\
``defaults/skills/finance/transaction-audit/config/audit.yaml``).
        Engine code (this method) only EXECUTES rules; it doesn't
        encode any thresholds or field choices.
        """
        if self._ledger is None:
            return []
        rules = self._load_dedup_rules()
        if not rules:
            return []

        flags: list[str] = []
        for rule in rules:
            try:
                hit = await self._apply_dedup_rule(draft, rule)
                if hit:
                    flags.append(hit)
            except Exception:
                log.exception(
                    "dedup rule %r crashed (skipping)", rule.get("name", "?"),
                )
        return flags

    async def recheck_duplicate_flags(self) -> dict:
        """Re-run the current dedup rules on every row that carries one of
        their labels, and keep only the labels the rules still produce.

        The labels are this engine's own output, written once at arrival and
        never revisited; a rule corrected later (receipt numbers, 2026-12-11)
        would otherwise leave every old false label in place. Other flags on
        the row are kept as they are. The markdown mirror of each changed
        draft or verified row is rewritten with its new labels.
        """
        report = {"rows_checked": 0, "rows_changed": 0, "labels_removed": 0}
        if self._ledger is None or not hasattr(self._ledger, "txn_ids_with_flag_prefixes"):
            return report
        rules = self._load_dedup_rules()
        names = [str(r.get("name") or "") for r in rules if r.get("name")]
        if not names:
            return report
        prefixes = tuple(f"{n}:" for n in names)
        from agntspace.finance.storage import draft_from_transaction, write_draft, write_transaction
        from agntspace.finance.types import TransactionStatus

        for txn_id in await self._ledger.txn_ids_with_flag_prefixes(list(prefixes)):
            txn = await self._ledger.get_transaction(txn_id)
            if txn is None:
                continue
            report["rows_checked"] += 1
            as_draft = draft_from_transaction(txn)
            fresh: list[str] = []
            for rule in rules:
                try:
                    hit = await self._apply_dedup_rule(as_draft, rule, self_id=txn.txn_id)
                except Exception:
                    log.exception("dedup re-check: rule %r crashed", rule.get("name", "?"))
                    hit = None
                    fresh.extend(f for f in txn.audit_flags if f.startswith(f"{rule.get('name')}:"))
                if hit:
                    fresh.append(hit)
            kept = [f for f in txn.audit_flags if not f.startswith(prefixes)]
            new_flags = tuple(dict.fromkeys([*kept, *fresh]))
            if new_flags == tuple(txn.audit_flags):
                continue
            if not await self._ledger.set_audit_flags(txn_id, list(new_flags)):
                continue
            report["rows_changed"] += 1
            report["labels_removed"] += sum(
                1 for f in txn.audit_flags if f.startswith(prefixes) and f not in new_flags
            )
            if self._writer is None:
                continue
            updated = replace(txn, audit_flags=new_flags)
            try:
                with self._writer.trusted_scope("duplicate_flag_recheck"):
                    if txn.status == TransactionStatus.DRAFT:
                        await asyncio.to_thread(write_draft, self._writer, draft_from_transaction(updated))
                    elif txn.status == TransactionStatus.VERIFIED:
                        await asyncio.to_thread(write_transaction, self._writer, updated)
            except Exception:
                log.exception("dedup re-check: mirror rewrite failed for %s", txn_id)
        if report["rows_changed"]:
            log.info("dedup re-check: %s", report)
        return report

    def _load_dedup_rules(self) -> list[dict]:
        """Read ``dedup_rules`` from the transaction-audit skill YAML.

        Falls through to an empty list when:
          - skill loader is unwired (e.g. tests without a SkillLoader),
          - the skill is missing from the loader,
          - the YAML is missing the ``dedup_rules`` key.

        Conservative: a misconfigured skill produces zero flags rather
        than crash. The engine never invents rules — silence is correct.
        """
        if self._skill_loader is None:
            return []
        try:
            cfg = self._skill_loader.get_skill_config("transaction-audit", "audit")
        except Exception:
            return []
        if not isinstance(cfg, dict):
            return []
        rules = cfg.get("dedup_rules") or []
        return [r for r in rules if isinstance(r, dict)]

    async def _apply_dedup_rule(
        self, draft: TransactionDraft, rule: dict, *, self_id: str = "",
    ) -> str | None:
        """Run a single dedup rule. Returns the audit-flag string on a
        hit, ``None`` otherwise.

        Rule schema is documented in [audit.yaml](\
``defaults/skills/finance/transaction-audit/config/audit.yaml``).
        """
        from datetime import date, timedelta

        # Required-non-empty gate: skip when any required field is empty
        # on the draft (would match anything in the ledger otherwise).
        require = rule.get("require_non_empty") or []
        for field_name in require:
            if not str(getattr(draft, field_name, "") or "").strip():
                return None

        match_fields = rule.get("match_fields") or []
        if not match_fields:
            return None

        # Compute the date window for the search. Default 7 days when not
        # specified — conservative middle ground.
        window_days = int(rule.get("window_days", 7))
        try:
            txn_d = date.fromisoformat(draft.txn_date)
            since = (txn_d - timedelta(days=window_days)).isoformat()
            until = (txn_d + timedelta(days=window_days)).isoformat()
        except Exception:
            # Bad txn_date → skip rule (the unreadable_date flag handles it)
            return None

        # Pre-filter the ledger by the strongest indexed field in match_fields
        # to avoid scanning every transaction. merchant_slug + txn_date both
        # have indexes; vendor_tax_id doesn't yet (Phase 2 candidate).
        list_kwargs: dict = {"since": since, "until": until, "limit": 200}
        if "merchant_slug" in match_fields:
            list_kwargs["merchant_slug"] = draft.merchant_slug
        # Status filter — exclude rejected/archived/own draft. Default
        # excludes archived+rejected; we further skip the draft's own row.
        candidates = await self._ledger.list_transactions(**list_kwargs)

        # Amount-match config (within tolerance)
        amount_match = rule.get("amount_match") or ""
        amount_tolerance = rule.get(
            "amount_tolerance",
            self._currency_precision,
        )

        from decimal import Decimal

        # Fields whose differing values clear a match (both sides must carry
        # one): two receipts with their own, different numbers are two
        # purchases whatever their date and amount say.
        def _ident(value: object) -> str:
            text = strip_control_chars(str(value or ""))
            return "".join(ch for ch in text.casefold() if ch.isalnum())

        distinct_fields = [str(f) for f in (rule.get("distinct_when_differ") or [])]
        own_id = self_id or draft.draft_id
        for txn in candidates:
            if txn.txn_id == own_id:
                continue  # don't match against the draft itself
            if any(
                _ident(getattr(draft, f, "")) and _ident(getattr(txn, f, ""))
                and _ident(getattr(draft, f, "")) != _ident(getattr(txn, f, ""))
                for f in distinct_fields
            ):
                continue
            # Field-by-field exact match for non-empty match_fields
            ok = True
            for field_name in match_fields:
                draft_val = str(getattr(draft, field_name, "") or "").strip()
                txn_val = str(getattr(txn, field_name, "") or "").strip()
                if not draft_val or draft_val != txn_val:
                    ok = False
                    break
            if not ok:
                continue
            # Optional amount tolerance check
            if amount_match:
                try:
                    a = Decimal(getattr(draft, amount_match, "0") or "0")
                    b = Decimal(getattr(txn, amount_match, "0") or "0")
                    if abs(a - b) > Decimal(str(amount_tolerance)):
                        continue
                except Exception:
                    continue
            # Match!
            template = rule.get("flag_template") or "{name}:{existing_id}"
            return template.format(
                name=rule.get("name", "duplicate"),
                existing_id=txn.txn_id,
            )
        return None

    async def record_photo_move(
        self, intake_logical: str, filed_logical: str, txn_id: str = "",
    ) -> bool:
        """Remember where the photo that arrived as ``intake_logical`` went.

        A channel links a photo in chat by its intake name; filing renames it
        (``library/YYYY-MM/<draft_id><ext>``) or deletes it as a duplicate of
        a receipt already filed, and the Telegram channel may move a refused
        one out of finance. ``finance.photo_links.record_photo_move`` is the
        one writer; this is its entry point for callers holding the ingest
        engine rather than the ledger.
        """
        return await photo_links.record_photo_move(
            self._ledger, intake_logical=intake_logical,
            filed_logical=filed_logical, txn_id=txn_id,
        )

    async def _find_existing_by_hash(self, content_hash: str) -> TransactionDraft | None:
        """Look up any prior verified transaction with this content_hash.

        Drafts in pending/ aren't checked here — the user might have a
        partly-extracted draft they're correcting. Only verified ledger
        rows count as duplicates.
        """
        if self._ledger is None or not content_hash:
            return None
        try:
            # list_transactions doesn't filter by hash directly. Iterate the
            # latest few and compare. For Phase 1 this is fine; Phase 2 adds
            # a dedicated hash index lookup.
            recent = await self._ledger.list_transactions(limit=200)
            for txn in recent:
                if txn.content_hash == content_hash:
                    # Convert Transaction → minimal Draft shape for the dedup return
                    return TransactionDraft(
                        draft_id=txn.txn_id,
                        txn_date=txn.txn_date,
                        merchant_slug=txn.merchant_slug,
                        merchant_raw="",
                        currency=txn.currency,
                        total=txn.total,
                        tax=txn.tax,
                        project_slug=txn.project_slug,
                        items=txn.items,
                        payment_method=txn.payment_method,
                        source_file=txn.source_file,
                        content_hash=txn.content_hash,
                        correlation_id=txn.correlation_id,
                        notes="(duplicate of verified transaction)",
                    )
        except Exception:
            log.exception("Dedup lookup failed")
        return None

    async def _persist_draft_to_ledger(self, draft: TransactionDraft) -> bool:
        """Write the draft as a status=draft row in the ledger.

        Same idempotent-on-content-hash semantics as ``commit_transaction``.
        Lets the API list pending drafts via the same SQLite query path
        used for the verified ledger — single source for queries.

        Returns:
            True when the ledger row was committed (or no ledger is wired
            — treated as a no-op success for legacy boot paths). False
            when ``commit_transaction`` raised — typically a SQLite
            ``OperationalError: database is locked``. The caller MUST
            check this and skip the happy-path activity emission so the
            user sees an honest failure signal instead of "✅ Drafted"
            for a draft whose ledger row never landed. The 8-orphan
            incident on 2026-04-29 traced to this contract being void
            (``commit_transaction`` swallowed exceptions and returned
            "" so the caller never knew).
        """
        if self._ledger is None:
            return True
        try:
            # ``_draft_to_txn`` is the single source for the draft → ledger-row
            # mapping (preserves every accounting field + audit flags). The
            # re-extract path uses the same helper, so the two can't drift.
            await self._ledger.commit_transaction(self._draft_to_txn(draft))
            return True
        except Exception as exc:
            log.exception("Failed to persist draft %s to ledger", draft.draft_id)
            # Surface the silent-failure to /api/activity. The boot-time
            # reconcile pass will pick this draft up next restart (or
            # the user can trigger ``POST /api/finance/reconcile`` now),
            # but in the meantime the user (and the agent's relationship
            # context) sees that something didn't land. High importance
            # because this is exactly the BAUHAUS-class incident that
            # used to disappear from every observability surface.
            self._emit_activity(
                action="receipt_ledger_persist_failed",
                summary=(
                    f"Ledger commit failed for draft {draft.draft_id} "
                    f"({draft.merchant_raw or '?'} {draft.total} {draft.currency}) "
                    f"— markdown intact, will reconcile on next boot or via "
                    f"POST /api/finance/reconcile"
                ),
                details={
                    "draft_id": draft.draft_id,
                    "merchant_raw": draft.merchant_raw,
                    "total": draft.total,
                    "currency": draft.currency,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:240],
                    "recovery": (
                        "boot_reconcile_will_recover "
                        "(agntspace.finance.reconcile) OR "
                        "POST /api/finance/reconcile"
                    ),
                },
                importance="high",
            )
            return False


__all__ = ["IngestResult", "ReceiptIngest", "ReextractResult"]
