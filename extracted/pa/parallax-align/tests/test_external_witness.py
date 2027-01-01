import pytest

torch = pytest.importorskip("torch")
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from parallax import _compact as c, _host_arrays as h
from parallax.engine import format_hit_line, DEFAULT_OUTFMT_COLS, SUPPORTED_OUTFMT_COLS


def expected_rows(joined, updated, selected, profile, blocks, blk_digs, e_work, eff_max_hsps):
    n_iters = 2
    blocks_by_id = {b.block_id:i for i,b in enumerate(blocks)}
    k_work = sum(b.n_targets for b in blocks)
    def _match_bx_locus(h_item: dict, q_loci: list[dict]) -> int:
        sb_h = int(h_item.get("strand", 0))
        sq0_h = int(h_item.get("s_qstart", 0))
        sq1_h = int(h_item.get("s_qend", sq0_h + 1))
        best_li = -1; best_ov = 0
        for li_m, loc_m in enumerate(q_loci):
            if loc_m["strand"] != sb_h:
                continue
            ov = min(sq1_h, int(loc_m["s_hi"])) - max(sq0_h, int(loc_m["s_lo"]))
            if ov > best_ov:
                best_ov = ov; best_li = li_m
        return best_li

    def _merge_bx_pass2_hits(
        r1_hits_by_q: list[list[dict]],
        round_m: list[list[dict]],
        ref_q: list[int],
        loci_by_ai: list[list[dict]],
        self_digs_by_ai: list[set[tuple[int, int]]],
    ):
        """Merge Pass-2 blastx hits with per-locus isolation, Bonferroni multiplicity charge, and zero unfloored li_n < 0 leaks."""
        n_rd_f = float(n_iters)
        # At most two passes are supported. On the final pass no later
        # refinement needs another materialized copy of all finished hits.
        active = {qi: ai for ai, qi in enumerate(ref_q)}
        for qi_u in range(len(r1_hits_by_q)):
            ai_u = active.get(qi_u)
            if ai_u is None:
                yield r1_hits_by_q[qi_u]
                continue
            q_loci = loci_by_ai[ai_u]
            self_digs = self_digs_by_ai[ai_u]
            cand_hsps: list[dict] = []

            # 1. Pass-1 hits: seeds & exact self-frame keep E1 untouched; non-seeds inside updated loci pay Bonferroni n_rounds * E1;
            #    hits outside updated loci keep E1 untouched!
            for h_1 in r1_hits_by_q[qi_u]:
                if "block_id" not in h_1:
                    continue
                li_1 = _match_bx_locus(h_1, q_loci)
                if li_1 >= 0:
                    bi_1 = blocks_by_id[int(h_1["block_id"])]
                    ti_1 = int(h_1["loc_ti"])
                    d_1 = (int(blk_digs[bi_1][0][ti_1]), int(blk_digs[bi_1][1][ti_1]))
                    if d_1 in q_loci[li_1]["seed_digests"] or d_1 in self_digs:
                        cand_hsps.append(h_1)
                    else:
                        ev1_adj = min(1e300, float(h_1["evalue"]) * n_rd_f)
                        if ev1_adj <= e_work:
                            h_c = dict(h_1); h_c["evalue"] = ev1_adj
                            cand_hsps.append(h_c)
                else:
                    cand_hsps.append(h_1)

            # 2. Pass-2 hits: ONLY inside updated loci (li_n >= 0 — closes unfloored active-window loophole!),
            #    excluding seed digests & self-frame digests, charged max(n_rounds * E2, g_floor_locus)!
            for h_n in round_m[ai_u]:
                if "block_id" not in h_n:
                    continue
                li_n = _match_bx_locus(h_n, q_loci)
                if li_n < 0:
                    continue
                loc_n = q_loci[li_n]
                bi_n = blocks_by_id[int(h_n["block_id"])]
                ti_n = int(h_n["loc_ti"])
                d_n = (int(blk_digs[bi_n][0][ti_n]), int(blk_digs[bi_n][1][ti_n]))
                if d_n in loc_n["seed_digests"] or d_n in self_digs:
                    continue
                ev_fl = max(min(1e300, float(h_n["evalue"]) * n_rd_f), float(loc_n["guarantor_floor"]))
                if ev_fl <= e_work:
                    h_c = dict(h_n); h_c["evalue"] = ev_fl
                    cand_hsps.append(h_c)

            by_g: dict[int, list[dict]] = {}
            for h_x in cand_hsps:
                by_g.setdefault(int(h_x["g_ti"]), []).append(h_x)
            dedup_g: list[tuple[tuple[float, float, str], list[dict]]] = []
            for g_id, hl_g in by_g.items():
                hl_g.sort(key=lambda x: (x["evalue"], -x["bitscore"], str(x["sseqid"]), min(int(x["qstart"]), int(x["qend"]))))
                kept_g = []
                kept_ivs: list[tuple[int, int]] = []
                for h_cand in hl_g:
                    lo_c = min(int(h_cand["qstart"]), int(h_cand["qend"]))
                    hi_c = max(int(h_cand["qstart"]), int(h_cand["qend"]))
                    sp_c = max(1, hi_c - lo_c + 1)
                    if any(2 * max(0, min(hi_c, b_iv) - max(lo_c, a_iv) + 1) >= min(sp_c, max(1, b_iv - a_iv + 1)) for a_iv, b_iv in kept_ivs):
                        continue
                    kept_ivs.append((lo_c, hi_c))
                    kept_g.append(h_cand)
                    if len(kept_g) >= eff_max_hsps:
                        break
                if kept_g:
                    best_k = (float(kept_g[0]["evalue"]), -float(kept_g[0]["bitscore"]), str(kept_g[0]["sseqid"]))
                    dedup_g.append((best_k, kept_g))
            dedup_g.sort(key=lambda x: x[0])
            yield [h_x for _, hl_k in dedup_g[:k_work] for h_x in hl_k]

    return list(_merge_bx_pass2_hits(joined,updated,selected,profile['loci_by_ai'],profile['self_digs_by_ai']))


