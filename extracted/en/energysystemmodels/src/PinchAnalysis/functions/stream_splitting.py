# -*- coding: utf-8 -*-
"""Division de flux et conception depuis le pincement pour la méthode graphique (ajout du
13/12/2026, demandes de Zoheir : « appliquer strictement la méthode graphique » de la
littérature, sans régression sur les cas qui n'en ont pas besoin).

Méthode du pincement (Pinch Design Method), Linnhoff & Hindmarsh (1983), Chem. Eng. Sci.
38(5):745-763 ; Kemp (2007), *Pinch Analysis and Process Integration*, 2e éd., ch. 4 :

1. le réseau est conçu de part et d'autre du pincement, EN PARTANT du pincement ;
2. au pincement, règle du NOMBRE (au-dessus N_chaud ≤ N_froid, en dessous
   N_froid ≤ N_chaud) et règle des CP (au-dessus CP_chaud ≤ CP_froid, en dessous
   CP_chaud ≥ CP_froid) ; quand elles échouent, un flux est DIVISÉ ;
3. chaque appariement est poussé au maximum pour « cocher » (tick-off) un des deux flux ;
4. loin du pincement, les appariements se placent en série, chaque flux pouvant avoir
   plusieurs échangeurs, avec ΔT ≥ ΔTmin à chaque bout ; ce qui reste va aux utilités.

Deux constructions, toutes deux de cette méthode :

* `single_split_design` : division à UN niveau au pincement (le flux seul de son type,
  partagé en une branche par partenaire, branches parties du pincement, remélangées à
  leur température de sortie) ;
* `series_design` : quand cette division n'est pas faisable (cas à 7 courants de Zoheir
  à ΔTmin 5 K : 56,7 kW/K de branches nécessaires pour 50), appariements EN SÉRIE en
  partant du pincement : le front du flux froid (au-dessus) monte depuis le pincement ;
  il est apparié au flux chaud dont le bout froid est le plus proche du pincement ; la
  charge est celle qui coche un des deux flux (tick-off), limitée par ΔTmin au bout
  chaud quand CP_chaud > CP_froid, et réduite si l'ANALYSE DU PROBLÈME RESTANT
  (Linnhoff & Hindmarsh 1983 ; Kemp 2007, §4.5) montre qu'elle ferait perdre la cible
  MER du côté. Symétrique en dessous.

`series_design(..., pinch_matches=True)` (boucle C4, 13/12/2026) : avant la série, les
flux qui touchent le pincement sont appariés en respectant la règle des CP (division
si nécessaire, `_pinch_matches`), de même à chaque pincement LOCAL où la série se
bloque, avec deux répartitions des CP (« prorata », « exact » + branche libre), la
plus récupératrice étant retenue. Mesuré sur les 15 cas de test : tous à la cible MER
(9SP et Yang Ex3 : 72 580 kW, 33 échangeurs ; Huang Ex3 : 10 035 kW, 8 échangeurs),
sauf Yang 2025 Ex4 à 0,13 kW près (8 échangeurs de moins de 0,5 kW, que la sortie de
`graphical_hen_design` écarte).

Températures : décalées (``STi``/``STo``, ±``dTmin2``) pour la construction, réelles
(``HS_Ti``…) dans la sortie, comme `Two_flow_pinch_analysis`.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

_TOL = 1e-9
_RPA_TOL = 1e-9  # tolérance relative de l'analyse du problème restant
_Q_MIN = 1e-2  # kW : sous ce seuil, un coup de la conception en série est écarté


def rules_fail(side_df: pd.DataFrame, combinations: pd.DataFrame, side: str) -> bool:
    """Vrai si la règle du nombre ou la règle des CP échoue de ce côté du pincement."""
    df = _clean(side_df)
    n_h = int((df["StreamType"] == "HS").sum())
    n_c = int((df["StreamType"] == "CS").sum())
    if n_h == 0 or n_c == 0:
        return False
    if side == "above" and n_h > n_c:
        return True
    if side == "below" and n_c > n_h:
        return True
    return combinations is None or combinations.empty


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["STi"] - df["STo"]).abs() > _TOL]


def _lmtd(dt1: float, dt2: float) -> float:
    if dt1 <= 0 or dt2 <= 0:
        return float("nan")
    if math.isclose(dt1, dt2):
        return float(dt1)
    return float((dt1 - dt2) / math.log(dt1 / dt2))


def _exchanger(hot: dict, cold: dict, h_sti: float, h_sto: float, c_sti: float, c_sto: float,
               q: float, h_cp: float, c_cp: float, split: bool, side: str) -> dict:
    d_h, d_c = float(hot["dTmin2"]), float(cold["dTmin2"])
    dtlm = _lmtd(h_sti + d_h - (c_sto - d_c), h_sto + d_h - (c_sti - d_c))
    return {
        "HS_id": int(hot["id"]), "HS_name": str(hot["name"]), "HS_mCp": float(hot["mCp"]),
        "HS_Ti": h_sti + d_h, "HS_To": h_sto + d_h, "HS_STi": h_sti, "HS_STo": h_sto,
        "CS_id": int(cold["id"]), "CS_name": str(cold["name"]), "CS_mCp": float(cold["mCp"]),
        "CS_Ti": c_sti - d_c, "CS_To": c_sto - d_c, "CS_STi": c_sti, "CS_STo": c_sto,
        "HeatExchanged": float(q), "delta_tlm": dtlm,
        "UA": float(q / dtlm) if np.isfinite(dtlm) and dtlm > 0 else float("nan"),
        "HS_branch_mCp": float(h_cp), "CS_branch_mCp": float(c_cp), "split": bool(split),
        "Location": side,
    }


def _pinch_matches(ups: list, dns: list, pin: float, penalised, pieces: list,
                   alloc: str = "prorata") -> bool:
    """Appariements AU PINCEMENT avec la règle des CP (Linnhoff & Hindmarsh 1983 ; Kemp
    2007, §4.3) : chaque flux « dn » qui touche le pincement (au-dessus : chaud, en
    dessous : froid) est apparié à un flux « up » du pincement de CP au moins égal ; ses
    CP sont répartis sur les capacités des « up » (le plus petit « up » qui le contient
    entier, sinon division du « dn » sur les plus grands). Un « up » apparié à plusieurs
    branches est divisé à son tour, au prorata (CP de branche ≥ CP du « dn », l'écart
    s'ouvre en s'éloignant du pincement). Les branches deviennent des éléments à part
    entière de la suite de la construction ; chaque appariement du pincement coche un
    des deux, sous l'analyse du problème restant (`penalised`). Modifie ``ups``,
    ``dns`` et ``pieces`` en place ; rend vrai si un appariement a été fait.

    ``alloc`` : ``"prorata"`` donne tout le CP d'un « up » à ses branches appariées ;
    ``"exact"`` donne à chaque branche le CP de son partenaire et laisse le reste du
    « up » en branche LIBRE pour la suite (Huang 2012 Ex3 en dessous du pincement :
    H2 doit aussi chauffer C1 et C4, que rien d'autre n'atteint).

    ``pin`` est le pincement, ou un pincement LOCAL de la suite de la construction : la
    température où les fronts se rejoignent quand aucun appariement en série n'est plus
    possible sans enfreindre la règle des CP (9SP en dessous du pincement : H4,
    400 kW/K, entre à 159,5 °C décalés, là où arrivent les fronts de C4 et de C5)."""
    # 1e-4 K : les fronts issus d'une bissection tombent à quelques 1e-6 K du pincement ;
    # ΔT peut alors manquer ΔTmin de cet ordre (9SP : 2e-6 K), écart DÉCLARÉ
    near = lambda it: abs(it["cur"] - pin) < 1e-4 and it["hi"] - it["cur"] > _TOL  # noqa: E731
    pu = [u for u in ups if near(u)]
    pdn = [d for d in dns if near(d)]
    if not pu or not pdn:
        return False
    cap = {id(u): u["cp"] for u in pu}
    pairs: list[tuple[dict, dict, float]] = []
    for d in sorted(pdn, key=lambda it: -it["cp"]):
        need = d["cp"]
        fits = [u for u in pu if cap[id(u)] >= need * (1 - 1e-12)]
        if fits:
            u = min(fits, key=lambda it: cap[id(it)])
            pairs.append((d, u, need))
            cap[id(u)] -= need
            continue
        for u in sorted(pu, key=lambda it: -cap[id(it)]):
            x = min(need, cap[id(u)])
            if x <= 1e-9:
                continue
            pairs.append((d, u, x))
            cap[id(u)] -= x
            need -= x
            if need <= 1e-9:
                break
    assigned: dict[int, float] = {}
    for d, u, x in pairs:
        assigned[id(u)] = assigned.get(id(u), 0.0) + x

    def branch(it: dict, cp: float, lst: list) -> dict:
        if abs(cp - it["cp"]) <= 1e-12 * it["cp"]:
            return it  # pas de division : le flux entier
        b = dict(it, cp=cp, branch=True)
        lst.append(b)
        return b

    split_items = []
    matches = []
    for d, u, x in pairs:
        db = branch(d, x, dns)
        ub = branch(u, (x if alloc == "exact" else u["cp"] * x / assigned[id(u)]), ups)
        matches.append((ub, db))
        for it, b in ((d, db), (u, ub)):
            if b is not it:
                split_items.append(it)
    if alloc == "exact":  # reste du « up » : branche libre
        for u in pu:
            left = u["cp"] - assigned.get(id(u), 0.0)
            if assigned.get(id(u)) and left > 1e-9 * u["cp"]:
                ups.append(dict(u, cp=left, branch=True))
                if not any(it is u for it in split_items):
                    split_items.append(u)
    for it in split_items:  # le flux divisé est remplacé par ses branches
        for lst in (ups, dns):
            if any(o is it for o in lst):
                lst[:] = [o for o in lst if o is not it]
    made = False
    for ub, db in matches:
        q = min(db["cp"] * (db["hi"] - db["cur"]), ub["cp"] * (ub["hi"] - ub["cur"]))
        if q <= 1e-9:
            continue
        if penalised((ub, db, q)):
            lo_q, hi_q = 0.0, q
            for _ in range(80):
                mid = (lo_q + hi_q) / 2
                if penalised((ub, db, mid)):
                    hi_q = mid
                else:
                    lo_q = mid
            q = lo_q
        if q <= _Q_MIN:
            continue
        pieces.append((ub, db, ub["cur"], ub["cur"] + q / ub["cp"], db["cur"], db["cur"] + q / db["cp"], q))
        ub["cur"] += q / ub["cp"]
        db["cur"] += q / db["cp"]
        made = True
    return made


def series_design(side_df: pd.DataFrame, pinch: float, side: str, pinch_matches: bool = False):
    """Voir `_series_design` ; avec ``pinch_matches``, les deux répartitions des
    appariements au pincement (``"prorata"`` puis ``"exact"``) sont construites et la
    plus récupératrice est retenue (à égalité : la première)."""
    if not pinch_matches:
        return _series_design(side_df, pinch, side, False)
    best = None
    for alloc in ("prorata", "exact"):
        res = _series_design(side_df, pinch, side, True, alloc)
        q = sum(e["HeatExchanged"] for e in res[0])
        if best is None or q > best[0] + 1e-6:
            best = (q, res)
    return best[1]


def _series_design(side_df: pd.DataFrame, pinch: float, side: str, pinch_matches: bool = False,
                   alloc: str = "prorata"):
    """Appariements en série en partant du pincement (voir l'en-tête du module).

    Rend (échangeurs, flux restants du côté). Au-dessus, le « front » d'un froid est sa
    température atteinte, le « bas » d'un chaud la température jusqu'où il a été
    refroidi ; tout part du pincement. En dessous, construction miroir (températures
    changées de signe, chauds et froids échangés), puis retour aux conventions.
    """
    df = _clean(side_df)
    recs = df.to_dict("records")
    sgn = 1.0 if side == "above" else -1.0
    # au-dessus : « up » = froids (montent depuis le pincement), « dn » = chauds ;
    # en dessous : « up » = chauds (descendent depuis le pincement, en -T ils montent)
    up_type, dn_type = ("CS", "HS") if side == "above" else ("HS", "CS")
    ups, dns = [], []
    for r in recs:
        a, b = sorted((sgn * float(r["STi"]), sgn * float(r["STo"])))
        item = {"rec": r, "lo": a, "hi": b, "cp": float(r["mCp"]), "cur": a}
        (ups if r["StreamType"] == up_type else dns).append(item)
    def deficit(extra=None) -> float:
        """Cible du problème restant (Linnhoff & Hindmarsh 1983, « remaining problem
        analysis ») : utilité du côté encore nécessaire avec les segments restants,
        par la table du problème (températures décalées, donc ΔTmin = 0 ici)."""
        segs = []
        for it in ups + dns:
            lo = it["cur"]
            if extra is not None and it is extra[0]:
                lo += extra[2] / it["cp"]
            if extra is not None and it is extra[1]:
                lo += extra[2] / it["cp"]
            if it["hi"] - lo > _TOL:
                segs.append((lo, it["hi"], it["cp"], it in dns))
        ts = sorted({t for g in segs for t in g[:2]}, reverse=True)
        cum, worst = 0.0, 0.0
        for t1, t0 in zip(ts, ts[1:]):
            net = sum((cp if gives else -cp) for lo, hi, cp, gives in segs
                      if lo <= t0 + _TOL and hi >= t1 - _TOL)
            cum += net * (t1 - t0)
            worst = min(worst, cum)
        # (utilité du type « up », utilité de l'autre type) : au-dessus (Qh, Qc), en
        # dessous (Qc, Qh) ; les deux doivent rester à leur cible
        return -worst, cum - worst

    target = deficit()

    def penalised(extra) -> bool:
        # tolérance FIXE sur la cible (jamais l'état courant : la référence glisserait
        # d'un coup à l'autre) ; 1e-7 relatif couvre le résidu des bissections
        a, b = deficit(extra)
        tol = _RPA_TOL * (1.0 + target[0] + target[1])
        return a > target[0] + tol or b > target[1] + tol

    def snap(it: dict) -> None:
        """Une tranche résiduelle de moins de 1e-6 K est cochée (bissection) ; seulement
        avec ``pinch_matches`` (le chemin publié reste identique au bit près)."""
        if pinch_matches and 0.0 < it["hi"] - it["cur"] < 1e-6:
            it["cur"] = it["hi"]

    pieces = []
    if pinch_matches:
        _pinch_matches(ups, dns, sgn * float(pinch), penalised, pieces, alloc)
    # chemin publié (sans ``pinch_matches``) : plafond et seuil d'origine, au bit près
    n_iter = (200 * (len(ups) + 1) * (len(dns) + 1) + 1000 if pinch_matches
              else 20 * (len(ups) + 1) * (len(dns) + 1) + 100)
    q_min = _Q_MIN if pinch_matches else 1e-6
    for _ in range(n_iter):
        live_up = [u for u in ups if u["hi"] - u["cur"] > _TOL]
        live_dn = [d for d in dns if d["hi"] - d["cur"] > _TOL]
        cand = sorted(((u, d) for u in live_up for d in live_dn if d["cur"] >= u["cur"] - 1e-6),
                      key=lambda c: (c[0]["cur"], c[1]["cur"], c[1]["hi"]))
        done = False
        for u, d in cand:
            q_lim = [d["cp"] * (d["hi"] - d["cur"]), u["cp"] * (u["hi"] - u["cur"])]
            if d["cp"] > u["cp"] * (1 + 1e-12):  # l'écart se resserre vers l'autre bout
                if pinch_matches and d["cur"] - u["cur"] < 1e-3:
                    continue  # règle des CP violée à un pincement local : division plus bas
                q_lim.append((d["cur"] - u["cur"]) / (1.0 / u["cp"] - 1.0 / d["cp"]))
            q = max(0.0, min(q_lim))
            if q <= 1e-9:
                continue
            if penalised((u, d, q)):  # tick-off complet interdit : réduire
                lo_q, hi_q = 0.0, q
                for _ in range(80):
                    mid = (lo_q + hi_q) / 2
                    if penalised((u, d, mid)):
                        hi_q = mid
                    else:
                        lo_q = mid
                q = lo_q
            if q <= q_min:  # coup négligeable : candidat suivant (sinon boucle de micro-pas)
                continue
            pieces.append((u, d, u["cur"], u["cur"] + q / u["cp"], d["cur"], d["cur"] + q / d["cp"], q))
            u["cur"] += q / u["cp"]
            d["cur"] += q / d["cp"]
            snap(u)
            snap(d)
            done = True
            break
        if not done:
            # pincement LOCAL : les fronts se rejoignent et la règle des CP bloque la
            # série ; on y divise comme au pincement (voir `_pinch_matches`)
            if pinch_matches and live_up and _pinch_matches(
                    ups, dns, min(u["cur"] for u in live_up), penalised, pieces, alloc):
                continue
            break
    # fusion des morceaux successifs d'un même appariement (même échangeur en série)
    merged: list[list] = []
    for p in pieces:
        if merged:
            m = merged[-1]
            if m[0] is p[0] and m[1] is p[1] and abs(m[3] - p[2]) < 1e-9 and abs(m[5] - p[4]) < 1e-9:
                m[3], m[5], m[6] = p[3], p[5], m[6] + p[6]
                continue
        merged.append(list(p))
    exchangers = []
    for u, d, u0, u1, d0, d1, q in merged:
        # retour aux températures décalées réelles du côté
        if side == "above":
            hot, cold = d["rec"], u["rec"]
            h_sti, h_sto, c_sti, c_sto = d1, d0, u0, u1
        else:
            hot, cold = u["rec"], d["rec"]
            h_sti, h_sto, c_sti, c_sto = -u0, -u1, -d1, -d0
        hb, cb = (d, u) if side == "above" else (u, d)
        exchangers.append(_exchanger(hot, cold, h_sti, h_sto, c_sti, c_sto, q,
                                     float(hb["cp"]), float(cb["cp"]),
                                     bool(u.get("branch") or d.get("branch")), side))
    rest = []
    for it in ups + dns:
        if it["hi"] - it["cur"] > _TOL:
            r = dict(it["rec"])
            r["mCp"] = it["cp"]  # branche : son CP (identique au flux s'il n'est pas divisé)
            a, b = sorted((sgn * it["cur"], sgn * it["hi"]))
            # chaud : STi = haut, STo = bas ; froid : STi = bas, STo = haut
            r["STi"], r["STo"] = ((b, a) if r["StreamType"] == "HS" else (a, b))
            k = 1.0 if r["StreamType"] == "HS" else -1.0
            r["Ti"], r["To"] = r["STi"] + k * r["dTmin2"], r["STo"] + k * r["dTmin2"]
            if "delta_H" in r:
                r["delta_H"] = r["mCp"] * (r["STi"] - r["STo"])
            rest.append(r)
    rest_df = pd.DataFrame(rest, columns=side_df.columns) if rest else side_df.iloc[0:0].copy()
    return exchangers, rest_df.reset_index(drop=True)


def single_split_design(side_df: pd.DataFrame, pinch: float, side: str):
    """Division à UN niveau (Linnhoff & Hindmarsh 1983) : le flux seul de son type de ce
    côté (le froid au-dessus, le chaud en dessous) est partagé en une branche par
    partenaire ; chaque branche part du pincement (ou de l'entrée du flux si elle est
    plus loin), chaque partenaire est entièrement « coché » (tick-off), et les branches
    se remélangent à leur température de sortie.

    CP des branches : le minimum qui tient ΔTmin au bout chaud (au-dessus) ou froid (en
    dessous), puis le reste réparti au prorata des charges ; somme = CP du flux.
    Rend ``None`` si ce schéma n'est pas faisable (la conception en série depuis le
    pincement, `series_design`, prend alors le relais), sinon (échangeurs, flux restants).
    """
    df = _clean(side_df)
    split_type, part_type = ("CS", "HS") if side == "above" else ("HS", "CS")
    sp = df[df["StreamType"] == split_type]
    parts = df[df["StreamType"] == part_type]
    if len(sp) != 1 or parts.empty:
        return None
    j = sp.iloc[0].to_dict()
    cp = float(j["mCp"])
    lo_j, hi_j = sorted((float(j["STi"]), float(j["STo"])))
    t0 = lo_j if side == "above" else hi_j  # bout pincement du flux divisé
    need, q = [], []
    for i in parts.to_dict("records"):
        lo, hi = sorted((float(i["STi"]), float(i["STo"])))
        qi = float(i["mCp"]) * (hi - lo)
        if side == "above":
            room, ok = hi - t0, lo >= t0 - _TOL  # froid ≤ chaud décalé aux deux bouts
        else:
            room, ok = t0 - lo, hi <= t0 + _TOL
        if not ok or room <= _TOL:
            return None
        need.append(qi / room)
        q.append(qi)
    if sum(need) > cp * (1 + 1e-12):
        return None
    if sum(q) > cp * (hi_j - lo_j) + 1e-6:  # plus de chaleur que le flux n'en échange
        return None
    extra = cp - sum(need)
    tot = sum(q)
    cps = [n + extra * qi / tot for n, qi in zip(need, q)]
    exchangers = []
    for i, cpk, qi in zip(parts.to_dict("records"), cps, q):
        lo, hi = sorted((float(i["STi"]), float(i["STo"])))
        if side == "above":
            h_sti, h_sto, c_sti, c_sto = hi, lo, t0, t0 + qi / cpk
            hot, cold, h_cp, c_cp = i, j, float(i["mCp"]), cpk
        else:
            h_sti, h_sto, c_sti, c_sto = t0, t0 - qi / cpk, lo, hi
            hot, cold, h_cp, c_cp = j, i, cpk, float(i["mCp"])
        d_h, d_c = float(hot["dTmin2"]), float(cold["dTmin2"])
        dtlm = _lmtd(h_sti + d_h - (c_sto - d_c), h_sto + d_h - (c_sti - d_c))
        exchangers.append({
            "HS_id": int(hot["id"]), "HS_name": str(hot["name"]), "HS_mCp": float(hot["mCp"]),
            "HS_Ti": h_sti + d_h, "HS_To": h_sto + d_h, "HS_STi": h_sti, "HS_STo": h_sto,
            "CS_id": int(cold["id"]), "CS_name": str(cold["name"]), "CS_mCp": float(cold["mCp"]),
            "CS_Ti": c_sti - d_c, "CS_To": c_sto - d_c, "CS_STi": c_sti, "CS_STo": c_sto,
            "HeatExchanged": qi, "delta_tlm": dtlm,
            "UA": float(qi / dtlm) if np.isfinite(dtlm) and dtlm > 0 else float("nan"),
            "HS_branch_mCp": h_cp, "CS_branch_mCp": c_cp, "split": len(q) > 1, "Location": side,
        })
    # remélange : température de mélange du flux divisé, reste = utilité
    t_mix = t0 + tot / cp if side == "above" else t0 - tot / cp
    rest = side_df.iloc[0:0].copy()
    if (side == "above" and hi_j > t_mix + _TOL) or (side == "below" and lo_j < t_mix - _TOL):
        r = dict(j)
        r["STi"], r["STo"] = ((t_mix, hi_j) if side == "above" else (t_mix, lo_j))
        sgn = -1.0 if split_type == "CS" else 1.0
        r["Ti"], r["To"] = r["STi"] + sgn * r["dTmin2"], r["STo"] + sgn * r["dTmin2"]
        if "delta_H" in r:
            r["delta_H"] = r["mCp"] * (r["STi"] - r["STo"])
        rest = pd.DataFrame([r], columns=side_df.columns)
    return exchangers, rest.reset_index(drop=True)


def split_design(side_df: pd.DataFrame, pinch: float, side: str, pinch_matches: bool = False):
    """Division à un niveau au pincement si elle est faisable, sinon appariements en
    série depuis le pincement (`series_design`) ; ``pinch_matches`` : appariements au
    pincement avec la règle des CP d'abord (`_pinch_matches`)."""
    res = single_split_design(side_df, pinch, side)
    if res is not None:
        return res
    return series_design(side_df, pinch, side, pinch_matches=pinch_matches)
