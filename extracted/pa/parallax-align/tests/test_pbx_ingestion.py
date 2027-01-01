"""Self-contained offline tests for canonical PBX v1 (.pbx) ingestion in PARALLAX."""
from __future__ import annotations

import base64
import gzip
import json
import struct
import zlib
from pathlib import Path

import numpy as np
import pytest

import parallax
from parallax._pbx import (
    CODEC_DEFLATE,
    ESCAPE,
    HEADER,
    MAGIC,
    PbxError,
    PbxReader,
    is_pbx_source,
    load_pbx_query_ids,
    read_pbx,
    select_fasta_from_pbx,
    select_pxdb_from_pbx,
)


def _shuffle(arr: np.ndarray) -> bytes:
    raw = np.ascontiguousarray(arr).view(np.uint8)
    w = arr.dtype.itemsize
    if w == 1:
        return raw.tobytes()
    n = raw.size // w
    return np.ascontiguousarray(raw.reshape(n, w).T).tobytes()


def _deflate_raw(payload: bytes) -> bytes:
    co = zlib.compressobj(level=6, method=zlib.DEFLATED, wbits=-15)
    return co.compress(payload) + co.flush()


def _encode_shard(mat_rows: list[list[tuple[int, float]]], index_width: int, lut_vals: np.ndarray) -> bytes:
    sizes = np.array([len(r) for r in mat_rows], dtype="<u4")
    idx_list: list[int] = []
    vals_list: list[float] = []
    for row in mat_rows:
        for j, v in row:
            idx_list.append(j)
            vals_list.append(v)
    dt_i = np.dtype("<u2") if index_width == 2 else np.dtype("<u4")
    idx = np.array(idx_list, dtype=dt_i)
    gaps = np.empty_like(idx)
    if idx.size:
        gaps[0] = idx[0]
        if idx.size > 1:
            gaps[1:] = idx[1:] - idx[:-1]
    val_map = {float(v): i for i, v in enumerate(lut_vals)}
    codes = np.empty(idx.size, dtype=np.uint8)
    escapes: list[float] = []
    for k, v in enumerate(vals_list):
        if float(v) in val_map:
            codes[k] = val_map[float(v)]
        else:
            codes[k] = ESCAPE
            escapes.append(float(v))
    out = bytearray()
    out.extend(_shuffle(sizes))
    out.extend(_shuffle(gaps))
    out.extend(codes.tobytes())
    if escapes:
        out.extend(_shuffle(np.array(escapes, dtype="<f4")))
    return bytes(out)