def text_of(all_rows, k_work, max_target_seqs, evalue, e_work, cols=DEFAULT_OUTFMT_COLS):
    n_hits_written = 0
    keep_lines_in_mem = True
    out_fh = None
    out_lines = []
    _compact = c
    def _emit_chunk(chained_all: list[list[dict]]):
        nonlocal n_hits_written
        if (isinstance(chained_all, _compact.Chains) and not keep_lines_in_mem
                and cols == DEFAULT_OUTFMT_COLS):
            written = chained_all.write_default(out_tsv, out_fh, float(evalue), max_targets=(int(max_target_seqs) if int(max_target_seqs) < k_work else None))
            if written is not None:
                n_hits_written += written
                return
        for qh in chained_all:
            if not qh:
                continue
            # Apply user's -e and -k output filters ONLY on emission (strict -e / -k invariance!)
            if float(evalue) < e_work:
                qh = [h for h in qh if float(h["evalue"]) <= float(evalue)]
                if not qh:
                    continue
            if int(max_target_seqs) < k_work:
                by_t: dict[int, list[dict]] = {}
                for h in qh:
                    by_t.setdefault(int(h["g_ti"]), []).append(h)
                if len(by_t) > int(max_target_seqs):
                    top_ts = sorted(by_t.items(), key=lambda kv: min((x["evalue"], -x["bitscore"], str(x["sseqid"])) for x in kv[1]))[:int(max_target_seqs)]
                    qh = [h for _, hl in top_ts for h in hl]
            qh.sort(key=lambda x: (x["evalue"], -x["bitscore"], str(x["sseqid"])))
            for h in qh:
                line = format_hit_line(h, cols)
                n_hits_written += 1
                if out_fh is not None:
                    out_fh.write(line + "\n")
                if keep_lines_in_mem:
                    out_lines.append(line)

    _emit_chunk([list(rows) for rows in all_rows])
    assert n_hits_written == len(out_lines)
    return ''.join(line+'\n' for line in out_lines).encode('utf-8')


