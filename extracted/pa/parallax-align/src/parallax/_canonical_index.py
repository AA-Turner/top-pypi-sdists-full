"""Streaming canonical target-block builder for `parallax makedb`.

Produces the exact same global target ordering and block cuts as
`_execution._order` + `_execution._ranges` (ascending `(blake2b_64(aa), len,
name, aa_bytes)`), so freshly built indices execute directly with zero
scratch spill and zero host copy at search time.

Memory and file-descriptor usage stay strictly bounded:
- Seekable plain FASTAs use a two-pass byte-offset index (~32 B/sequence) and
  read each output block in sequential file-offset order (0 B temp disk).
- Compressed (`.gz`/`.bgz`), FASTQ, bare-CR, or `stdin` inputs stay in RAM when
  they fit within one block, and otherwise partition into 64 radix buckets by
  6-bit chunks of the 64-bit `blake2b` digest (`<= 65` simultaneous open FDs,
  strictly below macOS's default `ulimit -n = 256`, recursively sub-partitioning
  only when `cnt > 1` and `bucket_aa > block_aa_limit`).
"""
from __future__ import annotations

import array
import hashlib
import struct
import tempfile
from pathlib import Path
from typing import Callable, Iterator

import numpy as np

from ._outfmt import InputFormatError, strip_sequence_whitespace
from .tables import _AA_ASCII_LUT, protein_to_aa_idx

_RADIX_BITS = 6
_RADIX_BRANCH = 1 << _RADIX_BITS  # 64 buckets (peak open FDs <= 65 << 256)
_RADIX_MASK = _RADIX_BRANCH - 1
_RADIX_MAX_PASSES = 10  # 10 * 6 = 60 top bits of 64-bit digest


def _ranges(offsets, capacity):
    """Contiguous half-open row ranges matching `_execution._ranges` identically."""
    i = 0
    while i < len(offsets) - 1:
        end = int(np.searchsorted(offsets, offsets[i] + capacity, side="right")) - 1
        end = max(end, i + 1)
        yield i, end
        i = end


_AA_TRANS_256 = _AA_ASCII_LUT.tobytes()
_REC_HDR = struct.Struct(">8sIII")


def _aa_bytes_from_ascii(seq_b: bytes) -> bytes:
    return seq_b.translate(_AA_TRANS_256)


def _aa_bytes_from_str(seq: str) -> bytes:
    if seq.isascii():
        return seq.encode("ascii").translate(_AA_TRANS_256)
    return protein_to_aa_idx(seq).tobytes()


def _aa_digest_bytes(seq: str) -> bytes:
    return hashlib.blake2b(_aa_bytes_from_str(seq), digest_size=8).digest()


def _radix_digit(d8: bytes, pass_idx: int) -> int:
    val = int.from_bytes(d8, "big")
    shift = 64 - _RADIX_BITS * (pass_idx + 1)
    if shift >= 0:
        return (val >> shift) & _RADIX_MASK
    return (val << (-shift)) & _RADIX_MASK


def _parse_fasta_record_bytes_with_title(raw: bytes, seq_idx: int) -> tuple[str, str, str]:
    """Parse one raw FASTA record slice into `(seqid, seq, full_title)`."""
    lines = raw.splitlines()
    name = f"seq_{seq_idx}"
    title = name
    parts: list[str] = []
    saw_hdr = False
    for ln in lines:
        if ln.isascii():
            s_b = ln.strip()
            if not s_b:
                continue
            if not saw_hdr and s_b.startswith(b">"):
                hdr_s = s_b[1:].decode("ascii").strip()
                if hdr_s:
                    title = hdr_s.replace("\t", " ").replace("\r", " ").replace("\n", " ")
                    name = hdr_s.split()[0]
                else:
                    name = f"seq_{seq_idx}"
                    title = name
                saw_hdr = True
            else:
                parts.append(strip_sequence_whitespace(s_b).decode("ascii"))
        else:
            s = ln.decode("utf-8", errors="ignore").strip()
            if not s:
                continue
            if not saw_hdr and s.startswith(">"):
                hdr_s = s[1:].strip()
                if hdr_s:
                    title = hdr_s.replace("\t", " ").replace("\r", " ").replace("\n", " ")
                    name = hdr_s.split()[0]
                else:
                    name = f"seq_{seq_idx}"
                    title = name
                saw_hdr = True
            else:
                parts.append(strip_sequence_whitespace(s))
    return name, "".join(parts), title