def _write_synthetic_pbx(
    path: Path,
    *,
    gene_names: list[str],
    gene_ids: list[str] | None,
    counts: np.ndarray,  # (n_cells, n_genes) float32
    clusters: np.ndarray,
    cluster_names: list[str],
    meta: dict,
    include_markers: bool = True,
) -> Path:
    n_cells, n_genes = counts.shape
    blocks_meta = []
    payloads = bytearray()

    def _align8():
        pad = (-len(payloads)) % 8
        if pad:
            payloads.extend(b"\x00" * pad)

    def _add_block(name: str, btype: str, arrays_spec: list[tuple[str, str, list[int], bytes, str | None]], extra: dict | None = None):
        _align8()
        raw = bytearray()
        arr_entries = []
        for aname, adtype, ashape, abytes, afilt in arrays_spec:
            at = len(raw)
            raw.extend(abytes)
            ent = {"name": aname, "dtype": adtype, "shape": ashape, "at": at, "bytes": len(abytes)}
            if afilt:
                ent["filter"] = afilt
            arr_entries.append(ent)
        packed = _deflate_raw(bytes(raw))
        off = len(payloads)
        payloads.extend(packed)
        bm = {
            "name": name, "type": btype, "codec": CODEC_DEFLATE,
            "offset": off, "size": len(packed), "raw": len(raw),
            "crc": zlib.crc32(packed) & 0xFFFFFFFF, "arrays": arr_entries,
        }
        if extra:
            bm.update(extra)
        blocks_meta.append(bm)

    # cell/barcode & cell/cluster
    barcodes = "\n".join(f"CELL_{i:04d}" for i in range(n_cells)).encode("utf-8")
    _add_block("cell/barcode", "column", [("barcode", "utf8", [n_cells], barcodes, None)])
    cl_u8 = np.asarray(clusters, dtype=np.uint8)
    _add_block("cell/cluster", "column", [("cluster", "u8", [n_cells], cl_u8.tobytes(), None)], extra={"categories": cluster_names})

    # gene/name, optional gene/id, gene/detected
    _add_block("gene/name", "gene", [("name", "utf8", [n_genes], "\n".join(gene_names).encode("utf-8"), None)])
    if gene_ids is not None:
        _add_block("gene/id", "gene", [("id", "utf8", [n_genes], "\n".join(gene_ids).encode("utf-8"), None)])
    det = (counts > 0.5).sum(axis=0).astype("<u4")
    _add_block("gene/detected", "gene", [("cells", "u32", [n_genes], _shuffle(det), "shuffle")])

    # cluster_sums
    n_cl = len(cluster_names)
    cs_nc = np.array([int((cl_u8 == c).sum()) for c in range(n_cl)], dtype="<u4")
    cs_sum = np.zeros((n_genes, n_cl), dtype="<f4")
    cs_det = np.zeros((n_genes, n_cl), dtype="<u4")
    for c in range(n_cl):
        sub = counts[cl_u8 == c]
        cs_sum[:, c] = sub.sum(axis=0)
        cs_det[:, c] = (sub > 0.5).sum(axis=0)
    _add_block(
        "cluster_sums", "summary",
        [
            ("n_cells", "u32", [n_cl], _shuffle(cs_nc), "shuffle"),
            ("sum", "f32", [n_genes, n_cl], _shuffle(cs_sum), "shuffle"),
            ("detected", "u32", [n_genes, n_cl], _shuffle(cs_det), "shuffle"),
        ],
    )

    # Optional markers block
    if include_markers:
        k_mk = min(3, n_genes)
        mk_gene = np.zeros((n_cl, k_mk), dtype="<u4")
        mk_score = np.zeros((n_cl, k_mk), dtype="<f4")
        mk_names: list[str] = []
        for c in range(n_cl):
            order = np.argsort(-cs_sum[:, c])[:k_mk]
            mk_gene[c] = order.astype("<u4")
            mk_score[c] = (cs_sum[order, c] + 1.0).astype("<f4")
            mk_names.extend(gene_names[int(g)] for g in order)
        _add_block(
            "markers", "summary",
            [
                ("gene", "u32", [n_cl, k_mk], _shuffle(mk_gene), "shuffle"),
                ("score", "f32", [n_cl, k_mk], _shuffle(mk_score), "shuffle"),
                ("name", "utf8", [len(mk_names)], "\n".join(mk_names).encode("utf-8"), None),
            ],
        )

    # Counts: dictionary + deflate-raw gene shards & deflate-raw cell chunks
    lut = np.array([1.0, 2.0, 5.0, 10.0], dtype="<f4")
    gene_rows = [[(i, float(counts[i, g])) for i in range(n_cells) if counts[i, g] != 0.0] for g in range(n_genes)]
    cell_rows = [[(g, float(counts[i, g])) for g in range(n_genes) if counts[i, g] != 0.0] for i in range(n_cells)]

    _align8()
    g_raw = _encode_shard(gene_rows, 2, lut)
    g_pk = _deflate_raw(g_raw)
    g_off = len(payloads)
    payloads.extend(g_pk)

    _align8()
    c_raw = _encode_shard(cell_rows, 2, lut)
    c_pk = _deflate_raw(c_raw)
    c_off = len(payloads)
    payloads.extend(c_pk)

    directory = {
        "format": "pbx",
        "version": 1,
        "meta": meta,
        "blocks": blocks_meta,
        "counts": {
            "dictionary": base64.b64encode(lut.tobytes()).decode("ascii"),
            "escape": ESCAPE,
            "genes": {
                "codec": CODEC_DEFLATE, "index_width": 2,
                "start": [0, n_genes], "offset": [g_off], "size": [len(g_pk)],
                "raw": [len(g_raw)], "values": [sum(len(r) for r in gene_rows)],
                "crc": [zlib.crc32(g_pk) & 0xFFFFFFFF],
            },
            "cells": {
                "codec": CODEC_DEFLATE, "index_width": 2,
                "start": [0, n_cells], "offset": [c_off], "size": [len(c_pk)],
                "raw": [len(c_raw)], "values": [sum(len(r) for r in cell_rows)],
                "crc": [zlib.crc32(c_pk) & 0xFFFFFFFF],
            },
        },
    }
    dir_raw = json.dumps(directory).encode("utf-8")
    dir_pk = _deflate_raw(dir_raw)
    dir_offset = 64
    data_offset = ((dir_offset + len(dir_pk) + 7) // 8) * 8
    file_len = data_offset + len(payloads)

    hdr_wo_crc = struct.pack(
        "<8sHHIQIIIIIIQI",
        MAGIC, 1, 64, 0, n_cells, n_genes,
        dir_offset, len(dir_pk), len(dir_raw), zlib.crc32(dir_pk) & 0xFFFFFFFF,
        data_offset, file_len, data_offset,
    )
    hdr = hdr_wo_crc + struct.pack("<I", zlib.crc32(hdr_wo_crc) & 0xFFFFFFFF)
    out = bytearray(hdr)
    out.extend(dir_pk)
    out.extend(b"\x00" * (data_offset - len(out)))
    out.extend(payloads)
    path.write_bytes(bytes(out))
    return path


def test_pbx_reader_counts_parity_and_crc_verification(tmp_path):
    counts = np.array(
        [
            [1.0, 0.0, 7.5, 0.0, 2.0],
            [0.0, 5.0, 0.0, 12.25, 0.0],
            [10.0, 2.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 3.75],
        ],
        dtype=np.float32,
    )
    pbx = _write_synthetic_pbx(
        tmp_path / "sample.pbx",
        gene_names=["AARS1", "BRCA1", "TP53", "CDK2", "GAPDH"],
        gene_ids=["P49588", "P38398", "P04637", "P24941", "P04406"],
        counts=counts,
        clusters=np.array([0, 0, 1, 1], dtype=np.uint8),
        cluster_names=["T_cell", "B_cell"],
        meta={"species": "homo_sapiens", "modality": "rna"},
        include_markers=True,
    )
    assert is_pbx_source(pbx)
    assert is_pbx_source("https://example.org/data/sample.pbx?token=1")
    assert not is_pbx_source(tmp_path / "queries.faa")

    with PbxReader(pbx) as r:
        assert (r.n_cells, r.n_genes) == (4, 5)
        assert r.gene_names() == ["AARS1", "BRCA1", "TP53", "CDK2", "GAPDH"]
        assert r.gene_ids() == ["P49588", "P38398", "P04637", "P24941", "P04406"]
        assert r.cluster_categories() == ["T_cell", "B_cell"]
        X_cells = r.read_counts_csr(force_gene_fallback=False).toarray()
        X_genes = r.read_counts_csr(force_gene_fallback=True).toarray()
        np.testing.assert_array_equal(X_cells, counts)
        np.testing.assert_array_equal(X_genes, counts)

    d = read_pbx(pbx, load_counts=False)
    assert d["shape"] == (4, 5) and d["X"] is None and d["var"]["gene_id"][0] == "P49588"

    # Corrupt a byte in the header -> must fail CRC-32 cleanly
    bad = bytearray(pbx.read_bytes())
    bad[12] ^= 0xFF
    bad_p = tmp_path / "bad.pbx"
    bad_p.write_bytes(bytes(bad))
    with pytest.raises(PbxError, match="CRC-32"):
        PbxReader(bad_p)


def test_pbx_query_selection_modes_and_fasta_pxdb_and_cli(tmp_path):
    rng = np.random.default_rng(2026)
    aa20 = np.array(list("ACDEFGHIKLMNPQRSTVWY"))
    seqs = {
        "P49588": "".join(rng.choice(aa20, 140)),
        "P38398": "".join(rng.choice(aa20, 140)),
        "P04637": "".join(rng.choice(aa20, 140)),
        "ENSG00000141510": "".join(rng.choice(aa20, 140)),
        "UNEXPRESSED": "".join(rng.choice(aa20, 140)),
    }
    # Proteomics-style .pbx (no markers block; UniProt IDs in gene/id, symbols in gene/name)
    counts_prot = np.array(
        [
            [20.0, 0.0, 15.0, 0.0, 0.0],
            [18.0, 0.0, 12.0, 0.0, 0.0],
            [0.0, 30.0, 0.0, 25.0, 0.0],
            [0.0, 28.0, 0.0, 22.0, 0.0],
        ],
        dtype=np.float32,
    )
    pbx_prot = _write_synthetic_pbx(
        tmp_path / "proteomics.pbx",
        gene_names=["AARS1", "BRCA1", "TP53", "ENSEMBL_GENE", "ZERO_GENE"],
        gene_ids=["P49588", "P38398", "P04637", "ENSG00000141510", "ZERO_ID"],
        counts=counts_prot,
        clusters=np.array([0, 0, 1, 1], dtype=np.uint8),
        cluster_names=["Myeloid", "Lymphoid"],
        meta={"species": "homo_sapiens", "modality": "proteomics"},
        include_markers=False,
    )
    # RNA-seq-style .pbx with markers block
    pbx_rna = _write_synthetic_pbx(
        tmp_path / "scrna.pbx",
        gene_names=["AARS1", "BRCA1", "TP53", "ENSEMBL_GENE", "ZERO_GENE"],
        gene_ids=None,
        counts=counts_prot,
        clusters=np.array([0, 0, 1, 1], dtype=np.uint8),
        cluster_names=["Myeloid", "Lymphoid"],
        meta={"species": "homo_sapiens", "modality": "rna"},
        include_markers=True,
    )

    # 1. Proteomics auto falls back to expressed, skips ZERO_GENE
    q_prot = load_pbx_query_ids(pbx_prot)
    assert q_prot["selection"] == "expressed"
    assert set(q_prot["ids"]) == {"P49588", "P38398", "P04637", "ENSG00000141510"}
    assert "ZERO_ID" not in q_prot["ids"]
    with pytest.raises(PbxError, match="markers"):
        load_pbx_query_ids(pbx_prot, selection="markers")

    # 2. Cluster-restricted selection by category name
    q_myel = load_pbx_query_ids(pbx_prot, cluster="Myeloid", top_k=2)
    assert q_myel["ids"] == ["P49588", "P04637"]

    # 3. RNA-seq auto picks markers; cluster="Lymphoid" ranks BRCA1 & ENSEMBL_GENE first
    q_rna = load_pbx_query_ids(pbx_rna, cluster="Lymphoid", top_k=2)
    assert q_rna["selection"] == "markers"
    assert q_rna["names"] == ["BRCA1", "ENSEMBL_GENE"]

    # 4. Reference FASTA (.gz) filtering matching UniProt pipe headers, GN=, and Ensembl versioned IDs
    ref_fa_gz = tmp_path / "proteome.faa.gz"
    with gzip.open(ref_fa_gz, "wt", encoding="utf-8") as fh:
        fh.write(f">sp|P49588|SYAC_HUMAN Alanine--tRNA ligase GN=AARS1\n{seqs['P49588']}\n")
        fh.write(f">tr|P38398|BRCA1_HUMAN Breast cancer type 1 GN=BRCA1\n{seqs['P38398']}\n")
        fh.write(f">ENSG00000141510.18 transcript:ENST00000269305\n{seqs['ENSG00000141510']}\n")
        fh.write(f">UNRELATED_99999 decoy\n{seqs['UNEXPRESSED']}\n")
    sel_fa = tmp_path / "selected.faa"
    rep_fa = select_fasta_from_pbx(pbx_prot, ref_fa_gz, sel_fa)
    assert rep_fa["n_scanned"] == 4 and rep_fa["n_matched"] == 3
    assert "UNRELATED_99999" not in sel_fa.read_text()

    # 5. Build a real --fast .pxdb and verify direct select_pxdb_from_pbx AND CLI blastp --fast!
    from parallax import cli, fast_cpu
    plain_fa = tmp_path / "db.faa"
    plain_fa.write_text(
        f">sp|P49588|SYAC_HUMAN\n{seqs['P49588']}\n"
        f">sp|P38398|BRCA1_HUMAN\n{seqs['P38398']}\n"
        f">sp|P04637|P53_HUMAN\n{seqs['P04637']}\n"
        f">UNRELATED_99999\n{seqs['UNEXPRESSED']}\n"
    )
    db_dir = tmp_path / "db.pxdb"
    fast_cpu.makedb_aa_only(plain_fa, db_dir, quiet=True)

    pxdb_fa = tmp_path / "from_pxdb.faa"
    rep_db = select_pxdb_from_pbx(pbx_prot, db_dir, pxdb_fa, cluster="Myeloid", top_k=2)
    assert rep_db["n_matched"] == 2
    assert set(rep_db["matched_ids"]) == {"sp|P49588|SYAC_HUMAN", "sp|P04637|P53_HUMAN"}

    # 6a. End-to-end CLI: direct -q proteomics.pbx against -d db.pxdb!
    out1 = tmp_path / "cli_direct.tsv"
    cli.main(["blastp", "--fast", "-d", str(db_dir), "-q", str(pbx_prot), "--pbx-cluster", "Myeloid", "--pbx-top-k", "2", "-o", str(out1), "-e", "1e-5", "--quiet"])
    rows1 = [ln.split("\t") for ln in out1.read_text().splitlines() if ln.strip()]
    qids1 = {r[0] for r in rows1}
    assert qids1 == {"sp|P49588|SYAC_HUMAN", "sp|P04637|P53_HUMAN"}

    # 6b. End-to-end CLI: -q proteome.faa.gz --pbx proteomics.pbx!
    out2 = tmp_path / "cli_flag.tsv"
    cli.main(["blastp", "--fast", "-d", str(db_dir), "-q", str(ref_fa_gz), "--pbx", str(pbx_prot), "--pbx-cluster", "Lymphoid", "--pbx-top-k", "1", "-o", str(out2), "-e", "1e-5", "--quiet"])
    rows2 = [ln.split("\t") for ln in out2.read_text().splitlines() if ln.strip()]
    assert len(rows2) >= 1 and all(r[0] == "tr|P38398|BRCA1_HUMAN" for r in rows2)

    # 7. Public lazy exports from top-level `parallax`
    assert parallax.load_pbx_query_ids is load_pbx_query_ids
    assert parallax.PbxReader is PbxReader


def test_pbx_hostile_header_overflow_oob_csr_and_held_back_keys(tmp_path):
    """Hostile .pbx files must raise clean PbxError (never SIGSEGV / int32 overflow) and strip held-back keys."""
    import zlib as _z
    from parallax import _pbx

    # 1. Hostile header dimension 0x80000005 (> int32 max) with valid CRC-32 must raise PbxError cleanly
    bad_hdr = tmp_path / "hostile_dim.pbx"
    body = _pbx.HEADER.pack(
        _pbx.MAGIC, 1, 0, 0, 0x80000005, 10, 64, 2, 2, _z.crc32(b"{}") & 0xFFFFFFFF, 66, 66, 66, 0
    )
    crc = _z.crc32(body[:-4]) & 0xFFFFFFFF
    bad_hdr.write_bytes(body[:-4] + struct.pack("<I", crc) + b"{}")
    with pytest.raises(_pbx.PbxError, match="dimensions"):
        _pbx.PbxReader(bad_hdr)

    # 2. Arbitrary-precision shape overflow check in _decode_array (0x80000005 * 2 must never wrap int32!)
    with pytest.raises(_pbx.PbxError):
        _pbx._decode_array(b"\x00" * 16, {"name": "x", "dtype": "f32", "shape": [0x80000005, 2], "at": 0, "bytes": 16})
    with pytest.raises(_pbx.PbxError):
        _pbx._decode_array(b"\x00" * 16, {"name": "x", "dtype": "f32", "shape": [65536, 65536], "at": 0, "bytes": 0})

    # 3. OOB / non-monotone CSR indptr and out-of-range indices must raise clean PbxError
    with pytest.raises(_pbx.PbxError, match="non-monotone"):
        _pbx._validate_csr_arrays(
            np.array([0, 3, 2], dtype=np.int64),
            np.array([0, 1], dtype=np.int32),
            np.array([1.0, 1.0], dtype=np.float32),
            2, 5, "test",
        )
    with pytest.raises(_pbx.PbxError, match="out of bounds"):
        _pbx._validate_csr_arrays(
            np.array([0, 1], dtype=np.int64),
            np.array([99], dtype=np.int32),
            np.array([1.0], dtype=np.float32),
            1, 5, "test",
        )
    # Hostile shard with delta gap pushing index >= minor_dim
    raw_bad = np.array([1], dtype="<u4").tobytes() + np.array([50], dtype="<u2").tobytes() + bytes([1])
    with pytest.raises(_pbx.PbxError, match="out-of-range"):
        _pbx._decode_shard(raw_bad, rows=1, nnz=1, width=2, lut=np.arange(256, dtype=np.float32), minor_dim=10)

    # 4. Held-back keys (cell/rheon_*, unprefixed rheon_*, X_rheon_*, meta.tools.rheon) stripped cleanly!
    hb = tmp_path / "held_back.pbx"
    dir_obj = {
        "meta": {"species": "test", "flow": {"x": 1}, "rheon_ver": 1, "tools": {"rheon": {"a": 1}, "keep": 2}},
        "blocks": [
            {"name": "cell/rheon_score", "source": "other", "offset": 0, "size": 0, "raw": 0, "codec": 0, "crc": 0, "arrays": []},
            {"name": "rheon_legacy", "source": "other", "offset": 0, "size": 0, "raw": 0, "codec": 0, "crc": 0, "arrays": []},
            {"name": "X_rheon_lat", "source": "other", "offset": 0, "size": 0, "raw": 0, "codec": 0, "crc": 0, "arrays": []},
        ],
    }
    dir_raw = json.dumps(dir_obj).encode("utf-8")
    comp = _z.compressobj(6, _z.DEFLATED, -15)
    dir_pk = comp.compress(dir_raw) + comp.flush()
    hb_body = _pbx.HEADER.pack(
        _pbx.MAGIC, 1, 0, 0, 2, 2, 64, len(dir_pk), len(dir_raw), _z.crc32(dir_pk) & 0xFFFFFFFF,
        64 + len(dir_pk), 64 + len(dir_pk), 64 + len(dir_pk), 0,
    )
    hb_crc = _z.crc32(hb_body[:-4]) & 0xFFFFFFFF
    hb.write_bytes(hb_body[:-4] + struct.pack("<I", hb_crc) + dir_pk)
    with _pbx.PbxReader(hb) as r:
        assert r.blocks == {}
        assert "flow" not in r.meta and "rheon_ver" not in r.meta
        assert r.meta["tools"] == {"keep": 2}


def test_pbx_hostile_dos_values_and_corrupt_deflate_raise_pbx_error(tmp_path):
    """Hostile values=[10**12], oversized counts.dictionary, and corrupt deflate must raise PbxError (never MemoryError/zlib.error)."""
    import base64 as _b64, zlib as _z
    from parallax import _pbx

    # 1. Corrupt deflate stream raises PbxError (not raw zlib.error)
    with pytest.raises(_pbx.PbxError):
        _pbx._decompress(b"\xff\xff\xff\xff", _pbx.CODEC_DEFLATE, 16)

    # 2. Deflate bomb exceeding declared raw_size raises PbxError
    comp = _z.compressobj(6, _z.DEFLATED, -15)
    bomb = comp.compress(b"A" * 4096) + comp.flush()
    with pytest.raises(_pbx.PbxError, match="exceeded"):
        _pbx._decompress(bomb, _pbx.CODEC_DEFLATE, 32)

    # 3. Hostile values=[10**12] raises PbxError before allocating 4 TiB (never MemoryError!)
    def _write_dir(path, dir_obj, nc=4, ng=4):
        dr = json.dumps(dir_obj).encode("utf-8")
        co = _z.compressobj(6, _z.DEFLATED, -15)
        dp = co.compress(dr) + co.flush()
        body = _pbx.HEADER.pack(
            _pbx.MAGIC, 1, 0, 0, nc, ng, 64, len(dp), len(dr), _z.crc32(dp) & 0xFFFFFFFF,
            64 + len(dp), 64 + len(dp), 64 + len(dp), 0,
        )
        crc = _z.crc32(body[:-4]) & 0xFFFFFFFF
        path.write_bytes(body[:-4] + struct.pack("<I", crc) + dp)

    p_dos = tmp_path / "dos_nnz.pbx"
    _write_dir(p_dos, {
        "meta": {},
        "blocks": [],
        "counts": {
            "dictionary": _b64.b64encode(np.zeros(4, dtype="<f4").tobytes()).decode("ascii"),
            "cells": {"start": [0, 4], "offset": [0], "size": [0], "raw": [0], "crc": [0], "values": [10**12], "index_width": 2, "codec": 2},
            "genes": {"start": [0, 4], "offset": [0], "size": [0], "raw": [0], "crc": [0], "values": [10**12], "index_width": 2, "codec": 2},
        },
    })
    with _pbx.PbxReader(p_dos) as r:
        with pytest.raises(_pbx.PbxError, match="exceeds"):
            r.read_counts_csr(force_gene_fallback=False)
        with pytest.raises(_pbx.PbxError, match="exceeds"):
            r.read_counts_csr(force_gene_fallback=True)

    # 4. Oversized counts.dictionary (>256 float32s) raises PbxError (not ValueError)
    p_dict = tmp_path / "bad_dict.pbx"
    _write_dir(p_dict, {
        "meta": {},
        "blocks": [],
        "counts": {"dictionary": _b64.b64encode(np.zeros(300, dtype="<f4").tobytes()).decode("ascii")},
    })
    with pytest.raises(_pbx.PbxError, match="dictionary"):
        _pbx.PbxReader(p_dict)


def test_pbx_zero_scipy_fallback_parity_and_hostile_checks(tmp_path, monkeypatch):
    """read_counts_csr() & read_pbx() MUST work identically with zero scipy installed (cell chunks, gene-shard CSC->CSR fallback, empty counts, and hostile DoS)."""
    import sys as _sys, zlib as _z
    from parallax import _pbx

    dense = np.array(
        [
            [1.0, 0.0, 7.5, 0.0, 2.0],
            [0.0, 5.0, 0.0, 12.25, 0.0],
            [10.0, 2.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 3.75],
        ],
        dtype=np.float32,
    )
    pbx_path = _write_synthetic_pbx(
        tmp_path / "noscipy_sample.pbx",
        gene_names=["AARS1", "BRCA1", "TP53", "CDK2", "GAPDH"],
        gene_ids=["P49588", "P38398", "P04637", "P24941", "P04406"],
        counts=dense,
        clusters=[0, 0, 1, 1],
        cluster_names=["C0", "C1"],
        meta={"assay": "scRNA"},
    )
    monkeypatch.setitem(_sys.modules, "scipy", None)
    monkeypatch.setitem(_sys.modules, "scipy.sparse", None)

    with _pbx.PbxReader(pbx_path) as r:
        x_cells = r.read_counts_csr(force_gene_fallback=False)
        x_genes = r.read_counts_csr(force_gene_fallback=True)
    assert isinstance(x_cells, _pbx._NumpyCsrMatrix)
    assert isinstance(x_genes, _pbx._NumpyCsrMatrix)
    assert x_cells.shape == dense.shape == x_genes.shape
    assert x_cells.dtype == np.float32 and x_genes.dtype == np.float32
    assert x_cells.nnz == x_genes.nnz == int((dense != 0).sum())
    np.testing.assert_array_equal(x_cells.toarray(), dense)
    np.testing.assert_array_equal(x_genes.toarray(), dense)
    np.testing.assert_array_equal(x_cells.todense(), dense)
    np.testing.assert_array_equal(x_cells.T.toarray(), dense.T)
    assert x_cells.tocsr() is x_cells
    np.testing.assert_array_equal(x_cells.indptr, x_genes.indptr)
    np.testing.assert_array_equal(x_cells.indices, x_genes.indices)
    np.testing.assert_array_equal(x_cells.data, x_genes.data)

    d = _pbx.read_pbx(pbx_path, as_anndata=False, load_counts=True)
    np.testing.assert_array_equal(d["X"].toarray(), dense)

    # Empty-counts .pbx works without scipy
    dr = json.dumps({"meta": {}, "blocks": []}).encode("utf-8")
    co = _z.compressobj(6, _z.DEFLATED, -15)
    dp = co.compress(dr) + co.flush()
    body = _pbx.HEADER.pack(
        _pbx.MAGIC, 1, 0, 0, 3, 5, 64, len(dp), len(dr), _z.crc32(dp) & 0xFFFFFFFF,
        64 + len(dp), 64 + len(dp), 64 + len(dp), 0,
    )
    crc = _z.crc32(body[:-4]) & 0xFFFFFFFF
    p_empty = tmp_path / "empty_counts.pbx"
    p_empty.write_bytes(body[:-4] + struct.pack("<I", crc) + dp)
    with _pbx.PbxReader(p_empty) as re_r:
        xe = re_r.read_counts_csr()
    assert isinstance(xe, _pbx._NumpyCsrMatrix) and xe.shape == (3, 5) and xe.nnz == 0
    np.testing.assert_array_equal(xe.toarray(), np.zeros((3, 5), dtype=np.float32))


def test_select_fasta_from_pbx_warns_on_species_mismatch(tmp_path, capsys):
    import numpy as np
    from parallax._pbx import select_fasta_from_pbx

    pbx_p = _write_synthetic_pbx(
        tmp_path / "mouse.pbx",
        gene_ids=["ENSMUSG00000000001", "ENSMUSG00000000002"],
        gene_names=["Gnai3", "Cdc45"],
        counts=np.array([[2.0, 0.0], [1.0, 3.0]], dtype=np.float32),
        clusters=np.array([0, 1], dtype=np.int32),
        cluster_names=["c0", "c1"],
        meta={"species": "mus_musculus", "modality": "scRNA"},
    )
    human_fa = tmp_path / "human_uniprot.faa"
    human_fa.write_text(
        ">sp|P08754|GNAI3_HUMAN Guanine nucleotide-binding protein OS=Homo sapiens OX=9606 GN=GNAI3\n"
        "MGCTLSAEDKAAVERSKMIDRNLREDGEKAAKEVKLLLLGAGESGKSTIVKQMKIIHEDGYSEEECRQYRAVVYSNTIQSIMAIVKAMGNLQ\n"
        ">sp|O75419|CDC45_HUMAN Cell division control protein 45 OS=Homo sapiens OX=9606 GN=CDC45\n"
        "MFVSDFRKEFYEVVQSQRVLLFVASDVDALCACKILQALFQCDHVQYTLVPVSGWQELETAFLEHKEQFHYFILINCGANVDLLDILQPDED\n"
    )
    rep = select_fasta_from_pbx(pbx_p, human_fa, tmp_path / "sel.faa")
    err = capsys.readouterr().err
    assert rep["n_matched"] == 2
    assert "mus_musculus" in err and "homo sapiens" in err.lower()
