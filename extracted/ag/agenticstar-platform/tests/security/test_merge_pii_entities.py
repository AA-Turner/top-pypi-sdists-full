"""検出のまとめ方とマスク。検出の種類を落とさず、重なった範囲を全部隠し、後ろの文字を消さないこと。"""
import random
import time
from dataclasses import replace

import pytest

from agenticstar_platform.security.base import PIICategory, PIIEntity, SecurityClientBase

_TEXT = "tel 090-1234-5678 end"
_PHONE, _OTHER = PIICategory.PHONE_NUMBER, PIICategory.OTHER


def _e(offset, length, category=_PHONE):
    return PIIEntity(category=category, text=_TEXT[offset:offset + length], offset=offset, length=length, confidence=0.9)


@pytest.mark.parametrize("provider, regex, expected, masked", [
    ([], [], [], _TEXT),
    ([], [_e(4, 13), _e(4, 13, _OTHER)], [(4, 13, _PHONE), (4, 13, _OTHER)], "tel *** end"),
    ([_e(4, 13)], [_e(8, 4, _OTHER)], [(4, 13, _PHONE)], "tel *** end"),
    ([_e(4, 8)], [_e(4, 13)], [(4, 13, _PHONE)], "tel *** end"),
    ([_e(4, 8)], [_e(4, 13), _e(4, 13, _OTHER)], [(4, 13, _PHONE)], "tel *** end"),
    ([_e(4, 3, _OTHER), _e(8, 4)], [_e(4, 13)], [(4, 13, _OTHER), (8, 4, _PHONE)], "tel *** end"),
    ([_e(4, 13), _e(8, 4, _OTHER)], [], [(4, 13, _PHONE), (8, 4, _OTHER)], "tel *** end"),  # 短い方の種類も残す
    ([_e(4, 8), _e(8, 9, _OTHER)], [], [(4, 8, _PHONE), (8, 9, _OTHER)], "tel *** end"),
    ([_e(18, 3, _OTHER)], [_e(4, 13)], [(18, 3, _OTHER), (4, 13, _PHONE)], "tel *** ***"),
])
def test_merge_and_mask(provider, regex, expected, masked):
    merged = SecurityClientBase._merge_pii_entities(_TEXT, provider, regex)
    assert [(e.offset, e.length, e.category) for e in merged] == expected
    assert all(e.text == _TEXT[e.offset:e.offset + e.length] for e in merged)
    assert SecurityClientBase._mask_pii_entities(_TEXT, merged, "***") == masked


def _merge_by_full_scan(text, provider_entities, regex_entities):
    """3.6.1 までのまとめ方 (検出 1 件ごとに全部を見る)。"""
    merged = list(provider_entities)
    for r in regex_entities:
        hits = [i for i, p in enumerate(provider_entities)
                if r.offset < p.offset + p.length and p.offset < r.offset + r.length]
        if not hits:
            merged.append(r)
        elif not any(merged[i].offset <= r.offset and r.offset + r.length <= merged[i].offset + merged[i].length
                     for i in hits):
            e = merged[hits[0]]
            start, end = min(e.offset, r.offset), max(e.offset + e.length, r.offset + r.length)
            merged[hits[0]] = replace(e, offset=start, length=end - start, text=text[start:end])
    return merged


def test_result_is_the_same_as_a_full_scan():
    rng = random.Random(0)
    for _ in range(5_000):
        provider, regex = ([_e(rng.randrange(0, 20), rng.randrange(0, 8), rng.choice([_PHONE, _OTHER]))
                            for _ in range(rng.randrange(0, 7))] for _ in range(2))
        assert SecurityClientBase._merge_pii_entities(_TEXT, provider, regex) == _merge_by_full_scan(_TEXT, provider, regex)


def test_many_findings_are_merged_quickly():
    """件数の 2 乗の時間がかかる作りでは、この件数で 1 分を超える。"""
    text = "090-1234-5678\n" * 30_000
    found = [PIIEntity(category=_PHONE, text=text[i:i + 13], offset=i, length=13, confidence=0.9)
             for i in range(0, len(text), 14)]
    started = time.perf_counter()
    assert len(SecurityClientBase._merge_pii_entities(text, found, found)) == 30_000
    whole = PIIEntity(category=_OTHER, text=text, offset=0, length=len(text), confidence=0.9)  # 全文を覆う検出が 1 件
    assert len(SecurityClientBase._merge_pii_entities(text, [whole, *found], found)) == 30_001
    assert time.perf_counter() - started < 10