def _parse_fasta_record_bytes(raw: bytes, seq_idx: int) -> tuple[str, str]:
    """Parse one raw FASTA record slice identically to `engine.iter_sequences`."""
    nm, sq, _ = _parse_fasta_record_bytes_with_title(raw, seq_idx)
    return nm, sq


def _is_seekable_plain_fasta(path: str | Path) -> bool:
    if str(path) == "-":
        return False
    p = Path(path)
    if not p.is_file():
        return False
    try:
        with open(p, "rb") as fh:
            if not fh.seekable():
                return False
            magic = fh.read(2)
            if magic == b"\x1f\x8b":
                return False
            fh.seek(0)
            while True:
                ln = fh.readline()
                if not ln:
                    return True
                if b"\r" in ln and not (ln.endswith(b"\r\n") and ln.count(b"\r") == 1):
                    return False
                s = ln.strip() if ln.isascii() else ln.decode("utf-8", errors="strict").strip().encode("utf-8")
                if s:
                    return s.startswith(b">")
    except (OSError, UnicodeDecodeError):
        return False


def _iter_seekable_fasta_blocks(
    path: Path,
    block_aa_limit: int,
    include_titles: bool = False,
    fallback_iter_fn: Callable[[str | Path], Iterator[tuple]] | None = None,
) -> Iterator[tuple[int, list]]:
    """Two-pass O(32 B/seq) byte-offset canonical block builder for plain FASTAs."""
    hashes = array.array("Q")
    aa_lens = array.array("q")
    byte_starts = array.array("q")
    byte_lens = array.array("q")

    bare_cr_found = False
    with open(path, "rb") as fh:
        rec_start = -1
        cur_aa = 0
        hasher = hashlib.blake2b(digest_size=8)
        while True:
            pos = fh.tell()
            ln = fh.readline()
            if not ln:
                break
            if b"\r" in ln and not (ln.endswith(b"\r\n") and ln.count(b"\r") == 1):
                bare_cr_found = True
                break
            if ln.isascii():
                s_b = ln.strip()
                if not s_b:
                    continue
                if s_b.startswith(b">"):
                    if rec_start >= 0:
                        hashes.append(int.from_bytes(hasher.digest(), "big"))
                        aa_lens.append(cur_aa)
                        byte_starts.append(rec_start)
                        byte_lens.append(pos - rec_start)
                    rec_start = pos
                    hasher = hashlib.blake2b(digest_size=8)
                    cur_aa = 0
                else:
                    if rec_start < 0:
                        raise InputFormatError(f"Input {path} is not valid FASTA/FASTQ.")
                    s_b = strip_sequence_whitespace(s_b)
                    hasher.update(_aa_bytes_from_ascii(s_b))
                    cur_aa += len(s_b)
            else:
                try:
                    s = ln.decode("utf-8", errors="strict").strip()
                except UnicodeDecodeError as exc:
                    raise InputFormatError(f"Input {path} is not valid UTF-8 FASTA/FASTQ.") from exc
                if not s:
                    continue
                if s.startswith(">"):
                    if rec_start >= 0:
                        hashes.append(int.from_bytes(hasher.digest(), "big"))
                        aa_lens.append(cur_aa)
                        byte_starts.append(rec_start)
                        byte_lens.append(pos - rec_start)
                    rec_start = pos
                    hasher = hashlib.blake2b(digest_size=8)
                    cur_aa = 0
                else:
                    if rec_start < 0:
                        raise InputFormatError(f"Input {path} is not valid FASTA/FASTQ.")
                    aa_b = _aa_bytes_from_str(strip_sequence_whitespace(s))
                    hasher.update(aa_b)
                    cur_aa += len(aa_b)
        if bare_cr_found:
            fh.close()
            if fallback_iter_fn is None:
                raise InputFormatError(f"Input {path} uses bare-CR line endings without a stream reader.")
            yield from _iter_radix_stream_blocks(fallback_iter_fn(path), block_aa_limit, include_titles=include_titles)
            return
        if rec_start >= 0:
            end_pos = fh.tell()
            hashes.append(int.from_bytes(hasher.digest(), "big"))
            aa_lens.append(cur_aa)
            byte_starts.append(rec_start)
            byte_lens.append(end_pos - rec_start)

        n = len(hashes)
        if n == 0:
            return

        h_np = np.frombuffer(hashes, dtype=np.uint64)
        l_np = np.frombuffer(aa_lens, dtype=np.int64)
        s_np = np.frombuffer(byte_starts, dtype=np.int64)
        bl_np = np.frombuffer(byte_lens, dtype=np.int64)
        order = np.argsort(h_np, kind="mergesort")

        # Disambiguate rare duplicate 64-bit hashes by (len, name, aa_bytes).
        h_ord = h_np[order]
        links = h_ord[1:] == h_ord[:-1]
        if np.any(links):
            bounds = np.flatnonzero(np.diff(np.r_[False, links, False])).reshape(-1, 2)
            for a_i, b_i in bounds:
                run = order[a_i : b_i + 1]
                keys = {}
                for k_i in run[np.argsort(s_np[run], kind="stable")]:
                    ki = int(k_i)
                    fh.seek(int(s_np[ki]))
                    nm, sq, _ = _parse_fasta_record_bytes_with_title(fh.read(int(bl_np[ki])), ki)
                    keys[ki] = (int(l_np[ki]), nm, _aa_bytes_from_str(sq))
                order[a_i : b_i + 1] = sorted((int(k_i) for k_i in run), key=lambda ki: keys[ki])
        del h_ord, links

        offs = np.empty(n + 1, dtype=np.int64)
        offs[0] = 0
        np.cumsum(l_np[order], out=offs[1:])

        parse_fn = _parse_fasta_record_bytes_with_title if include_titles else _parse_fasta_record_bytes
        for bid, (lo, hi) in enumerate(_ranges(offs, int(block_aa_limit))):
            blk_ids = order[lo:hi]
            m = len(blk_ids)
            recs_ord: list = [None] * m
            read_perm = np.argsort(s_np[blk_ids], kind="stable")
            for pos_in_blk in read_perm:
                p_i = int(pos_in_blk)
                ki = int(blk_ids[p_i])
                fh.seek(int(s_np[ki]))
                recs_ord[p_i] = parse_fn(fh.read(int(bl_np[ki])), ki)
            yield bid, recs_ord


