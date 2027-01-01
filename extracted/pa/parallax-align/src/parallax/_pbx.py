"""Zero-dependency canonical PBX v1 (.pbx) reader and PARALLAX query selector.

Implements the PBX1 v1 binary specification using only Python's standard library
(`zlib`, `struct`, `json`, `base64`, `urllib.request`, `gzip`) plus `numpy`
(with optional `panbiota_atlas`, `scipy.sparse`, `anndata`/`pandas`, and
`zstandard`/`compression.zstd` when installed).

Key guarantees:
- Accepts local `.pbx` paths (`str | os.PathLike`) and HTTP(S) Range URLs.
- Delegates to `panbiota_atlas.PbxFile` when installed for `read_pbx()` (or runs
  the bit-identical zero-dependency NumPy + stdlib `zlib` implementation).
- Verifies header, directory, and block CRC-32 checksums on every read.
- Streams cell chunks via Zstandard when available, and automatically falls back
  to deflate-raw gene shards (pure stdlib `zlib`) for bit-identical counts.
- Extracts expressed and cluster-marker protein/gene identifiers (`gene/id`,
  `gene/name`, `gene/detected`, `markers`, `cluster_sums`) for homology search
  query selection against reference FASTA/proteome files or `.pxdb` databases.
"""
from __future__ import annotations

import base64
import gzip
import json
import math
import os
import re
import struct
import sys
import tempfile
import urllib.request
import zlib
from pathlib import Path
from typing import Any, Iterator

import numpy as np

MAGIC = b"PBX1\x00\x00\x00\x00"
VERSION = 1
HEADER = struct.Struct("<8sHHIQIIIIIIQII")
HEADER_LENGTH = 64
CODEC_NONE, CODEC_ZSTD, CODEC_DEFLATE = 0, 1, 2
ESCAPE = 255
FRONT_READ = 256 * 1024

DTYPES = {
    "f32": "<f4", "f64": "<f8", "u8": "|u1", "i8": "|i1",
    "u16": "<u2", "u32": "<u4", "i32": "<i4",
}
_HELD_BACK_PREFIXES = ("rheon_", "X_rheon_", "rheon/")
_MAX_PBX_DIM = 0x7FFFFFFF
_AA_DECODE = "ACDEFGHIKLMNPQRSTVWY*X"
_GN_RE = re.compile(r"\bGN=([^\s]+)")
_GENE_KV_RE = re.compile(r"\b(?:gene|gene_symbol|symbol)[:=]([^\s;]+)", re.IGNORECASE)
_VERSION_SUFFIX_RE = re.compile(r"^([A-Za-z0-9_-]+)\.\d+$")
_UNIPROT_OS_RE = re.compile(r"\bOS=([^=]+?)(?:\s+(?:OX|GN|PE|SV)=|$)")
_UNIPROT_MNEMONIC_SPECIES = {
    "HUMAN": "homo sapiens", "MOUSE": "mus musculus", "RAT": "rattus norvegicus",
    "DANRE": "danio rerio", "DROME": "drosophila melanogaster", "CAEEL": "caenorhabditis elegans",
    "YEAST": "saccharomyces cerevisiae", "ARATH": "arabidopsis thaliana", "ECOLI": "escherichia coli",
    "CHICK": "gallus gallus", "BOVIN": "bos taurus", "PIG": "sus scrofa", "MACMU": "macaca mulatta",
}


class PbxError(ValueError):
    """Raised when a .pbx file is invalid, truncated, or fails CRC-32 verification."""