def fixture(seed):
    rng=np.random.default_rng(seed)
    n=13
    qnames=['βq'+str(i) for i in range(n)];qlens=rng.integers(250,410,n)
    blocks=[];dig=[];end=0
    for b,count in enumerate((3,1,0,7,4)):
        names=(['aa','μθ','aa','病','%q','duplicate','duplicate','a']*count)[:count]
        ids=rng.integers(1,28,(2,count),dtype=np.uint64)
        if count:ids[:,0]=[13,6]
        off=np.r_[0,np.cumsum(rng.integers(45,280,count))].astype(np.int64)
        blocks.append(SimpleNamespace(names=names,n_targets=count,block_id=b,global_t_offset=end,t_offsets=off))
        dig.append(tuple(ids));end+=count
    def gen(inds):
        names=[qnames[i] for i in inds]; length=qlens[inds]
        joined=c.JoinedChains(len(inds),end)
        for block in blocks:
            starts=[0]; rr=[];ss=[]
            for i,q in enumerate(inds):
                part=[]
                for t in range(block.n_targets):
                    for _ in range(int(rng.integers(0,5)) if q!=0 else 0):
                        offset=int(rng.integers(0,210));t0=int(rng.integers(0,5));side=int(rng.integers(2));g=1+(t%4)
                        record=[t,2*i+side,offset,37,1,offset,2,26,t0,t0+8,9,g,9-g,1,1]
                        e=float(rng.choice([0.,1e-60,1e-4,1e-3,1e-3,1e-3,.5,1.,4.,7.]))
                        bit=float(rng.choice([1.5,2.5,15.,200.,2.5]))
                        part.append(((e,bit), record))
                for score,row in sorted(part,key=lambda x:(x[0][0],-x[0][1])):
                    rr.append(row);ss.append(score)
                starts.append(len(rr))
            joined.add(c.Chains(block,names,length,np.asarray(starts,np.int64),np.asarray(rr,np.int32).reshape(-1,15),np.asarray(ss,np.float64).reshape(-1,2)))
        return joined
    a=gen(list(range(n))); selected=[2,6,4,12,7,1,9,10]; b=gen(selected)
    prof=dict(loci_by_ai=[],self_digs_by_ai=[])
    for j,q in enumerate(selected):
        locus=lambda strand,l,r,seedset,e:dict(strand=strand,s_lo=l,s_hi=r,seed_digests=seedset,guarantor_floor=e)
        own={(13,6)} if j%2 else set();own.add((10,15))
        prof['self_digs_by_ai'].append(own)
        prof['loci_by_ai'].append([locus(0,9,92,{(14,4)},1.e-3),locus(1,21,197,{(13,6)},.3),locus(0,61,124,set(),.03)])
    return a,b,selected,prof,blocks,dig,end


def verify_table(seed, file):
    first,updated,qs,profile,blocks,raw,nt=fixture(seed)
    aa,bb=c.pack_final((first, updated),blocks)
    assert list(aa)==list(first) and list(bb)==list(updated)
    for q in range(len(first)):
        for strand in range(2):
            groups=first.skip_groups(q,strand,2,1.e-3)
            if groups is None:continue
            expected=[(x['block_id'],x['loc_ti']) for x in first[q] if x['strand']==strand and 2*x['evalue']<=1.e-3]
            assert [(block,int(t))for block,rows in groups for t in rows]==expected
    src=aa.block.digests(raw);n=rows=groups_seen=0;differences=[]
    for hsps in (0,1,2,6):
        if hsps:
            expected=expected_rows(first,updated,qs,profile,blocks,raw,10.,hsps)
            actual=h.merge_translated_hits_fast(aa,aa,bb,qs,profile,src,2,10.,nt,hsps)
        else:expected=list(first);actual=aa
        assert actual is not None and expected==list(actual),(seed,hsps)
        rows+=sum(map(len,expected));groups_seen+=1
        for k in (0,-1,1,3,8,nt):
            for threshold in (1e-3,10.):
                n+=1; want=text_of(expected,nt,k,threshold,10.)
                cols=tuple(sorted(SUPPORTED_OUTFMT_COLS))
                assert text_of(expected,nt,k,threshold,10.,cols)==text_of(actual,nt,k,threshold,10.,cols)
                with file.open('w')as f:
                    num=actual.write_default(file,f,threshold,None if k>=nt else k)
                if num is None:
                    got=text_of(actual,nt,k,threshold,10.)
                else:
                    got=file.read_bytes();assert num==len(got.splitlines())
                if got!=want:differences.append([seed,hsps,k,threshold,len(want),len(got)])
    return groups_seen,rows,n,differences


def verify_order():
    from parallax import _stream as stream
    probe = np.random.default_rng(90)
    for shifts in ((3,7), (4,16,7), (0,0,0), (27,19,17), (31,24,10), (1,29,2), (7,12,0)):
        for n in (0, 1, 2, 32769, 166147):
            fields = [probe.integers(0,1 << s, n, dtype=np.int32) for s in shifts]
            for k in fields:
                k[2::3] = k[0:n-2:3] if n>2 else []
            expected = np.lexsort(fields[::-1]); keep = np.zeros(n,dtype=bool)
            if n:
                keep[0] = True
                for f in fields:
                    keep[1:] |= np.diff(f[expected]) != 0
            for dev in (None, torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')):
                got = stream.unique_rows(tuple(fields),dev)
                np.testing.assert_array_equal(got,expected[keep])

def test_pack_and_group(tmp_path):
    verify_order()
    for i in range(12):
        g, r, n, mismatch = verify_table(i, tmp_path/'write.tsv')
        assert not mismatch, mismatch