def _sort_records_canonical(
    recs: list[tuple[bytes, str, str, str]], include_titles: bool = False,
) -> list:
    """Sort `(digest_8b, name, seq, title)` tuples in exact `_execution._order` order."""
    if len(recs) <= 1:
        return [(r[1], r[2], r[3]) for r in recs] if include_titles else [(r[1], r[2]) for r in recs]
    recs.sort(key=lambda r: (r[0], len(r[2]), r[1]))
    i = 0
    n = len(recs)
    while i < n - 1:
        if recs[i][0] == recs[i + 1][0] and len(recs[i][2]) == len(recs[i + 1][2]) and recs[i][1] == recs[i + 1][1]:
            j = i + 1
            while j + 1 < n and recs[j + 1][0] == recs[i][0] and len(recs[j + 1][2]) == len(recs[i][2]) and recs[j + 1][1] == recs[i][1]:
                j += 1
            recs[i : j + 1] = sorted(recs[i : j + 1], key=lambda r: _aa_bytes_from_str(r[2]))
            i = j + 1
        else:
            i += 1
    if include_titles:
        return [(r[1], r[2], r[3]) for r in recs]
    return [(r[1], r[2]) for r in recs]


def _write_radix_rec(fh, d8: bytes, nm: str, sq: str, title: str) -> None:
    nm_b = nm.encode("utf-8", errors="ignore")
    sq_b = sq.encode("utf-8", errors="ignore")
    ti_b = b"" if title == nm else title.encode("utf-8", errors="ignore")
    fh.write(_REC_HDR.pack(d8, len(nm_b), len(sq_b), len(ti_b)))
    fh.write(nm_b)
    fh.write(sq_b)
    if ti_b:
        fh.write(ti_b)