def _csc_to_csr_numpy(
    g_data: np.ndarray,
    g_indices: np.ndarray,
    g_indptr: np.ndarray,
    n_rows: int,
    n_cols: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pure-NumPy O(nnz + n_rows + n_cols) CSC -> CSR conversion with sorted column indices per row."""
    nnz = int(g_data.size)
    if nnz == 0:
        return (
            np.empty(0, dtype=g_data.dtype),
            np.empty(0, dtype=np.int32),
            np.zeros(n_rows + 1, dtype=np.int64),
        )
    row_counts = np.bincount(g_indices.astype(np.int64, copy=False), minlength=n_rows)
    indptr = np.empty(n_rows + 1, dtype=np.int64)
    indptr[0] = 0
    np.cumsum(row_counts, out=indptr[1:])
    # Expand column index for each nonzero; since CSC columns are ordered 0..n_cols-1,
    # a stable sort by row index preserves ascending column order within every row!
    col_lens = np.diff(g_indptr)
    cols = np.repeat(np.arange(n_cols, dtype=np.int32), col_lens)
    order = np.argsort(g_indices, kind="stable")
    return g_data[order].copy(), cols[order].copy(), indptr


class _NumpyCsrMatrix:
    """Zero-dependency pure-NumPy CSR matrix returned by `read_counts_csr()` when `scipy` is not installed."""

    __slots__ = ("data", "indices", "indptr", "shape", "dtype")

    def __init__(
        self,
        data: np.ndarray,
        indices: np.ndarray,
        indptr: np.ndarray,
        shape: tuple[int, int],
    ) -> None:
        self.data = np.asarray(data, dtype=np.float32)
        self.indices = np.asarray(indices, dtype=np.int32)
        self.indptr = np.asarray(indptr, dtype=np.int64)
        self.shape = (int(shape[0]), int(shape[1]))
        self.dtype = self.data.dtype

    @property
    def nnz(self) -> int:
        return int(self.data.size)

    def tocsr(self) -> "_NumpyCsrMatrix":
        return self

    def toarray(self) -> np.ndarray:
        out = np.zeros(self.shape, dtype=self.dtype)
        if self.nnz > 0:
            rows = np.repeat(np.arange(self.shape[0], dtype=np.int64), np.diff(self.indptr))
            np.add.at(out, (rows, self.indices), self.data)
        return out

    def todense(self) -> np.ndarray:
        return self.toarray()

    @property
    def T(self) -> "_NumpyCsrMatrix":
        td, ti, tp = _csc_to_csr_numpy(self.data, self.indices, self.indptr, self.shape[1], self.shape[0])
        return _NumpyCsrMatrix(td, ti, tp, (self.shape[1], self.shape[0]))


def _make_csr_matrix(
    data: np.ndarray,
    indices: np.ndarray,
    indptr: np.ndarray,
    shape: tuple[int, int],
) -> Any:
    try:
        from scipy import sparse
    except ImportError:
        return _NumpyCsrMatrix(data, indices, indptr, shape)
    return sparse.csr_matrix((data, indices, indptr), shape=shape)


def is_pbx_source(obj: Any) -> bool:
    """Return True when `obj` is a `.pbx` file path, `.pbx` HTTP(S) URL, or has PBX1 magic."""
    if isinstance(obj, PbxReader):
        return True
    if isinstance(obj, (str, os.PathLike)):
        s = os.fspath(obj)
        low = s.split("?", 1)[0].lower()
        if low.endswith(".pbx"):
            return True
        if not low.startswith(("http://", "https://")) and os.path.isfile(s):
            try:
                with open(s, "rb") as fh:
                    return fh.read(8) == MAGIC
            except OSError:
                return False
    return False


def _has_zstd() -> bool:
    try:
        from compression import zstd as _  # noqa: F401
        return True
    except Exception:
        pass
    try:
        import zstandard as _  # noqa: F401
        return True
    except Exception:
        return False


def _decompress(data: bytes, codec: int, raw_size: int) -> bytes:
    if codec == CODEC_NONE:
        out = bytes(data)
    elif codec == CODEC_DEFLATE:
        if raw_size < 0:
            raise PbxError(f"Negative raw_size {raw_size}")
        try:
            dobj = zlib.decompressobj(-15)
            out = dobj.decompress(data, raw_size + 1)
            if len(out) > raw_size or dobj.unconsumed_tail:
                raise PbxError(f"Deflate stream exceeded declared raw length {raw_size}")
            tail = dobj.flush()
            if tail:
                out += tail
        except zlib.error as exc:
            raise PbxError(f"Corrupt deflate stream: {exc}") from exc
    elif codec == CODEC_ZSTD:
        out = None
        try:
            from compression import zstd as _py_zstd
            out = _py_zstd.decompress(data)
        except Exception:
            pass
        if out is None:
            try:
                import zstandard
            except ImportError as exc:
                raise PbxError(
                    "Reading Zstandard-compressed .pbx cell chunks directly requires `zstandard` "
                    "(or Python 3.14 `compression.zstd`); install `zstandard` or use `read_counts_csr()` "
                    "which falls back automatically to deflate-raw gene shards."
                ) from exc
            out = zstandard.ZstdDecompressor().decompress(data, max_output_size=raw_size)
    else:
        raise PbxError(f"Unsupported .pbx codec {codec}")
    if len(out) != raw_size:
        raise PbxError(f"Unpacked block length {len(out)} != directory size {raw_size}")
    return out


def _unshuffle(buf: np.ndarray, dtype: np.dtype) -> np.ndarray:
    w = dtype.itemsize
    if w == 1:
        return buf.view(dtype)
    n = buf.size // w
    if w == 2:
        return buf[:n].astype(np.uint16).__ior__(buf[n:].astype(np.uint16) << np.uint16(8)).view(dtype)
    return np.ascontiguousarray(buf.reshape(w, n).T).reshape(-1).view(dtype)


def _validate_shape(shape: Any, name: str) -> tuple[int, ...]:
    if not isinstance(shape, (list, tuple)) or len(shape) == 0:
        raise PbxError(f"{name}: invalid shape {shape!r}")
    dims: list[int] = []
    for d in shape:
        di = int(d)
        if di < 0 or di > _MAX_PBX_DIM:
            raise PbxError(f"{name}: out-of-range dimension {di} in shape {shape!r}")
        dims.append(di)
    return tuple(dims)


def _decode_array(raw: bytes, spec: dict[str, Any]) -> Any:
    name = str(spec.get("name", "<array>"))
    at, size = int(spec["at"]), int(spec["bytes"])
    if at < 0 or size < 0 or at + size > len(raw):
        raise PbxError(f"{name}: byte slice [{at}:{at + size}] out of bounds for raw length {len(raw)}")
    dims = _validate_shape(spec["shape"], name)
    n_elems = math.prod(dims)
    if spec["dtype"] == "utf8":
        if len(dims) != 1:
            raise PbxError(f"{name}: utf8 array must be 1D, got shape {dims!r}")
        n = dims[0]
        out = raw[at : at + size].decode("utf-8").split("\n") if n else []
        if len(out) != n:
            raise PbxError(f"{name}: decoded {len(out)} strings, expected {n}")
        return out
    if spec["dtype"] not in DTYPES:
        raise PbxError(f"{name}: unsupported dtype {spec['dtype']!r}")
    dt = np.dtype(DTYPES[spec["dtype"]])
    expected_bytes = n_elems * int(dt.itemsize)
    if expected_bytes != size:
        raise PbxError(
            f"{name}: shape {dims!r} * itemsize {dt.itemsize} = {expected_bytes} bytes != declared {size}"
        )
    buf = np.frombuffer(raw, np.uint8, size, at)
    arr = _unshuffle(buf, dt) if spec.get("filter") == "shuffle" else buf.view(dt)
    return arr.reshape(dims).copy()


def _decode_shard(
    raw: bytes, rows: int, nnz: int, width: int, lut: np.ndarray, minor_dim: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if rows < 0 or nnz < 0 or minor_dim < 0 or rows > _MAX_PBX_DIM or minor_dim > _MAX_PBX_DIM:
        raise PbxError(f"Invalid PBX shard geometry: rows={rows}, nnz={nnz}, minor_dim={minor_dim}")
    if width not in (2, 4):
        raise PbxError(f"Unsupported PBX shard index_width {width}")
    b = np.frombuffer(raw, np.uint8)
    p = 4 * rows
    q = p + width * nnz
    if p > b.size or q > b.size or q + nnz > b.size:
        raise PbxError(f"Truncated PBX shard: need >= {q + nnz} bytes, got {b.size}")
    sizes = _unshuffle(b[:p], np.dtype("<u4"))
    total_sz = int(np.sum(sizes, dtype=np.int64))
    if total_sz != nnz:
        raise PbxError(f"PBX shard row-size sum {total_sz} != declared nnz {nnz}")
    dt = np.dtype("<u2") if width == 2 else np.dtype("<u4")
    gaps = _unshuffle(b[p:q], dt)
    # PBX1 v1 stores unsigned modular deltas across rows (wrapping mod 2^(8*width));
    # decode in unsigned `dt` per spec, then validate every decoded index in int64 against [0, minor_dim).
    index_u = np.cumsum(gaps, dtype=dt) if nnz > 0 else np.empty(0, dtype=dt)
    index64 = index_u.astype(np.int64)
    if nnz > 0:
        if minor_dim == 0 or int(index64.min()) < 0 or int(index64.max()) >= minor_dim:
            raise PbxError(
                f"PBX shard contains out-of-range index [{int(index64.min())}, {int(index64.max())}] for dim={minor_dim}"
            )
    codes = b[q : q + nnz]
    values = lut[codes].copy()
    esc_mask = codes == ESCAPE
    n_esc = int(np.count_nonzero(esc_mask))
    rem = b.size - (q + nnz)
    if rem != 4 * n_esc:
        raise PbxError(f"PBX shard escape payload length {rem} != expected {4 * n_esc}")
    if n_esc > 0:
        values[esc_mask] = _unshuffle(b[q + nnz :], np.dtype("<f4"))
    return sizes, index64.astype(np.int32), values


def _is_held_back_block(block: dict[str, Any]) -> bool:
    name = str(block.get("name", ""))
    bare = name[5:] if name.startswith("cell/") else name
    src = str(block.get("source", ""))
    return (
        name.startswith(_HELD_BACK_PREFIXES)
        or bare.startswith(_HELD_BACK_PREFIXES)
        or src.startswith(_HELD_BACK_PREFIXES)
        or bare == "rheon"
        or src == "rheon"
    )


def _validate_csr_arrays(
    indptr: np.ndarray, indices: np.ndarray, data: np.ndarray, major_dim: int, minor_dim: int, label: str
) -> None:
    if major_dim < 0 or minor_dim < 0 or major_dim > _MAX_PBX_DIM or minor_dim > _MAX_PBX_DIM:
        raise PbxError(f"{label}: invalid matrix shape ({major_dim}, {minor_dim})")
    if indptr.dtype != np.int64 or indptr.shape != (major_dim + 1,):
        raise PbxError(f"{label}: invalid indptr shape {indptr.shape} for major_dim={major_dim}")
    if int(indptr[0]) != 0:
        raise PbxError(f"{label}: indptr[0]={int(indptr[0])} != 0")
    if major_dim > 0 and bool(np.any(indptr[1:] < indptr[:-1])):
        raise PbxError(f"{label}: non-monotone indptr")
    nnz = int(indptr[-1])
    if nnz != int(indices.size) or nnz != int(data.size):
        raise PbxError(f"{label}: indptr[-1]={nnz} != len(indices)={indices.size} / len(data)={data.size}")
    if nnz > 0:
        idx64 = indices.astype(np.int64, copy=False)
        if minor_dim == 0 or int(idx64.min()) < 0 or int(idx64.max()) >= minor_dim:
            raise PbxError(f"{label}: indices out of bounds [0, {minor_dim})")


class _FileSource:
    def __init__(self, path: str | os.PathLike[str]):
        self.path = os.fspath(path)
        self._fh = open(self.path, "rb")

    def read(self, offset: int, length: int) -> bytes:
        self._fh.seek(offset)
        return self._fh.read(length)

    def close(self) -> None:
        if not self._fh.closed:
            self._fh.close()


class _HttpRangeSource:
    def __init__(self, url: str, timeout: float = 60.0):
        self.url = url
        self.timeout = timeout

    def read(self, offset: int, length: int) -> bytes:
        if length <= 0:
            return b""
        req = urllib.request.Request(
            self.url,
            headers={"Range": f"bytes={offset}-{offset + length - 1}"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return resp.read()

    def close(self) -> None:
        pass


class PbxReader:
    """Zero-dependency reader for PBX v1 (.pbx) files and HTTP(S) Range URLs."""

    def __init__(self, source: str | os.PathLike[str]):
        s = os.fspath(source)
        self.path = s
        self._source = _HttpRangeSource(s) if s.startswith(("http://", "https://")) else _FileSource(s)
        try:
            self._front = self._source.read(0, FRONT_READ)
            if len(self._front) < HEADER_LENGTH or self._front[:8] != MAGIC:
                raise PbxError(f"Not a PBX v1 file: {s}")
            h = HEADER.unpack(self._front[:HEADER_LENGTH])
            if (zlib.crc32(self._front[: HEADER_LENGTH - 4]) & 0xFFFFFFFF) != h[13]:
                raise PbxError("PBX header CRC-32 mismatch")
            self.version, self.flags, self.n_cells, self.n_genes = int(h[1]), int(h[3]), int(h[4]), int(h[5])
            if self.version != VERSION:
                raise PbxError(f"Unsupported PBX version {self.version} (expected {VERSION})")
            if (
                self.n_cells < 0 or self.n_genes < 0
                or self.n_cells > _MAX_PBX_DIM or self.n_genes > _MAX_PBX_DIM
            ):
                raise PbxError(
                    f"Hostile or out-of-range PBX header dimensions: n_cells={self.n_cells}, n_genes={self.n_genes}"
                )
            dir_offset, dir_length, dir_raw, dir_crc = int(h[6]), int(h[7]), int(h[8]), int(h[9])
            self.data_offset, self.file_length, self.front_length = int(h[10]), int(h[11]), int(h[12])
            if dir_offset < HEADER_LENGTH or dir_length < 0 or dir_raw < 0 or self.data_offset < HEADER_LENGTH:
                raise PbxError("Invalid PBX header offsets or sizes")
            packed = self._fetch(dir_offset, dir_length)
            if (zlib.crc32(packed) & 0xFFFFFFFF) != dir_crc:
                raise PbxError("PBX directory CRC-32 mismatch")
            self.directory: dict[str, Any] = json.loads(_decompress(packed, CODEC_DEFLATE, dir_raw))
            self.meta: dict[str, Any] = dict(self.directory.get("meta", {}))
            self.meta.pop("flow", None)
            self.meta.pop("rheon", None)
            if isinstance(self.meta.get("tools"), dict):
                tools_clean = dict(self.meta["tools"])
                tools_clean.pop("rheon", None)
                self.meta["tools"] = tools_clean
            for _mk in list(self.meta.keys()):
                if str(_mk).startswith(_HELD_BACK_PREFIXES):
                    self.meta.pop(_mk, None)
            self.blocks: dict[str, dict[str, Any]] = {
                b["name"]: b
                for b in self.directory.get("blocks", [])
                if not _is_held_back_block(b)
            }
            self._lut = np.zeros(256, np.float32)
            c = self.directory.get("counts")
            if c:
                try:
                    raw_dict = base64.b64decode(c["dictionary"])
                except Exception as exc:
                    raise PbxError(f"Invalid counts.dictionary base64: {exc}") from exc
                if (len(raw_dict) % 4) != 0 or (len(raw_dict) // 4) > 256:
                    raise PbxError(f"Invalid counts.dictionary length {len(raw_dict)} bytes (expected <= 1024, multiple of 4)")
                d = np.frombuffer(raw_dict, "<f4")
                self._lut[: d.size] = d
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        self._source.close()

    def __enter__(self) -> "PbxReader":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def _fetch(self, offset: int, size: int) -> bytes:
        if offset < 0 or size < 0:
            raise PbxError(f"Invalid PBX read range: offset={offset}, size={size}")
        if offset + size <= len(self._front):
            return self._front[offset : offset + size]
        out = self._source.read(offset, size)
        if len(out) != size:
            raise PbxError(f"Truncated PBX read at {offset}: wanted {size} bytes, got {len(out)}")
        return out

    def _read_block(self, name: str) -> dict[str, Any]:
        b = self.blocks[name]
        packed = self._fetch(self.data_offset + int(b["offset"]), int(b["size"]))
        if (zlib.crc32(packed) & 0xFFFFFFFF) != int(b["crc"]):
            raise PbxError(f"CRC-32 mismatch on block {name!r}")
        raw = _decompress(packed, int(b["codec"]), int(b["raw"]))
        return {a["name"]: _decode_array(raw, a) for a in b["arrays"]}

    @property
    def cell_columns(self) -> list[str]:
        return [n[5:] for n in self.blocks if n.startswith("cell/")]

    def gene_names(self) -> list[str]:
        if "gene/name" in self.blocks:
            return list(next(iter(self._read_block("gene/name").values())))
        return [f"gene_{i}" for i in range(self.n_genes)]

    def gene_ids(self) -> list[str]:
        if "gene/id" in self.blocks:
            return list(next(iter(self._read_block("gene/id").values())))
        return self.gene_names()

    def detected(self) -> np.ndarray | None:
        if "gene/detected" in self.blocks:
            return np.asarray(next(iter(self._read_block("gene/detected").values())), dtype=np.uint32)
        cs = self.cluster_sums()
        if cs is not None and "detected" in cs:
            return np.asarray(cs["detected"], dtype=np.uint64).sum(axis=1).astype(np.uint32)
        return None

    def markers(self) -> dict[str, Any] | None:
        return self._read_block("markers") if "markers" in self.blocks else None

    def cluster_sums(self) -> dict[str, Any] | None:
        return self._read_block("cluster_sums") if "cluster_sums" in self.blocks else None

    def cluster_categories(self) -> list[str] | None:
        b = self.blocks.get("cell/cluster")
        if b is not None and "categories" in b:
            return [str(c) for c in b["categories"]]
        return None

    def barcodes(self) -> list[str]:
        if "cell/barcode" in self.blocks:
            return list(next(iter(self._read_block("cell/barcode").values())))
        return [str(i) for i in range(self.n_cells)]

    def xy(self) -> np.ndarray | None:
        return next(iter(self._read_block("cell/xy").values())) if "cell/xy" in self.blocks else None

    def spatial(self) -> np.ndarray | None:
        return next(iter(self._read_block("cell/spatial").values())) if "cell/spatial" in self.blocks else None

    def latent(self) -> np.ndarray | None:
        return next(iter(self._read_block("latent").values())) if "latent" in self.blocks else None

    def cell_column(self, name: str) -> Any:
        b = self.blocks[f"cell/{name}"]
        arr = next(iter(self._read_block(b["name"]).values()))
        if "categories" in b:
            cats = np.asarray(b["categories"], dtype=object)
            return cats[arr]
        return arr

    def iter_cell_chunks(self) -> Iterator[tuple[int, int, np.ndarray, np.ndarray, np.ndarray]]:
        """Yield `(row_start, row_end, indptr, indices, data)` CSR chunks over cells."""
        c = self.directory.get("counts")
        if not c or "cells" not in c:
            return
        t = c["cells"]
        starts = t["start"]
        width = int(t["index_width"])
        codec = int(t["codec"])
        if len(starts) < 2 or int(starts[0]) != 0 or int(starts[-1]) != self.n_cells:
            raise PbxError(f"Invalid cell chunk starts {starts!r} for n_cells={self.n_cells}")
        for i in range(len(starts) - 1):
            a, b = int(starts[i]), int(starts[i + 1])
            if a < 0 or b < a or b > self.n_cells:
                raise PbxError(f"Invalid cell chunk range [{a}, {b}) for n_cells={self.n_cells}")
            packed = self._fetch(self.data_offset + int(t["offset"][i]), int(t["size"][i]))
            if (zlib.crc32(packed) & 0xFFFFFFFF) != int(t["crc"][i]):
                raise PbxError(f"CRC-32 mismatch on cell chunk {i}")
            raw = _decompress(packed, codec, int(t["raw"][i]))
            sizes, idx, vals = _decode_shard(raw, b - a, int(t["values"][i]), width, self._lut, self.n_genes)
            indptr = np.empty(b - a + 1, dtype=np.int64)
            indptr[0] = 0
            np.cumsum(sizes, dtype=np.int64, out=indptr[1:])
            _validate_csr_arrays(indptr, idx, vals, b - a, self.n_genes, f"cell chunk {i}")
            yield a, b, indptr, idx, vals

    def iter_gene_shards(self) -> Iterator[tuple[int, int, np.ndarray, np.ndarray, np.ndarray]]:
        """Yield `(gene_start, gene_end, indptr, cell_indices, data)` CSC shards over genes."""
        c = self.directory.get("counts")
        if not c or "genes" not in c:
            return
        t = c["genes"]
        starts = t["start"]
        width = int(t["index_width"])
        codec = int(t["codec"])
        if len(starts) < 2 or int(starts[0]) != 0 or int(starts[-1]) != self.n_genes:
            raise PbxError(f"Invalid gene shard starts {starts!r} for n_genes={self.n_genes}")
        for i in range(len(starts) - 1):
            a, b = int(starts[i]), int(starts[i + 1])
            if a < 0 or b < a or b > self.n_genes:
                raise PbxError(f"Invalid gene shard range [{a}, {b}) for n_genes={self.n_genes}")
            packed = self._fetch(self.data_offset + int(t["offset"][i]), int(t["size"][i]))
            if (zlib.crc32(packed) & 0xFFFFFFFF) != int(t["crc"][i]):
                raise PbxError(f"CRC-32 mismatch on gene shard {i}")
            raw = _decompress(packed, codec, int(t["raw"][i]))
            sizes, idx, vals = _decode_shard(raw, b - a, int(t["values"][i]), width, self._lut, self.n_cells)
            indptr = np.empty(b - a + 1, dtype=np.int64)
            indptr[0] = 0
            np.cumsum(sizes, dtype=np.int64, out=indptr[1:])
            _validate_csr_arrays(indptr, idx, vals, b - a, self.n_cells, f"gene shard {i}")
            yield a, b, indptr, idx, vals

    def read_counts_csr(self, *, force_gene_fallback: bool = False):
        """Return full `(n_cells, n_genes)` float32 CSR matrix (`scipy.sparse.csr_matrix` if `scipy` is installed, else pure-NumPy CSR)."""
        c = self.directory.get("counts")
        if not c:
            return _make_csr_matrix(
                np.empty(0, dtype=np.float32),
                np.empty(0, dtype=np.int32),
                np.zeros(self.n_cells + 1, dtype=np.int64),
                (self.n_cells, self.n_genes),
            )

        t_cells = c.get("cells")
        can_use_cells = (
            not force_gene_fallback
            and t_cells is not None
            and (int(t_cells["codec"]) != CODEC_ZSTD or _has_zstd())
        )
        max_possible_nnz = self.n_cells * self.n_genes
        if can_use_cells:
            vals_list = [int(v) for v in t_cells["values"]]
            if any(v < 0 for v in vals_list):
                raise PbxError("Negative cell-chunk value count in PBX directory")
            total_nnz = sum(vals_list)
            if total_nnz > max_possible_nnz:
                raise PbxError(f"Declared cell total_nnz {total_nnz} exceeds n_cells*n_genes ({max_possible_nnz})")
            # Decode & CRC-verify chunks before allocating the combined array (blocks hostile values=[10**12] DoS!)
            chunks = list(self.iter_cell_chunks())
            actual_nnz = sum(int(sv.size) for _, _, _, _, sv in chunks)
            if actual_nnz != total_nnz:
                raise PbxError(f"Decoded cell nnz {actual_nnz} != declared total_nnz {total_nnz}")
            indptr = np.empty(self.n_cells + 1, dtype=np.int64)
            indptr[0] = 0
            indices = np.empty(actual_nnz, dtype=np.int32)
            data = np.empty(actual_nnz, dtype=np.float32)
            pos = 0
            for a, b, sub_ptr, sub_idx, sub_val in chunks:
                nnz = sub_val.size
                indptr[a + 1 : b + 1] = pos + sub_ptr[1:]
                indices[pos : pos + nnz] = sub_idx
                data[pos : pos + nnz] = sub_val
                pos += nnz
            _validate_csr_arrays(indptr, indices, data, self.n_cells, self.n_genes, "counts CSR")
            return _make_csr_matrix(data, indices, indptr, (self.n_cells, self.n_genes))

        t_genes = c["genes"]
        vals_list = [int(v) for v in t_genes["values"]]
        if any(v < 0 for v in vals_list):
            raise PbxError("Negative gene-shard value count in PBX directory")
        total_nnz = sum(vals_list)
        if total_nnz > max_possible_nnz:
            raise PbxError(f"Declared gene total_nnz {total_nnz} exceeds n_cells*n_genes ({max_possible_nnz})")
        shards = list(self.iter_gene_shards())
        actual_nnz = sum(int(sv.size) for _, _, _, _, sv in shards)
        if actual_nnz != total_nnz:
            raise PbxError(f"Decoded gene nnz {actual_nnz} != declared total_nnz {total_nnz}")
        g_indptr = np.empty(self.n_genes + 1, dtype=np.int64)
        g_indptr[0] = 0
        g_indices = np.empty(actual_nnz, dtype=np.int32)
        g_data = np.empty(actual_nnz, dtype=np.float32)
        pos = 0
        for a, b, sub_ptr, sub_idx, sub_val in shards:
            nnz = sub_val.size
            g_indptr[a + 1 : b + 1] = pos + sub_ptr[1:]
            g_indices[pos : pos + nnz] = sub_idx
            g_data[pos : pos + nnz] = sub_val
            pos += nnz
        _validate_csr_arrays(g_indptr, g_indices, g_data, self.n_genes, self.n_cells, "counts CSC")
        try:
            from scipy import sparse
        except ImportError:
            c_data, c_indices, c_indptr = _csc_to_csr_numpy(
                g_data, g_indices, g_indptr, self.n_cells, self.n_genes,
            )
            return _NumpyCsrMatrix(c_data, c_indices, c_indptr, (self.n_cells, self.n_genes))
        return sparse.csc_matrix((g_data, g_indices, g_indptr), shape=(self.n_cells, self.n_genes)).tocsr()

    def to_dict(self, *, load_counts: bool = True) -> dict[str, Any]:
        """Return a plain dict `{X, obs, var, obsm, uns}` usable without `anndata` or `pandas`."""
        obs: dict[str, Any] = {}
        obsm: dict[str, np.ndarray] = {}
        for col in self.cell_columns:
            if col == "barcode":
                continue
            b = self.blocks[f"cell/{col}"]
            arr = next(iter(self._read_block(b["name"]).values()))
            if "categories" in b:
                obs[col] = np.asarray(b["categories"], dtype=object)[arr]
            elif isinstance(arr, np.ndarray) and arr.ndim > 1:
                obsm["spatial" if col == "spatial" else f"X_{col}"] = arr
            else:
                obs[col] = arr
        lat = self.latent()
        if lat is not None:
            obsm["X_latent"] = lat
        var: dict[str, Any] = {"gene_name": self.gene_names(), "gene_id": self.gene_ids()}
        det = self.detected()
        if det is not None:
            var["detected"] = det
        if "gene/svg" in self.blocks:
            svg = self._read_block("gene/svg")
            var["svg_qval"] = svg["qval"]
            var["svg_category"] = svg["category"]
        return {
            "X": self.read_counts_csr() if load_counts else None,
            "barcodes": self.barcodes(),
            "obs": obs,
            "var": var,
            "obsm": obsm,
            "uns": {"pbx": dict(self.meta)},
            "shape": (self.n_cells, self.n_genes),
        }

    def to_anndata(self, *, load_counts: bool = True):
        """Materialize as an `anndata.AnnData` matching `panbiota_atlas.PbxFile.to_anndata()`."""
        import anndata as ad
        import pandas as pd

        obs: dict[str, Any] = {}
        obsm: dict[str, np.ndarray] = {}
        for col in self.cell_columns:
            if col == "barcode":
                continue
            b = self.blocks[f"cell/{col}"]
            arr = next(iter(self._read_block(b["name"]).values()))
            if "categories" in b:
                obs[col] = pd.Categorical.from_codes(arr, b["categories"])
            elif isinstance(arr, np.ndarray) and arr.ndim > 1:
                obsm["spatial" if col == "spatial" else f"X_{col}"] = arr
            else:
                obs[col] = arr
        lat = self.latent()
        if lat is not None:
            obsm["X_latent"] = lat
        X = self.read_counts_csr() if load_counts else None
        a = ad.AnnData(
            X=X,
            obs=pd.DataFrame(obs, index=pd.Index(self.barcodes(), name="barcode")),
            var=pd.DataFrame({"gene_name": self.gene_names()}, index=pd.Index(self.gene_ids(), name="gene_id")),
            obsm=obsm,
        )
        if "gene/svg" in self.blocks:
            svg = self._read_block("gene/svg")
            a.var["svg_qval"] = svg["qval"]
            a.var["svg_category"] = pd.Categorical(svg["category"])
        a.uns["pbx"] = {k: v for k, v in self.meta.items() if isinstance(v, (str, int, float))}
        return a


def read_pbx(source: str | os.PathLike[str], *, as_anndata: bool = False, load_counts: bool = True) -> Any:
    """Open a `.pbx` file or URL and return an `AnnData` (`as_anndata=True`) or plain dict.

    Delegates to `panbiota_atlas.PbxFile` if installed for `as_anndata=True`,
    else uses the zero-dependency `PbxReader`.
    """
    if as_anndata and load_counts:
        try:
            from panbiota_atlas import PbxFile  # type: ignore[import-not-found]
            with PbxFile(os.fspath(source)) as pf:
                return pf.to_anndata()
        except ImportError:
            pass
    with PbxReader(source) as r:
        return r.to_anndata(load_counts=load_counts) if as_anndata else r.to_dict(load_counts=load_counts)


# ---------------------------------------------------------------------------
# PARALLAX homology query-ID extraction & reference FASTA / .pxdb filtering
# ---------------------------------------------------------------------------

def _resolve_cluster_index(cluster: int | str, n_clusters: int, categories: list[str] | None) -> int:
    if isinstance(cluster, int) or (isinstance(cluster, str) and cluster.isdigit()):
        idx = int(cluster)
        if idx < 0 or idx >= n_clusters:
            raise PbxError(f"Cluster index {idx} out of range [0, {n_clusters})")
        return idx
    if categories is not None:
        for i, cat in enumerate(categories):
            if cat == cluster:
                return i
        low = str(cluster).lower()
        for i, cat in enumerate(categories):
            if cat.lower() == low:
                return i
    raise PbxError(f"Cluster {cluster!r} not found (available: {categories or list(range(n_clusters))})")


def _expand_lookup_tokens(raw_id: str) -> list[str]:
    """Expand an identifier or FASTA header token into canonical lookup keys."""
    tok = raw_id.strip()
    if not tok:
        return []
    out = [tok, tok.upper()]
    m = _VERSION_SUFFIX_RE.match(tok)
    if m:
        base = m.group(1)
        out.extend((base, base.upper()))
    # Isoform suffix (e.g. P49588-2 -> P49588)
    if "-" in tok:
        head, tail = tok.rsplit("-", 1)
        if tail.isdigit() and len(head) >= 4:
            out.extend((head, head.upper()))
    return out


def _header_candidate_keys(header_line: str) -> list[str]:
    """Extract candidate protein/gene identifier keys from a FASTA header line (without leading '>')."""
    hdr = header_line.strip()
    if not hdr:
        return []
    parts = hdr.split(None, 1)
    first = parts[0]
    desc = parts[1] if len(parts) > 1 else ""
    keys: list[str] = []
    keys.extend(_expand_lookup_tokens(first))
    # UniProt pipe format: sp|P49588|SYAC_HUMAN or tr|A8K2U0|...
    if "|" in first:
        segs = [s for s in first.split("|") if s]
        for seg in segs:
            if seg not in ("sp", "tr", "ref", "gb", "emb", "dbj", "lcl"):
                keys.extend(_expand_lookup_tokens(seg))
                if "_" in seg:
                    keys.extend(_expand_lookup_tokens(seg.split("_", 1)[0]))
    if ":" in first:
        keys.extend(_expand_lookup_tokens(first.split(":", 1)[1]))
    if desc:
        m_gn = _GN_RE.search(desc)
        if m_gn:
            keys.extend(_expand_lookup_tokens(m_gn.group(1)))
        for m_kv in _GENE_KV_RE.finditer(desc):
            keys.extend(_expand_lookup_tokens(m_kv.group(1)))
    return keys


def load_pbx_query_ids(
    source: str | os.PathLike[str],
    *,
    selection: str = "auto",
    cluster: int | str | None = None,
    top_k: int | None = None,
    min_cells: int = 1,
    id_field: str = "both",
) -> dict[str, Any]:
    """Extract expressed or cluster-marker protein/gene IDs from a `.pbx` file or URL.

    Parameters
    ----------
    source : str | PathLike
        Local `.pbx` path or HTTP(S) Range URL.
    selection : {"auto", "markers", "expressed", "all"}
        - ``"auto"``: uses the ``markers`` block when present (ranked by descending
          Welch score, deduplicated across clusters); falls back to expressed/detected
          features (ranked by descending ``cluster_sums`` or ``gene/detected``) when
          ``markers`` is absent (e.g., single-cell proteomics).
        - ``"markers"``: requires the ``markers`` block.
        - ``"expressed"``: selects genes/proteins detected in at least ``min_cells`` cells
          (within ``cluster`` when specified, else across the dataset).
        - ``"all"``: selects all genes/proteins in file order.
    cluster : int | str | None
        Optional cluster index or category name (from ``cell/cluster``) to restrict
        marker or expression ranking.
    top_k : int | None
        Optional maximum number of selected genes/proteins to return.
    min_cells : int
        Minimum detected cell count for ``"expressed"`` selection (default 1).
    id_field : {"both", "id", "name"}
        Which gene block(s) contribute to ``lookup_keys`` for FASTA/``.pxdb`` matching.
    """
    if selection not in ("auto", "markers", "expressed", "all"):
        raise ValueError(f"Unknown selection {selection!r}; expected one of 'auto', 'markers', 'expressed', 'all'")
    if id_field not in ("both", "id", "name"):
        raise ValueError(f"Unknown id_field {id_field!r}; expected one of 'both', 'id', 'name'")
    if top_k is not None and top_k <= 0:
        raise ValueError("top_k must be positive")

    with PbxReader(source) as r:
        names = r.gene_names()
        ids = r.gene_ids()
        n_genes = r.n_genes
        cats = r.cluster_categories()
        mk = r.markers()
        cs = r.cluster_sums()
        det = r.detected()
        meta = dict(r.meta)
        n_cells = r.n_cells

        resolved = selection
        if resolved == "auto":
            resolved = "markers" if (mk is not None and "gene" in mk) else "expressed"

        selected_idx: list[int] = []
        if resolved == "markers":
            if mk is None or "gene" not in mk:
                raise PbxError(f"PBX file {r.path!r} has no 'markers' block (modality={meta.get('modality', 'unknown')!r}); use selection='expressed' or 'auto'.")
            g_arr = np.asarray(mk["gene"], dtype=np.int64)
            s_arr = np.asarray(mk.get("score", np.zeros_like(g_arr, dtype=np.float32)), dtype=np.float64)
            n_cl = int(g_arr.shape[0])
            if cluster is not None:
                ci = _resolve_cluster_index(cluster, n_cl, cats)
                cl_rows = [ci]
            else:
                cl_rows = list(range(n_cl))
            pairs: list[tuple[float, int]] = []
            for ci in cl_rows:
                for col in range(g_arr.shape[1]):
                    gi = int(g_arr[ci, col])
                    if 0 <= gi < n_genes:
                        sc = float(s_arr[ci, col]) if s_arr.ndim == 2 else 0.0
                        if not np.isfinite(sc):
                            sc = 0.0
                        pairs.append((sc, gi))
            # Rank by descending Welch score, deterministic tie-break by gene index
            pairs.sort(key=lambda x: (-x[0], x[1]))
            seen: set[int] = set()
            for _, gi in pairs:
                if gi not in seen:
                    seen.add(gi)
                    selected_idx.append(gi)
        elif resolved == "expressed":
            if cluster is not None:
                if cs is None or "detected" not in cs:
                    raise PbxError(f"PBX file {r.path!r} has no 'cluster_sums' block for cluster-filtered expression.")
                det_c = np.asarray(cs["detected"], dtype=np.int64)
                n_cl = int(det_c.shape[1])
                ci = _resolve_cluster_index(cluster, n_cl, cats)
                c_det = det_c[:, ci]
                c_sum = np.asarray(cs["sum"], dtype=np.float64)[:, ci] if "sum" in cs else c_det.astype(np.float64)
                keep = np.flatnonzero(c_det >= int(min_cells))
                order = np.lexsort((keep, -c_sum[keep], -c_det[keep]))
                selected_idx = [int(keep[i]) for i in order]
            else:
                if det is None:
                    # Fallback: compute per-gene detected cells via deflate-raw gene shards (zero zstd required)
                    det = np.zeros(n_genes, dtype=np.uint32)
                    for a, b, indptr, _, vals in r.iter_gene_shards():
                        for g_off in range(b - a):
                            sl = vals[indptr[g_off] : indptr[g_off + 1]]
                            det[a + g_off] = int(np.count_nonzero(sl > 0.5))
                keep = np.flatnonzero(det >= int(min_cells))
                if cs is not None and "sum" in cs:
                    tot_sum = np.asarray(cs["sum"], dtype=np.float64).sum(axis=1)
                    order = np.lexsort((keep, -tot_sum[keep], -det[keep].astype(np.int64)))
                else:
                    order = np.lexsort((keep, -det[keep].astype(np.int64)))
                selected_idx = [int(keep[i]) for i in order]
        else:  # "all"
            selected_idx = list(range(n_genes))

        if top_k is not None:
            selected_idx = selected_idx[: int(top_k)]

        sel_ids = [ids[i] for i in selected_idx]
        sel_names = [names[i] for i in selected_idx]
        lookup: set[str] = set()
        for gid, gnm in zip(sel_ids, sel_names):
            if id_field in ("both", "id"):
                lookup.update(_expand_lookup_tokens(gid))
            if id_field in ("both", "name"):
                lookup.update(_expand_lookup_tokens(gnm))

        return {
            "source": r.path,
            "n_cells": n_cells,
            "n_genes": n_genes,
            "modality": str(meta.get("modality", meta.get("assay", "unknown"))),
            "species": str(meta.get("species", meta.get("species_name", ""))),
            "selection": resolved,
            "cluster": cluster,
            "ids": sel_ids,
            "names": sel_names,
            "lookup_keys": lookup,
            "indices": np.asarray(selected_idx, dtype=np.uint32),
            "meta": meta,
        }


def _open_text(path: str | os.PathLike[str]):
    p = os.fspath(path)
    return gzip.open(p, "rt", encoding="utf-8", errors="replace") if p.endswith(".gz") else open(p, "r", encoding="utf-8", errors="replace")


def select_fasta_from_pbx(
    pbx_source: str | os.PathLike[str],
    reference_fasta: str | os.PathLike[str],
    out_fasta: str | os.PathLike[str],
    *,
    selection: str = "auto",
    cluster: int | str | None = None,
    top_k: int | None = None,
    min_cells: int = 1,
    id_field: str = "both",
) -> dict[str, Any]:
    """Stream a reference FASTA (plain or `.gz`) and write records matching `.pbx` query IDs."""
    info = load_pbx_query_ids(
        pbx_source, selection=selection, cluster=cluster, top_k=top_k, min_cells=min_cells, id_field=id_field,
    )
    lookup = info["lookup_keys"]
    out_p = Path(out_fasta)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    n_scanned = 0
    matched_ids: list[str] = []
    pbx_sp_raw = str(info.get("species") or "").strip()
    pbx_sp_norm = re.sub(r"[_-]+", " ", pbx_sp_raw).lower().strip()
    pbx_sp_toks = pbx_sp_norm.split()[:2]
    sp_counts: dict[str, int] = {}

    with _open_text(reference_fasta) as fin, out_p.open("w", encoding="utf-8") as fout:
        keep_cur = False
        for line in fin:
            if line.startswith(">"):
                n_scanned += 1
                hdr = line[1:].strip()
                keys = _header_candidate_keys(hdr)
                keep_cur = any(k in lookup for k in keys)
                if keep_cur:
                    first_tok = hdr.split(None, 1)[0]
                    matched_ids.append(first_tok)
                    fout.write(line)
                    if pbx_sp_toks:
                        m_os = _UNIPROT_OS_RE.search(hdr)
                        det_sp = " ".join(m_os.group(1).strip().lower().split()[:2]) if m_os else None
                        if not det_sp and "_" in first_tok:
                            det_sp = _UNIPROT_MNEMONIC_SPECIES.get(first_tok.rsplit("_", 1)[-1].upper())
                        if det_sp:
                            sp_counts[det_sp] = sp_counts.get(det_sp, 0) + 1
            elif keep_cur:
                fout.write(line)

    if pbx_sp_toks and sp_counts:
        n_sp = sum(sp_counts.values())
        pbx_two = " ".join(pbx_sp_toks)
        top_sp, top_n = max(sp_counts.items(), key=lambda kv: kv[1])
        if top_sp != pbx_two and top_n > n_sp / 2.0:
            print(
                f"[PARALLAX] Warning: .pbx declares species '{pbx_sp_raw}', but {top_n}/{n_sp} matched "
                f"FASTA headers appear to be '{top_sp}'; pass a species-matched reference FASTA if unintended.",
                file=sys.stderr,
            )

    return {
        "pbx_source": info["source"],
        "reference_fasta": os.fspath(reference_fasta),
        "out_fasta": str(out_p),
        "selection": info["selection"],
        "modality": info["modality"],
        "species": info["species"],
        "n_pbx_selected": len(info["ids"]),
        "n_scanned": n_scanned,
        "n_matched": len(matched_ids),
        "matched_ids": matched_ids,
    }


def select_pxdb_from_pbx(
    pbx_source: str | os.PathLike[str],
    db_dir: str | os.PathLike[str],
    out_fasta: str | os.PathLike[str],
    *,
    selection: str = "auto",
    cluster: int | str | None = None,
    top_k: int | None = None,
    min_cells: int = 1,
    id_field: str = "both",
) -> dict[str, Any]:
    """Extract protein sequences matching `.pbx` query IDs directly from a PARALLAX `.pxdb` index."""
    info = load_pbx_query_ids(
        pbx_source, selection=selection, cluster=cluster, top_k=top_k, min_cells=min_cells, id_field=id_field,
    )
    lookup = info["lookup_keys"]
    db_p = Path(db_dir)
    mf_p = db_p / "manifest.json"
    if not mf_p.is_file():
        raise PbxError(f"Not a valid PARALLAX .pxdb directory (missing manifest.json): {db_p}")
    manifest = json.loads(mf_p.read_text())
    n_blocks = int(manifest.get("n_blocks", 0))
    out_p = Path(out_fasta)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    n_scanned = 0
    matched_ids: list[str] = []
    lut = np.frombuffer(_AA_DECODE.encode("ascii"), dtype=np.uint8)

    with out_p.open("w", encoding="utf-8") as fout:
        for bi in range(n_blocks):
            bdir = db_p / "blocks" / f"b{bi:04d}"
            names_p = bdir / "names.txt"
            if not names_p.is_file():
                continue
            t_names = names_p.read_text().splitlines()
            n_scanned += len(t_names)
            hits: list[tuple[int, str]] = []
            for ti, nm in enumerate(t_names):
                if any(k in lookup for k in _header_candidate_keys(nm)):
                    hits.append((ti, nm))
            if not hits:
                continue
            offsets = np.load(bdir / "t_offsets.npy", mmap_mode="r")
            t_aa = np.load(bdir / "t_aa.npy", mmap_mode="r")
            for ti, nm in hits:
                s, e = int(offsets[ti]), int(offsets[ti + 1])
                raw = np.clip(np.asarray(t_aa[s:e], dtype=np.uint8), 0, len(_AA_DECODE) - 1)
                seq = lut[raw].tobytes().decode("ascii")
                matched_ids.append(nm)
                fout.write(f">{nm}\n{seq}\n")

    return {
        "pbx_source": info["source"],
        "db_dir": str(db_p),
        "out_fasta": str(out_p),
        "selection": info["selection"],
        "modality": info["modality"],
        "species": info["species"],
        "n_pbx_selected": len(info["ids"]),
        "n_scanned": n_scanned,
        "n_matched": len(matched_ids),
        "matched_ids": matched_ids,
    }


def resolve_pbx_query_fasta(
    query: str | os.PathLike[str],
    *,
    pbx: str | os.PathLike[str] | None = None,
    db_dir: str | os.PathLike[str] | None = None,
    selection: str = "auto",
    cluster: int | str | None = None,
    top_k: int | None = None,
    min_cells: int = 1,
) -> tuple[str, Path | None, dict[str, Any] | None]:
    """Resolve CLI/API query input when either `query` is a `.pbx` or `--pbx` is supplied.

    Returns `(effective_query_fasta, tmp_file_to_cleanup_or_None, selection_report_or_None)`.
    """
    q_is_pbx = is_pbx_source(query)
    if not q_is_pbx and pbx is None:
        return os.fspath(query), None, None

    fd, tmp_name = tempfile.mkstemp(prefix="parallax_pbx_queries_", suffix=".fa")
    os.close(fd)
    tmp_p = Path(tmp_name)
    try:
        if q_is_pbx:
            if pbx is not None and not is_pbx_source(pbx):
                report = select_fasta_from_pbx(
                    query, pbx, tmp_p,
                    selection=selection, cluster=cluster, top_k=top_k, min_cells=min_cells,
                )
            elif db_dir is not None and Path(db_dir, "manifest.json").is_file():
                report = select_pxdb_from_pbx(
                    query, db_dir, tmp_p,
                    selection=selection, cluster=cluster, top_k=top_k, min_cells=min_cells,
                )
            else:
                raise PbxError(
                    "Direct `.pbx` query input requires a PARALLAX `.pxdb` database (`-d`) "
                    "or a reference FASTA paired via `-q <ref.faa> --pbx <dataset.pbx>`."
                )
        else:
            assert pbx is not None
            report = select_fasta_from_pbx(
                pbx, query, tmp_p,
                selection=selection, cluster=cluster, top_k=top_k, min_cells=min_cells,
            )
        if report["n_matched"] == 0:
            raise PbxError(
                f"Zero query sequences matched {report['n_pbx_selected']} selected `.pbx` IDs "
                f"(selection={report['selection']!r}, scanned={report['n_scanned']})."
            )
        return str(tmp_p), tmp_p, report
    except Exception:
        tmp_p.unlink(missing_ok=True)
        raise
