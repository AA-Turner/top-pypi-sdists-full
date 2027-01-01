"""One standalone release-compatible GPU model, no tensor framework."""

from __future__ import annotations
from pathlib import Path
from types import SimpleNamespace
import json
import math
import os
import hashlib
import numpy as np
from weakref import finalize
from .tables import AA_BG_PROBS as AA_BG_PROB, BLOSUM62_NATS, EXP_MAT3DI_NATS
from ._cuda_driver import Device
from ._cuda_runtime import IMAGE, Address, finish_transfers, resolve_image
from ._weights import Archive, Generation, bf16

WIDTH = 1024
HEADS = 32
HEAD_WIDTH = 128
Z = HEADS * HEAD_WIDTH
FF = 16384
BLOCKS = 24
GROUP = 32
# Key tiles have width 64; the bias guard extends each end to the full
# tile for reads made by masked lanes in the last group of queries.
KEY_TILE = 64
_ARENA_BYTES = 4 * WIDTH + 2 * max(FF, 4 * Z) + 4 * 8 + 64


def ceildiv(n, m):
    return (n + m - 1) // m


def require(test, reason):
    if not test:
        raise ValueError(reason)


def build_bias(values, capacity, maximum):
    # Match the reference signed relative bucket convention exactly:
    # positive = key to the right of the query, unit attention scale.
    buckets, heads = values.shape
    half = buckets // 2
    edge = half // 2
    length = ceildiv(capacity, KEY_TILE) * KEY_TILE
    shifts = np.arange(-length, length + 1)
    dist = np.abs(shifts)
    beyond = (
        np.log(np.maximum(dist, 1).astype(np.float32) / np.float32(edge))
        / np.float32(math.log(maximum / edge))
        * np.float32(half - edge)
    ).astype(int)
    idx = (shifts > 0) * half + np.where(dist < edge, dist, np.minimum(edge + beyond, half - 1))
    return np.ascontiguousarray(values[idx].T, np.float32), length