def _iter_sorted_bucket_file(
    bp: Path, cnt: int, bucket_aa: int, cap: int, pass_idx: int, root: Path, include_titles: bool,
) -> Iterator[tuple]:
    """Yield canonically sorted records from one bucket file, sub-partitioning 64-way only if `cnt > 1` & oversized."""
    if cnt > 1 and bucket_aa > cap and pass_idx < _RADIX_MAX_PASSES:
        sub_dir = root / f"sub_{bp.stem}_p{pass_idx}"
        sub_dir.mkdir(exist_ok=True)
        sub_paths = [sub_dir / f"s{i:02d}.bin" for i in range(_RADIX_BRANCH)]
        sub_fhs = [open(p, "wb", buffering=16384) for p in sub_paths]
        sub_counts = [0] * _RADIX_BRANCH
        sub_aa = [0] * _RADIX_BRANCH
        try:
            with open(bp, "rb", buffering=1 << 20) as fh:
                for _ in range(cnt):
                    hdr = fh.read(_REC_HDR.size)
                    d8, nlen, slen, tlen = _REC_HDR.unpack(hdr)
                    payload = fh.read(nlen + slen + tlen)
                    sb = _radix_digit(d8, pass_idx)
                    sub_fhs[sb].write(hdr)
                    sub_fhs[sb].write(payload)
                    sub_counts[sb] += 1
                    sub_aa[sb] += slen
        finally:
            for sf in sub_fhs:
                sf.close()
        bp.unlink(missing_ok=True)
        for sb in range(_RADIX_BRANCH):
            if sub_counts[sb] == 0:
                sub_paths[sb].unlink(missing_ok=True)
                continue
            yield from _iter_sorted_bucket_file(
                sub_paths[sb], sub_counts[sb], sub_aa[sb], cap, pass_idx + 1, root, include_titles,
            )
        try:
            sub_dir.rmdir()
        except OSError:
            pass
        return

    b_recs: list[tuple[bytes, str, str, str]] = []
    with open(bp, "rb", buffering=1 << 20) as fh:
        for _ in range(cnt):
            hdr = fh.read(_REC_HDR.size)
            d8, nlen, slen, tlen = _REC_HDR.unpack(hdr)
            nm = fh.read(nlen).decode("utf-8")
            sq = fh.read(slen).decode("utf-8")
            ti = fh.read(tlen).decode("utf-8") if tlen else nm
            b_recs.append((d8, nm, sq, ti))
    bp.unlink(missing_ok=True)
    yield from _sort_records_canonical(b_recs, include_titles=include_titles)


def _iter_radix_stream_blocks(
    seq_iter: Iterator[tuple],
    block_aa_limit: int,
    include_titles: bool = False,
) -> Iterator[tuple[int, list]]:
    """Bounded-RAM, bounded-FD (<= 65 open FDs) 64-way radix canonical sorter."""
    cap = int(block_aa_limit)
    small_buf: list[tuple[bytes, str, str, str]] = []
    acc_aa = 0
    spilled = False
    tmp_dir: tempfile.TemporaryDirectory[str] | None = None
    bucket_paths: list[Path] = []
    bucket_fhs = []
    bucket_counts = [0] * _RADIX_BRANCH
    bucket_aa = [0] * _RADIX_BRANCH

    def _emit_to_bucket(d8: bytes, nm: str, sq: str, title: str) -> None:
        b_idx = _radix_digit(d8, 0)
        _write_radix_rec(bucket_fhs[b_idx], d8, nm, sq, title)
        bucket_counts[b_idx] += 1
        bucket_aa[b_idx] += len(sq)

    try:
        for rec in seq_iter:
            if len(rec) == 3:
                nm, sq, title = rec
            else:
                nm, sq = rec
                title = nm
            d8 = _aa_digest_bytes(sq)
            if not spilled:
                if small_buf and acc_aa + len(sq) > cap:
                    spilled = True
                    tmp_dir = tempfile.TemporaryDirectory(prefix="parallax_canon_")
                    root = Path(tmp_dir.name)
                    bucket_paths = [root / f"b{i:02d}.bin" for i in range(_RADIX_BRANCH)]
                    bucket_fhs = [open(p, "wb", buffering=65536) for p in bucket_paths]
                    for pd8, pnm, psq, pti in small_buf:
                        _emit_to_bucket(pd8, pnm, psq, pti)
                    small_buf.clear()
                    _emit_to_bucket(d8, nm, sq, title)
                else:
                    small_buf.append((d8, nm, sq, title))
                    acc_aa += len(sq)
            else:
                _emit_to_bucket(d8, nm, sq, title)

        if not spilled:
            yield 0, _sort_records_canonical(small_buf, include_titles=include_titles)
            return

        for fh in bucket_fhs:
            fh.close()
        bucket_fhs.clear()

        root = Path(tmp_dir.name)
        bid = 0
        cur_recs: list = []
        cur_aa = 0
        for b_idx in range(_RADIX_BRANCH):
            cnt = bucket_counts[b_idx]
            bp = bucket_paths[b_idx]
            if cnt == 0:
                bp.unlink(missing_ok=True)
                continue
            for item in _iter_sorted_bucket_file(bp, cnt, bucket_aa[b_idx], cap, 1, root, include_titles):
                L = len(item[1])
                if cur_recs and cur_aa + L > cap:
                    yield bid, cur_recs
                    bid += 1
                    cur_recs = []
                    cur_aa = 0
                cur_recs.append(item)
                cur_aa += L
        if cur_recs or bid == 0:
            yield bid, cur_recs
    finally:
        for fh in bucket_fhs:
            try:
                fh.close()
            except OSError:
                pass
        if tmp_dir is not None:
            tmp_dir.cleanup()


def iter_canonical_target_blocks(
    target_fasta: str | Path,
    block_aa_limit: int,
    iter_sequences_fn: Callable[[str | Path], Iterator[tuple[str, str]]],
) -> Iterator[tuple[int, list[tuple[str, str]]]]:
    """Yield `(block_id, recs_ord)` globally sorted & cut identically to `_execution`."""
    emitted = False
    if _is_seekable_plain_fasta(target_fasta):
        for blk in _iter_seekable_fasta_blocks(
            Path(target_fasta), int(block_aa_limit), include_titles=False, fallback_iter_fn=iter_sequences_fn,
        ):
            emitted = True
            yield blk
    else:
        for blk in _iter_radix_stream_blocks(iter_sequences_fn(target_fasta), int(block_aa_limit), include_titles=False):
            emitted = True
            yield blk
    if not emitted:
        yield 0, []


def iter_canonical_target_blocks_with_titles(
    target_fasta: str | Path,
    block_aa_limit: int,
    iter_sequences_titles_fn: Callable[[str | Path], Iterator[tuple[str, str, str]]],
) -> Iterator[tuple[int, list[tuple[str, str, str]]]]:
    """Yield `(block_id, [(name, seq, title), ...])` globally sorted & cut identically to `_execution`."""
    emitted = False
    if _is_seekable_plain_fasta(target_fasta):
        for blk in _iter_seekable_fasta_blocks(
            Path(target_fasta), int(block_aa_limit), include_titles=True, fallback_iter_fn=iter_sequences_titles_fn,
        ):
            emitted = True
            yield blk
    else:
        for blk in _iter_radix_stream_blocks(iter_sequences_titles_fn(target_fasta), int(block_aa_limit), include_titles=True):
            emitted = True
            yield blk
    if not emitted:
        yield 0, []