def _activation_rows(first_free, now_free):
    """Fixed combined scratch, not a separate allowance per consumer.

    The initial slab is half an FFN width in tokens, i.e. two centered
    attention output widths. Charge subsequent resident allocations
    against that same space in complete 128-row matrix tiles. This is
    a storage limit, not an input limit: one complete window always fits
    in a batch of its own, even if it exceeds the remaining allowance.
    """
    lost = max(0, first_free - now_free)
    available = max(0, (FF // 2) * _ARENA_BYTES - lost)
    return (available // (_ARENA_BYTES * 128)) * 128


def supports(model_dir):
    """Dispatch on checkpoint representation, not on the input sequences."""
    import zipfile

    root = Path(model_dir)
    cfg = json.loads((root / "config.json").read_text())
    if (
        cfg.get("arch") != "prostt5_enc"
        or cfg.get("head_pssm_type", "resconv256") != "resconv256"
        or os.getenv("PARALLAX_DISABLE_VARLEN_TURBO")
        or os.getenv("PARALLAX_DISABLE_RELATIVE_ENCODER")
    ):
        return False
    t5 = root / "t5_config.json"
    c = json.loads(t5.read_text()) if t5.is_file() else cfg["t5_config"]
    if tuple(
        c.get(k)
        for k in (
            "d_model",
            "num_heads",
            "d_kv",
            "d_ff",
            "num_layers",
            "relative_attention_num_buckets",
        )
    ) != (WIDTH, HEADS, HEAD_WIDTH, FF, BLOCKS, 32):
        return False
    if (
        c.get("feed_forward_proj") != "relu"
        or c.get("is_gated_act", False)
        or c.get("vocab_size", 0) > 256
    ):
        return False
    try:
        with (root / "esm3di.pt").open("rb") as stream:
            Archive(stream)
    except (ValueError, zipfile.BadZipFile, KeyError, IndexError):
        # A custom representation still has its existing model loader.
        return False
    return True


def _default_token_file() -> Path:
    data_dir = Path(__file__).resolve().parent / "_data"
    dual = data_dir / "univ_tok_dual_v3.npz"
    return dual if dual.is_file() else data_dir / "univ_tok_p3_v2.npz"


class NativeEncoder:
    arch = "prostt5_enc"
    active_encoder_path = "native_bf16"
    packed_independent = True
    hidden_size = WIDTH
    _is_cuda = True

    def __init__(self, model_dir, device="cuda", cache_dir=None, *, image=None, token_file=None, _source=None, _first_free=None):
        model_dir = Path(model_dir)
        cfg = json.loads((model_dir / "config.json").read_text())
        t5 = model_dir / "t5_config.json"
        c = json.loads(t5.read_text()) if t5.is_file() else cfg["t5_config"]
        self.cfg = cfg
        self.model_dir = model_dir
        self.device = device
        self.ids = np.array(cfg["aa_map"], dtype=np.int64)
        self.first = int(cfg["cls_id"])
        self.last = int(cfg["eos_id"])
        self.eps = float(c["layer_norm_epsilon"])
        self.distance = int(c["relative_attention_max_distance"])
        dimensions = (
            c["d_model"],
            c["num_heads"],
            c["d_kv"],
            c["d_ff"],
            c["num_layers"],
            c["relative_attention_num_buckets"],
        )
        require(
            dimensions == (WIDTH, HEADS, HEAD_WIDTH, FF, BLOCKS, 32),
            f"Unsupported T5 shape {dimensions}",
        )
        require(
            cfg["arch"] == self.arch and cfg.get("head_pssm_type", "resconv256") == "resconv256",
            "Unsupported head",
        )
        require(
            c["feed_forward_proj"] == "relu" and not c.get("is_gated_act", False),
            "Unsupported T5 activation",
        )
        require(
            0 < self.eps and math.isfinite(self.eps) and self.distance > 8, "Invalid T5 geometry"
        )
        vocab = int(c["vocab_size"])
        all_ids = np.r_[self.ids, self.first, self.last]
        require(
            len(self.ids) >= 22 and all_ids.min() >= 0 and all_ids.max() < vocab <= 256,
            "Invalid alphabet map",
        )
        self.aa_map = self.ids.copy()
        self.cls_id, self.eos_id = self.first, self.last
        self.mask_id, self.pad_id = int(cfg["mask_id"]), int(cfg["pad_id"])
        self.ids = self.ids.astype(np.uint8)
        self.weights = {}
        self.blocks = []
        self.vocab = vocab
        self.token_file = Path(token_file) if token_file is not None else _default_token_file()
        self._tok_cache = {}
        self._active_tok = None
        self._bias = None
        self._abandoned = []
        self._arena = None
        self._mid_state = None
        idx = Address(device).index
        image = image or resolve_image() or IMAGE
        self.dev = Device(image, idx)
        self._cleanup = finalize(self, self.dev.close)
        try:
            with self.dev.current():
                # A search may have just retired its posting lists. Wait
                # for their stream-ordered frees before, not after, loading
                # the weights into a different allocator.
                finish_transfers(idx)
                self._bind()
                name = model_dir / "esm3di.pt"

                self._source = Generation(name) if _source is None else _source
                require(self._source.path == name, "Unexpected checkpoint path")
                self._source.read(lambda stream: self._read(Archive(stream)))
                require(len(self.blocks) == BLOCKS, "Missing layers")
                self.sha256 = self._source.sha256
                self._init_static_tables()
                self._active_tok = self._load_token_file(self.token_file)
                self._matrix = self.dev.allocate(FF * WIDTH * 2)
                self.dev.sync()
                ready, _ = self.dev.memory()
                self._first_free = ready if _first_free is None else _first_free
                self._batch_rows = _activation_rows(self._first_free, ready)
        except BaseException:
            self._cleanup()
            raise

    def _bind(self):
        self.op = SimpleNamespace()

        def op(name, nt, sig, shared=0):
            setattr(self.op, name, self.dev.kernel(name, nt, sig, shared))

        op("pack_matrix", 256, "ppppiii")
        op("decode", 128, "pppi")
        op("embed", 128, "pppi")
        op("initial_norm", 128, "pppif")
        op("residual_norm", 128, "ppppif")
        self._hopper = self.dev.capability == (9, 0)
        if self._hopper:
            op("expand_64", 256, "pppi")
            for key in ("qkv", "o", "wi", "wo"):
                op("gmma_" + key, 384, "ttpi", 4 * 384 * 64 * 2 + 4 * 2 * 8)
        else:
            op("expand_groups", 256, "ppp")
            for key in ("qkv", "o", "wi", "wo"):
                op("once_" + key, 256, "pppi")
        op("book_norm", 128, "ppi")
        op("product_codes", 128, "ppppi")
        op("residual_codes", 128, "ppppppppi")
        op("attention", 128, "ppppi", 64 * HEAD_WIDTH * 3 * 2)
        for key in (
            "structure_hidden",
            "structure_out",
            "aa_hidden",
            "aa_near",
            "aa_far",
            "aa_out",
        ):
            op(key, 128, "pppppi")
        op("aa_residual", 64, "pppppii")
        op("pool_vectors", 128, "pppp")
        op("pool_segments", 128, "pppppffpp")
        op("token_linear", 128, "pppppi")
        op("token_linear_16", 128, "pppppi")
        op("token_linear_48", 128, "pppppi")
        op("normalize_token", 128, "ppi")
        op("normalize_mid16", 128, "pi")
        op("window_phi", 32, "ppppiff")
        op("combine_dual_token", 128, "pppppi")
        op("sym_pssm_profile", 128, "ppppppppi")
        op("posterior", 128, "ppppppii")
        op("codes_3di", 128, "ppppi")
        op("codes_token", 128, "ppppi")

    def _array(self, name, values):
        arr = np.ascontiguousarray(values)
        require(
            arr.nbytes > 0 and not arr.dtype.hasobject and name not in self.weights,
            "Invalid or duplicate array",
        )
        dev = self.dev
        dst = dev.allocate(arr.nbytes)
        dev.upload(dst, arr)
        self._abandoned.append(arr)
        self.weights[name] = dst
        return dst

    def _upload_owned(self, values):
        arr = np.ascontiguousarray(values)
        require(arr.nbytes > 0 and not arr.dtype.hasobject, "Invalid token array")
        dst = self.dev.allocate(arr.nbytes)
        self.dev.upload(dst, arr)
        self._abandoned.append(arr)
        return dst

    def _read(self, archive):
        d = self.dev
        records = archive.weights
        maxlen = FF * WIDTH
        # One bounded upload buffer; the full checkpoint is never mapped
        # or restored on the host. The two halves hold alternate matrices.
        chunk = maxlen + maxlen // GROUP * 2
        raw = d.pinned(2 * chunk)
        scratch = d.allocate(chunk)
        held = set()
        counter = 0

        def small(key, shape):
            held.add(key)
            require(records[key].shape == shape, f"Incorrect shape: {key}")
            return archive.floats(key)

        def upload(name, shape):
            return self._array(name, bf16(small(name, shape)))

        def wide(prefix, names, rows, cols):
            nonlocal counter
            n = rows * len(names)
            num = rows * cols
            rp = d.allocate(n * cols)
            sp = d.allocate(n * cols // GROUP * 2)
            require(num <= maxlen, "Oversized transfer")
            for idx, name in enumerate(names):
                key = prefix + name + ".weight"
                w = records[key]
                s = archive.scales[key]
                held.add(key)
                require(
                    w.shape == (rows, cols) and s.shape == (rows, cols // GROUP, 1),
                    "Bad projection " + key,
                )
                start = (counter % 2) * chunk
                xa = np.frombuffer(raw, np.int8, num, offset=start)
                xb = np.frombuffer(raw, np.float16, num // GROUP, offset=start + num)
                archive.read(w, xa)
                archive.read(s, xb)
                # The preceding DMA may overlap CPU reads into the other
                # buffer. Its two device views must be dead before reuse.
                d.sync()
                both = np.frombuffer(raw, np.uint8, num + num // GROUP * 2, offset=start)
                d.upload(scratch, both)
                self.op.pack_matrix(
                    cols // 256,
                    rows // 16,
                    scratch,
                    scratch + num,
                    rp + idx * rows * GROUP,
                    sp + idx * rows * 2,
                    rows,
                    cols,
                    n,
                )
                counter += 1
            return rp, sp, n, cols

        emb = "backbone.encoder.embed_tokens.weight"
        self.embedding = upload(emb, (self.vocab, WIDTH))
        if "backbone.shared.weight" in records:
            shared = small("backbone.shared.weight", (self.vocab, WIDTH))
            require(
                np.array_equal(bf16(shared), bf16(archive.floats(emb))),
                "Mismatched tied input table",
            )
        b = "backbone.encoder.block.0.layer.0.SelfAttention.relative_attention_bias.weight"
        self.rel = bf16(small(b, (32, HEADS))).astype(np.uint32)
        self.rel = (self.rel << 16).view(np.float32)
        for i in range(BLOCKS):
            root = f"backbone.encoder.block.{i}.layer."
            layer = SimpleNamespace()
            layer.an = upload(root + "0.layer_norm.weight", (WIDTH,))
            layer.fn = upload(root + "1.layer_norm.weight", (WIDTH,))
            ap = root + "0.SelfAttention."
            fp = root + "1.DenseReluDense."
            layer.qkv = wide(ap, ("q", "k", "v"), Z, WIDTH)
            layer.o = wide(ap, ("o",), WIDTH, Z)
            layer.wi = wide(fp, ("wi",), FF, WIDTH)
            layer.wo = wide(fp, ("wo",), WIDTH, FF)
            self.blocks.append(layer)
        self.final = upload("backbone.encoder.final_layer_norm.weight", (WIDTH,))
        self.head = {}
        for label, prefix, shape in (
            ("structure_hidden", "head_3di.classifier.0", (32, WIDTH, 7, 1)),
            ("structure_out", "head_3di.classifier.3", (20, 32, 7, 1)),
            ("aa_hidden", "head_pssm.proj_in", (256, WIDTH, 1)),
            ("aa_near", "head_pssm.conv1", (256, 256, 7)),
            ("aa_far", "head_pssm.conv2", (256, 256, 7)),
            ("aa_out", "head_pssm.proj_out", (20, 256, 1)),
        ):
            rows, cols, k = shape[:3]
            w = small(prefix + ".weight", shape).reshape(rows, cols, k).transpose(0, 2, 1)
            bias = small(prefix + ".bias", (rows,))
            padded = ceildiv(rows, 32) * 32 - rows
            w = bf16(np.pad(w, ((0, padded), (0, 0), (0, 0))))
            bias = bf16(np.pad(bias, (0, padded)))
            self.head[label] = (
                self._array(prefix + ".weight", w),
                self._array(prefix + ".bias", bias),
            )
        self.layer_norm = []
        for i in (1, 2):
            norm = f"head_pssm.norm{i}."
            self.layer_norm.append(
                tuple(
                    self._array(norm + name, small(norm + name, (256,)))
                    for name in ("weight", "bias")
                )
            )
        require(set(records) == held, "Unrecognized weight(s): " + str(sorted(set(records) - held)))
        self.n_weights = len(held)
        self.n_scales = len(archive.scales)
        d.sync()
        d.free(scratch)
        self._abandoned.clear()
        d._call(d._hfree, d._pinned.pop())

    def _init_static_tables(self):
        self.exp3 = self._array("matrix", EXP_MAT3DI_NATS.astype(np.float32))
        self.ones = self._array("unit_rms_ones", np.full(WIDTH, 0x3F80, dtype=np.uint16))
        self.b62_nats_d = self._array(
            "b62_nats", np.ascontiguousarray(BLOSUM62_NATS[:20, :20], dtype=np.float32)
        )
        self._make_bias(386)

    def _pack_tok_tables(self, mu, w, p, c, *, is_dual=False, mu_mid=None, w_mid=None,
                         mu_conf_rev=0.0, half_w_ka=None, aa_bg=None, b62_probs=None):
        mu = np.ascontiguousarray(mu, np.float32)
        w = np.ascontiguousarray(w, np.float32)
        p = np.ascontiguousarray(p, np.float32)
        c = np.ascontiguousarray(c, np.float32)
        if is_dual:
            mu_mid = np.ascontiguousarray(mu_mid, np.float32)
            w_mid = np.ascontiguousarray(w_mid, np.float32)
            require(
                (mu.shape, w.shape, mu_mid.shape, w_mid.shape, p.shape, c.shape)
                == ((22, WIDTH), (WIDTH, 48), (22, WIDTH), (WIDTH, 16), (4, 256, 16), (256, 20)),
                "Incorrect dual-depth token model dimensions",
            )
        else:
            require(
                (mu.shape, w.shape, p.shape, c.shape)
                == ((22, WIDTH), (WIDTH, 64), (4, 256, 16), (256, 20)),
                "Incorrect token model dimensions",
            )
        bg_arr = np.ascontiguousarray(AA_BG_PROB if aa_bg is None else aa_bg, np.float32)
        aa_bg_log = np.log(np.maximum(np.float32(1e-12), bg_arr)).astype(np.float32)
        if b62_probs is None:
            bp = np.exp(BLOSUM62_NATS[:20, :20].astype(np.float64)) * bg_arr.astype(np.float64)[None, :]
            bp /= np.maximum(1e-12, bp.sum(axis=1, keepdims=True))
            b62_probs = bp.astype(np.float32)
        else:
            b62_probs = np.ascontiguousarray(b62_probs, np.float32)
        require(aa_bg_log.shape == (20,) and b62_probs.shape == (20, 20), "Bad sym-PSSM table shape")
        cb = []
        for x in (np.sqrt(np.maximum(0, c))[None, :, :], p):
            cb.append(
                (
                    self._upload_owned(x.transpose(0, 2, 1)),
                    self._upload_owned(np.sum(x * x, axis=2, dtype=np.float32)),
                )
            )
        entry = SimpleNamespace(
            is_dual=bool(is_dual),
            mu=self._upload_owned(mu),
            wtok=self._upload_owned(w),
            mu_mid=self._upload_owned(mu_mid) if is_dual else 0,
            wtok_mid=self._upload_owned(w_mid) if is_dual else 0,
            mu_conf_rev=float(mu_conf_rev),
            half_w_ka=float(half_w_ka) if half_w_ka is not None else float(self._default_half_w_ka()),
            cb=cb,
            aa_bg_log=self._upload_owned(aa_bg_log),
            b62_probs=self._upload_owned(b62_probs),
        )
        self.dev.sync()
        self._abandoned.clear()
        return entry

    @staticmethod
    def _default_half_w_ka() -> float:
        from .dp import derive_3di_ka_equilibrium
        from .tables import MAT3DI_NATS
        return float(derive_3di_ka_equilibrium(MAT3DI_NATS)[2])

    def _load_token_file(self, path):
        path = Path(path)
        key = ("file", str(path.resolve()))
        cached = self._tok_cache.get(key)
        if cached is not None:
            return cached
        with np.load(path, allow_pickle=False) as file:
            is_dual = "W_tok_mid" in file and "mu_aa_mid" in file
            entry = self._pack_tok_tables(
                file["mu_aa"],
                file["W_tok"],
                file["pq_cb"],
                file["c256_f16"],
                is_dual=is_dual,
                mu_mid=file["mu_aa_mid"] if is_dual else None,
                w_mid=file["W_tok_mid"] if is_dual else None,
                mu_conf_rev=float(file["mu_conf_rev"]) if "mu_conf_rev" in file else 0.0,
            )
        self._tok_cache[key] = entry
        return entry

    def _resolve_tok(self, tok_manifold):
        if tok_manifold is None:
            return self._active_tok
        h = hashlib.sha256()
        is_dual = bool(getattr(tok_manifold, "is_dual_depth", False))
        h.update(b"dual" if is_dual else b"v2")
        for attr in ("mu_aa", "W_tok", "pq_cb", "c256_f32", "aa_bg", "b62_probs"):
            arr = getattr(tok_manifold, attr, None)
            if arr is not None:
                a = np.ascontiguousarray(arr, np.float32)
                h.update(str(a.shape).encode())
                h.update(a.tobytes())
        if is_dual:
            for attr in ("mu_aa_mid", "W_tok_mid"):
                a = np.ascontiguousarray(getattr(tok_manifold, attr), np.float32)
                h.update(str(a.shape).encode())
                h.update(a.tobytes())
        h.update(f"{float(getattr(tok_manifold, 'mu_conf_rev', 0.0)):.12g}".encode())
        key = ("manifold", h.digest())
        cached = self._tok_cache.get(key)
        if cached is not None:
            return cached
        c256 = getattr(tok_manifold, "c256_f32", None)
        if c256 is None:
            c256 = np.square(tok_manifold.c256_sqrt)
        entry = self._pack_tok_tables(
            tok_manifold.mu_aa,
            tok_manifold.W_tok,
            tok_manifold.pq_cb,
            c256,
            is_dual=is_dual,
            mu_mid=getattr(tok_manifold, "mu_aa_mid", None) if is_dual else None,
            w_mid=getattr(tok_manifold, "W_tok_mid", None) if is_dual else None,
            mu_conf_rev=float(getattr(tok_manifold, "mu_conf_rev", 0.0)),
            half_w_ka=float(getattr(tok_manifold, "half_w_ka", self._default_half_w_ka())),
            aa_bg=getattr(tok_manifold, "aa_bg", None),
            b62_probs=getattr(tok_manifold, "b62_probs", None),
        )
        self._tok_cache[key] = entry
        return entry

    def _make_bias(self, maximum):
        if self._bias is not None and self._length >= maximum:
            return
        if self._bias is not None:
            self.dev.free(self._bias)
            del self.weights["relative"]
        bias, self._length = build_bias(self.rel, maximum, self.distance)
        self._bias = self._array("relative", bias)

    def _reserve(self, cap):
        require(0 < cap <= (2**31 - 1) // FF, "Batch exceeds supported 32-bit row indexing")
        if self._arena is not None and cap <= self.cap:
            return
        if self._arena is not None:
            self.dev.free(self._arena)
            self._arena = None
        self.cap = ceildiv(cap, 128) * 128
        require(self.cap <= (2**31 - 1) // FF, "Padded row index overflow")
        # Q,K,V and attention live together, then the FFN, then the heads.
        # Two live BF16 state matrices, packet-aligned row metadata, and the
        # compact 16-D midpoint token slice (64 B/row).
        stride = self.cap * _ARENA_BYTES
        finish_transfers(self.dev.ordinal)
        self._arena = self.dev.allocate(stride)
        self._maps = {}
        if self._hopper:
            self.dev.zeros(self._arena, stride)
        self.x = self._arena
        self.v = self.x + 2 * self.cap * WIDTH
        self.big = self.v + 2 * self.cap * WIDTH
        self.attention = self.big + 2 * self.cap * 3 * Z
        aux = self.big + 2 * self.cap * max(FF, 4 * Z)
        self.spans = aux
        self.limits = aux + 8 * self.cap
        self.aa = aux + 16 * self.cap
        self.inp = aux + 17 * self.cap
        self.keep = aux + 18 * self.cap
        self.z12 = aux + 32 * self.cap

    def close(self):
        self._cleanup()

    def encode_targets(self, rows, bg, prior, scores, book, **options):
        """Compute residual codes in place of a host round trip for all 20 scores."""
        # These tables belong to the caller, not to the checkpoint. Upload
        # them for this call; a later caller may have different codebooks.
        with self.dev.current():
            data = [np.ascontiguousarray(x, np.float32) for x in (np.log(bg), prior, scores, book)]
            require(
                [x.shape for x in data] == [(20,), (20, 20), (20, 20), (4, 16, 20)],
                "Incorrect background, prior or residual codebook",
            )
            if not hasattr(self, "_residual"):
                self._residual = [self.dev.allocate(x.nbytes) for x in data] + [
                    self.dev.allocate(64 * 4)
                ]
            for ptr, arr in zip(self._residual, data):
                self.dev.upload(ptr, arr)
            self.op.book_norm(8, 1, self._residual[-2], self._residual[-1], 20)
            self.dev.sync()
        target = []
        result = self.encode_aa_list(rows, need_pooled=True, _residual_out=target, **options)
        return result, target

    def product_codes(self, points, centers):
        """Fixed order nearest centers; one output byte per 16-channel group."""
        matrix = np.ascontiguousarray(points, np.float32)
        cb = np.ascontiguousarray(centers, np.float32)
        require(
            matrix.shape == (len(matrix), WIDTH) and cb.shape == (64, 256, 16),
            "Incorrect product code dimensions",
        )
        out = np.empty((len(matrix), 64), np.uint8)
        with self.dev.current():
            # A product may precede the first nonempty encoder batch.
            self._reserve(max(1, min(len(matrix), FF // 2)))
            # The feedforward slab is dead here. The code table occupies
            # only 1 MiB even at the smallest initial allocation.
            tr = np.ascontiguousarray(cb.transpose(0, 2, 1))
            table = self.big
            cols = table + cb.nbytes
            norm = cols + tr.nbytes
            x = norm + 64 * 256 * 4
            codes = x + self.cap * WIDTH * 4
            require(codes + self.cap * 64 <= self.spans, "Product code arena overflow")
            self.dev.upload(table, cb)
            self.dev.upload(cols, tr)
            self.op.book_norm(64 * 256 // 8, 1, table, norm, 16)
            for i in range(0, len(matrix), self.cap):
                t = matrix[i : i + self.cap]
                self.dev.upload(x, t)
                self.op.product_codes(ceildiv(len(t), 4), 64, x, cols, norm, codes, len(t))
                self.dev.download(out[i : i + len(t)], codes)
            self.dev.sync()
        return out

    def _project(self, ptr, spec, dst, m):
        code, scale, n, k = spec
        kind = {(3 * Z, WIDTH): "qkv", (WIDTH, Z): "o", (FF, WIDTH): "wi", (WIDTH, FF): "wo"}[n, k]
        if self._hopper:
            op = getattr(self.op, "gmma_" + kind)
            self.op.expand_64((n * k) // (8 * 256), 1, code, scale, self._matrix, n)
            maps = self._maps.get((ptr, n, k))
            if maps is None:
                maps = (
                    self.dev.tensor_map(ptr, k, self.cap, 128),
                    self.dev.tensor_map(self._matrix, 64, n * k // 64, 256),
                )
                self._maps[ptr, n, k] = maps
            op(ceildiv(m, 128) * (n // 256), 1, *maps, dst, m)
        else:
            op = getattr(self.op, "once_" + kind)
            self.op.expand_groups((n * k) // (8 * 256), 1, code, scale, self._matrix)
            op(ceildiv(m, 128) * (n // 128), 1, ptr, self._matrix, dst, m)

    def _read_midpoint(self, residual, rows, count):
        """Unit-RMSNorm Layer-12 midpoint tap using only dead activation scratch."""
        st = self._mid_state
        if st is None:
            return
        op = self.op
        mid_buf = st["mid_h"] if st["mid_h"] else self.big
        op.initial_norm(ceildiv(rows, 4), 1, residual, self.ones, mid_buf, rows, self.eps)
        if st["need_z12"]:
            tok = st["tok"]
            op.token_linear_16(ceildiv(rows, 16), 1, mid_buf, self.aa, tok.mu_mid, tok.wtok_mid, self.z12, rows)
            op.normalize_mid16(ceildiv(rows, 4), 1, self.z12, rows)
        if st["mid_sums"] is not None:
            sums_ptr = self.big + (0 if st["mid_h"] else 2 * self.cap * WIDTH)
            require(sums_ptr + count * WIDTH * 4 <= self.attention, "Midpoint pool workspace overflow")
            op.pool_vectors(WIDTH // 256, count, mid_buf, self.keep, self.spans, sums_ptr)
            self.dev.download(st["mid_sums"], sums_ptr)

    def _forward(self, n, count, longest):
        op = self.op
        x, v, big, attn = self.x, self.v, self.big, self.attention
        op.embed(n, 1, self.embedding, self.inp, x, n)
        warps = ceildiv(n, 4)
        op.initial_norm(warps, 1, x, self.blocks[0].an, v, n, self.eps)
        for i, layer in enumerate(self.blocks):
            self._project(v, layer.qkv, big, n)
            op.attention(
                ceildiv(longest, KEY_TILE),
                count * HEADS,
                big,
                self._bias,
                self.spans,
                attn,
                self._length,
            )
            self._project(attn, layer.o, v, n)
            op.residual_norm(warps, 1, x, v, layer.fn, v, n, self.eps)
            self._project(v, layer.wi, big, n)
            self._project(big, layer.wo, v, n)
            norm = self.blocks[i + 1].an if i + 1 < len(self.blocks) else self.final
            op.residual_norm(warps, 1, x, v, norm, v, n, self.eps)
            if (i + 1) * 2 == len(self.blocks):
                self._read_midpoint(x, n, count)
        return v

    def _heads(self, h, n, count, pssm, pool, zquery, codes, profile, residual, tok, sym_pssm, tok_c_cal):
        op = self.op
        capacity = self.cap
        # All outputs share the dead 16384-wide activation slab. The
        # rows are aligned even for odd, short or single-record batches.
        pos = self.big

        def space(bytes_per_row):
            nonlocal pos
            base = pos
            pos += capacity * bytes_per_row
            return base

        tmp = space(32 * 2)
        structure = space(20 * 2)
        projection = space(256 * 2)
        conv = space(256 * 2)
        resid = space(256 * 4)
        aa = space(20 * 2)
        root = space(20 * 4)
        labels = space(2)
        conf = space(4)
        prof = space(20)
        z = space(64 * 4)
        z24 = space(48 * 4)
        phi_row = space(4)
        fixed_z = space(64)
        dm_i8 = space(20)
        dp_i8 = space(20)
        c3 = space(1)
        cq = space(4)
        sums = space(WIDTH * 4)
        res_codes = space(2)
        if pos > self.attention:
            raise RuntimeError("Head workspace overflow")

        def corr(name, source, dest, width):
            getattr(op, name)(
                ceildiv(n, 64), ceildiv(width, 32), source, *self.head[name], self.limits, dest, n
            )

        corr("structure_hidden", h, tmp, 32)
        corr("structure_out", tmp, structure, 20)
        ht = ceildiv(n, 4)
        op.posterior(
            ht,
            1,
            structure,
            root,
            labels,
            conf,
            self.exp3,
            prof if profile else 0,
            n,
            int(self._top_two),
        )
        if pssm or residual or sym_pssm:
            corr("aa_hidden", h, projection, 256)
            for i, name in enumerate(("aa_near", "aa_far")):
                corr(name, projection, conv, 256)
                op.aa_residual(n, 1, projection, conv, *self.layer_norm[i], resid, i, n)
            corr("aa_out", projection, aa, 20)
            if residual:
                op.residual_codes(ht, 1, aa, self.aa, *self._residual, res_codes, n)
            if sym_pssm:
                op.sym_pssm_profile(
                    ht, 1, aa, root, self.aa, tok.aa_bg_log, tok.b62_probs, self.b62_nats_d, dm_i8, dp_i8, n
                )
        if pool:
            op.pool_vectors(WIDTH // 256, count, h, self.keep, self.spans, sums)
        if codes or zquery:
            if tok.is_dual:
                if codes:
                    denom = max(0.05, float(tok_c_cal) - tok.mu_conf_rev)
                    op.window_phi(count, 1, self.spans, self.aa, conf, phi_row, count, tok.mu_conf_rev, 1.0 / denom)
                op.token_linear_48(ceildiv(n, 16), 1, h, self.aa, tok.mu, tok.wtok, z24, n)
                op.combine_dual_token(
                    ht, 1, self.z12, z24, phi_row if codes else 0, z if codes else 0, fixed_z if zquery else 0, n
                )
            else:
                op.token_linear(ceildiv(n, 16), 1, h, self.aa, tok.mu, tok.wtok, z, n)
                op.normalize_token(ht, 1, z, fixed_z if zquery else 0, n)
        if codes:
            op.codes_3di(ht, 1, root, *tok.cb[0], c3, n)
            op.codes_token(ht, 4, z, *tok.cb[1], cq, n)
        result = {"labels": (labels, np.uint8, (n, 2)), "confidence": (conf, np.float32, (n,))}
        if residual:
            result["res_codes"] = (res_codes, np.uint16, (n,))
        if pssm:
            result["aa"] = (aa, np.uint16, (n, 20))
        if pool:
            result["sums"] = (sums, np.float32, (count, WIDTH))
        if codes:
            result["p3_vq"] = (c3, np.uint8, (n,))
            result["tok_pq4"] = (cq, np.uint32, (n,))
        if profile:
            result["profile"] = (prof, np.int8, (n, 20))
        if zquery:
            result["z_i8"] = (fixed_z, np.int8, (n, 64))
        if sym_pssm:
            result["q_dm_i8"] = (dm_i8, np.int8, (n, 20))
            result["q_dp_i8"] = (dp_i8, np.int8, (n, 20))
        return result

    def _segments(self, h, spans, descriptor, conf_ptr=0, tok=None, tok_c_cal=0.6901):
        # Multiple physical windows can share hidden states without
        # sharing their requested subintervals. The sign of length
        # indicates whether all contributing inputs were masked.
        group, inverse, intervals, overlap = descriptor
        use_phi = bool(conf_ptr and tok is not None and tok.is_dual)
        mu_rev = float(tok.mu_conf_rev) if use_phi else 0.0
        inv_den = 1.0 / max(0.05, float(tok_c_cal) - mu_rev) if use_phi else 1.0
        w_ka = float(tok.half_w_ka) if use_phi else 0.0
        fields = []
        base_ws = []
        keys = []
        for src, (i, st, en, seq, length) in zip(inverse, group):
            left = st + (overlap // 2 if st else 0)
            right = en - (overlap // 2 if en < length else 0)
            for item in intervals[i]:
                slot, start, end = item[0], item[1], item[2]
                full_ok = float(item[3]) if len(item) > 3 else 0.0
                a = max(left, int(start)) - st
                b = min(right, int(end)) - st
                if b <= a:
                    continue
                count = int(np.count_nonzero(seq[a:b] < 20))
                denom_ok = full_ok if full_ok > 0.0 else float(count)
                bw = (w_ka / denom_ok) if (use_phi and count > 0 and denom_ok > 0.0) else -1.0
                fields.append((int(spans[src, 0]) + 1 + a, b - a if count else a - b))
                base_ws.append(bw)
                keys.append((i, st, slot, float(count or (b - a))))
        if not fields:
            return keys, np.empty((0, 2), np.int32), np.empty((0, WIDTH), np.float32)
        raw = np.array(fields, np.int32)
        bw_arr = np.array(base_ws, np.float32)
        host = np.empty((len(keys), WIDTH), np.float32)
        wsums = np.empty(len(keys), np.float32) if use_phi else None
        # Attention storage is dead by this point, even when heads need
        # all their outputs. Stream arbitrarily many overlapping regions.
        bw_ptr = self.attention + 8 * self.cap
        ws_ptr = bw_ptr + 4 * self.cap
        dst = ws_ptr + 4 * self.cap
        max_rows = (self.spans - dst) // (4 * WIDTH)
        if max_rows < 1:
            raise RuntimeError("Region workspace overflow")
        step = min(self.cap, int(max_rows), 65535)
        for lo in range(0, len(keys), step):
            sl = slice(lo, lo + step)
            self.dev.upload(self.attention, raw[sl])
            if use_phi:
                self.dev.upload(bw_ptr, bw_arr[sl])
            self.op.pool_segments(
                WIDTH // 256,
                len(raw[sl]),
                h,
                self.aa,
                self.attention,
                conf_ptr if use_phi else 0,
                bw_ptr if use_phi else 0,
                mu_rev,
                inv_den,
                dst,
                ws_ptr if use_phi else 0,
            )
            self.dev.download(host[sl], dst)
            if use_phi:
                self.dev.download(wsums[sl], ws_ptr)
        if use_phi:
            self.dev.sync()
            keys = [
                (i, st, slot, float(ws) if bw >= 0.0 else cnt)
                for (i, st, slot, cnt), bw, ws in zip(keys, base_ws, wsums.tolist())
            ]
        return keys, raw, host

    def _batch(
        self, rows, overlap, pssm, pool, zquery, codes, profile, tok, sym_pssm, tok_c_cal,
        need_mid_pool=False, intervals=None, residual=False, use_phi_sub=False,
    ):
        lengths = np.fromiter((w[2] - w[1] + 2 for w in rows), dtype=np.int32, count=len(rows))
        n = int(lengths.sum())
        longest = int(lengths.max())
        self._reserve(n)
        self._make_bias(longest)
        offsets = np.cumsum(lengths, dtype=np.int32) - lengths
        spans = np.stack([offsets, lengths], axis=1)
        limits = np.empty((n, 2), np.int32)
        ids = np.empty(n, np.uint8)
        aa = np.full(n, 21, np.uint8)
        keep = np.zeros(n, np.uint8)
        counts = []
        for src, (_, st, en, seq, length) in zip(offsets.tolist(), rows):
            a = src + 1
            b = a + en - st
            ids[src] = self.first
            ids[b] = self.last
            aa[a:b] = np.minimum(seq, 21)
            ids[a:b] = self.ids[aa[a:b]]
            limits[src : b + 1] = [a, b]
            left = overlap // 2 if st else 0
            right = len(seq) - overlap // 2 if en < length else len(seq)
            if pool:
                ok = seq[left:right] < 20
                valid = int(np.count_nonzero(ok))
                keep[a + left : a + right] = ok if valid else 1
                counts.append(valid or len(ok))
        d = self.dev
        for target, buf in [
            (self.spans, spans),
            (self.limits, limits),
            (self.inp, ids),
            (self.aa, aa),
            (self.keep, keep),
        ]:
            d.upload(target, buf)
        need_z12 = bool(tok is not None and tok.is_dual and (zquery or codes))
        want_mid = need_z12 or need_mid_pool
        mid_h = d.allocate(n * WIDTH * 2) if (need_mid_pool and intervals is not None) else 0
        if want_mid:
            self._mid_state = {
                "tok": tok,
                "need_z12": need_z12,
                "mid_h": mid_h,
                "mid_sums": np.empty((len(rows), WIDTH), np.float32) if (need_mid_pool and pool) else None,
                "spans": spans,
            }
        else:
            self._mid_state = None
        try:
            try:
                h = self._forward(n, len(rows), longest)
                mid_state = self._mid_state
            finally:
                self._mid_state = None
            result = self._heads(
                h, n, len(rows), pssm, pool, zquery, codes, profile, residual, tok, sym_pssm, tok_c_cal
            )
            phi_conf = result["confidence"][0] if use_phi_sub else 0
            phi_tok = tok if use_phi_sub else None
            sub = None if intervals is None else self._segments(h, spans, intervals, phi_conf, phi_tok, tok_c_cal)
            mid_sub = None if not mid_h else self._segments(mid_h, spans, intervals, phi_conf, phi_tok, tok_c_cal)
        finally:
            if mid_h:
                d.free(mid_h)
        size = sum(
            128 * ceildiv(math.prod(shape) * np.dtype(tp).itemsize, 128)
            for ptr, tp, shape in result.values()
        )
        prev = getattr(self, "_output", None)
        if prev is None or len(prev) < size:
            if prev is not None:
                self._output = None
                d._call(d._hfree, d._pinned.pop())
            self._output = d.pinned(1 << (size - 1).bit_length())
        data = {}
        pos = 0
        for key, (ptr, tp, shape) in result.items():
            out = np.ndarray(shape, dtype=tp, buffer=self._output, offset=pos)
            d.download(out, ptr)
            data[key] = out
            pos += ceildiv(out.nbytes, 128) * 128
        d.sync()
        self._abandoned.clear()
        if pssm:
            data["aa"] = (data["aa"].astype(np.uint32) << 16).view(np.float32)
        mid_sums = mid_state["mid_sums"] if mid_state is not None else None
        return data, spans, counts, sub, mid_sums, mid_sub

    def _batches(self, windows, single=False):
        count = 0
        rows = []
        for w in windows:
            n = len(w[3]) + 2
            if rows and (count + n > self._batch_rows or single or (len(rows) + 1) * HEADS > 65535):
                yield rows
                rows = []
                count = 0
            rows.append(w)
            count += n
        if rows:
            yield rows

    def encode_aa_list(
        self,
        aa_arrays,
        need_pssm=False,
        need_pooled=False,
        max_win=384,
        win_overlap=48,
        sub_spans=None,
        n_sub_out=0,
        need_3di_prof=False,
        need_top2_conf=True,
        single_seq_batches=False,
        tok_manifold=None,
        tok_out=None,
        need_tok_query_z=True,
        need_tok_codes=True,
        tok_c_cal=0.6901,
        _residual_out=None,
    ):
        need_sub = sub_spans is not None and n_sub_out > 0
        if sub_spans is not None:
            sub_spans = [
                [
                    (
                        item[0],
                        item[1],
                        item[2],
                        float(item[3])
                        if len(item) > 3
                        else float(np.count_nonzero(aa_arrays[si_k][item[1] : item[2]] < 20)),
                    )
                    for item in sp_list
                ]
                for si_k, sp_list in enumerate(sub_spans)
            ]
        pieces = []
        mid_pieces = []
        require(
            0 <= win_overlap < max_win and win_overlap % 2 == 0,
            "Window overlap must be even and smaller than the window",
        )
        self._top_two = need_top2_conf
        nrec = len(aa_arrays)
        windows = []
        stride = max_win - win_overlap
        for i, seq in enumerate(aa_arrays):
            require(seq.ndim == 1 and seq.dtype == np.uint8, "Expected one-dimensional byte codes")
            n = len(seq)
            if n == 0:
                continue
            for st in range(0, n, stride):
                en = min(n, st + max_win)
                windows.append((i, st, en, seq[st:en], n))
                if en == n:
                    break
        windows.sort(
            key=lambda w: (len(w[3]), hashlib.blake2b(w[3].tobytes(), digest_size=8).digest())
        )

        def create(tp, *shape):
            return [np.empty((len(a), *shape), dtype=tp) for a in aa_arrays]

        if _residual_out is not None:
            _residual_out.extend(create(np.uint16))
        t1 = create(np.uint8)
        t2 = create(np.uint8) if need_top2_conf else []
        conf = create(np.float32) if need_top2_conf else []
        aa = create(np.float32, 20) if need_pssm else None
        profiles = create(np.int8, 20) if need_3di_prof else None
        pool = np.zeros((nrec, WIDTH), np.float32) if need_pooled else None
        parts = []
        mid_parts = []
        enabled = (
            tok_out is not None
            and tok_manifold is not None
            and tok_manifold.supports_runner(self)
        )
        zquery = enabled and need_tok_query_z
        codes = enabled and need_tok_codes
        is_dual = bool(enabled and getattr(tok_manifold, "is_dual_depth", False))
        sym_pssm = bool(zquery and is_dual)
        want_mid_pool = bool(is_dual and (need_pooled or need_sub))
        if zquery:
            tok_out["z_i8"] = create(np.int8, 64)
            if sym_pssm:
                tok_out["q_dm_i8"] = create(np.int8, 20)
                tok_out["q_dp_i8"] = create(np.int8, 20)
        if codes:
            tok_out["p3_vq"] = create(np.uint8)
            tok_out["tok_pq4"] = create(np.uint32)
        if not windows:
            if want_mid_pool and tok_out is not None:
                if need_pooled:
                    tok_out["mid_pooled"] = np.zeros((nrec, WIDTH), np.float32)
                if need_sub:
                    tok_out["mid_sub_pooled"] = np.zeros((n_sub_out, WIDTH), np.float32)
            if need_sub:
                pool = (pool, np.zeros((n_sub_out, WIDTH), np.float32), np.zeros(n_sub_out, dtype=bool))
            out = (t1, t2, conf, aa, pool)
            return (*out, profiles) if need_3di_prof else out
        with self.dev.current():
            tok = self._resolve_tok(tok_manifold) if enabled else self._active_tok
            for group in self._batches(windows, single_seq_batches):
                # Share only identical windows in this very call; the true
                # alphabet and centre masks, not just the embedded ids, must
                # agree. Every physical observation keeps its own outputs.
                distinct = []
                saved = {}
                inverse = []
                for w in group:
                    i, st, en, seq, length = w
                    key = (st > 0, en < length, seq.tobytes())
                    j = saved.get(key)
                    if j is None:
                        j = len(distinct)
                        saved[key] = j
                        distinct.append(w)
                    inverse.append(j)
                intervals = (group, inverse, sub_spans, win_overlap) if need_sub else None
                data, spans, counts, sub, mid_sums, mid_sub = self._batch(
                    distinct,
                    win_overlap,
                    need_pssm,
                    need_pooled,
                    zquery,
                    codes,
                    need_3di_prof,
                    tok,
                    sym_pssm,
                    tok_c_cal,
                    need_mid_pool=want_mid_pool,
                    intervals=intervals,
                    residual=_residual_out is not None,
                    use_phi_sub=bool(is_dual and need_top2_conf),
                )
                if sub is not None:
                    keys, _, vectors = sub
                    pieces.extend((*key, v) for key, v in zip(keys, vectors))
                if mid_sub is not None:
                    mkeys, _, mvectors = mid_sub
                    mid_pieces.extend((*key, v) for key, v in zip(mkeys, mvectors))
                offsets = spans[:, 0].tolist()
                for j, (i, st, en, seq, length) in zip(inverse, group):
                    off = offsets[j]
                    l = win_overlap // 2 if st else 0
                    r = len(seq) - win_overlap // 2 if en < length else len(seq)
                    take = slice(off + 1 + l, off + 1 + r)
                    put = slice(st + l, st + r)
                    t1[i][put] = data["labels"][take, 0]
                    if need_top2_conf:
                        t2[i][put] = data["labels"][take, 1]
                        conf[i][put] = data["confidence"][take]
                    if _residual_out is not None:
                        _residual_out[i][put] = data["res_codes"][take]
                    if need_pssm:
                        aa[i][put] = data["aa"][take]
                    if need_3di_prof:
                        profiles[i][put] = data["profile"][take]
                    if need_pooled:
                        parts.append((i, st, data["sums"][j].copy(), counts[j]))
                        if mid_sums is not None:
                            mid_parts.append((i, st, mid_sums[j].copy(), counts[j]))
                    if zquery:
                        tok_out["z_i8"][i][put] = data["z_i8"][take]
                        if sym_pssm:
                            tok_out["q_dm_i8"][i][put] = data["q_dm_i8"][take]
                            tok_out["q_dp_i8"][i][put] = data["q_dp_i8"][take]
                    if codes:
                        for key in ("p3_vq", "tok_pq4"):
                            tok_out[key][i][put] = data[key][take]
        if need_pooled:
            denom = np.zeros(nrec, np.float32)
            for i, st, row, count in sorted(parts, key=lambda p: p[:2]):
                pool[i] += row
                denom[i] += count
            pool /= np.maximum(denom[:, None], 1.0)
            pool /= np.maximum(np.linalg.norm(pool, axis=1, keepdims=True), 1e-6)
            if want_mid_pool and tok_out is not None:
                mid_pool = np.zeros((nrec, WIDTH), np.float32)
                for i, st, row, _ in sorted(mid_parts, key=lambda p: p[:2]):
                    mid_pool[i] += row
                mid_pool /= np.maximum(denom[:, None], 1.0)
                mid_pool[denom <= 0.0] = 0.0
                tok_out["mid_pooled"] = mid_pool
        if need_sub:
            total = np.zeros((n_sub_out, WIDTH), np.float32)
            size = np.zeros(n_sub_out, np.float32)
            for i, st, slot, count, val in sorted(pieces, key=lambda p: p[:2]):
                total[slot] += val
                size[slot] += count
            total /= np.maximum(size[:, None], 1.0)
            total /= np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-6)
            if want_mid_pool and tok_out is not None:
                mid_total = np.zeros((n_sub_out, WIDTH), np.float32)
                for i, st, slot, _, val in sorted(mid_pieces, key=lambda p: p[:2]):
                    mid_total[slot] += val
                mid_total /= np.maximum(size[:, None], 1.0)
                mid_total[size <= 0.0] = 0.0
                tok_out["mid_sub_pooled"] = mid_total
            pool = (pool, total, size > 0)
        out = (t1, t2, conf, aa, pool)
        return (*out, profiles) if need_3di_prof else out
