# -*- coding: utf-8 -*-
"""Reacteur PARFAITEMENT AGITE continu (CSTR) en phase LIQUIDE, isotherme :
equivalent du bloc « RCSTR » des simulateurs de procedes (T et P imposees,
phase valide « liquide seule », volume de reaction impose).

    Inlets (1..n)  --->  [  V, T, P imposes, melange parfait  ]  --->  Outlet

Bilans (regime permanent, ecoulement parfaitement melange) sur les
avancements xi_j (mol/s), une inconnue par reaction :

    F_i   = F0_i + sum_j nu_ij xi_j
    xi_j  = V r_j(C)          r_j = A_j exp(-E_j / (R T)) prod_i C_i^(n_ij)
    C_i   = F_i / Qv          Qv  = (sum_i F_i) v_L(T, P, x)
    Q     = H_out(T, P, liquide) - sum_k H_in,k

Unites SI : F en mol/s, C en mol/m3, r en mol/(m3.s), E en J/mol, A dans
l'unite qui rend r en mol/(m3.s) (m3/(mol.s) pour un ordre global 2 ; une
constante publiee en m3/(kmol.s) se divise par 1 000).

PROPRIETES : delegation (invariant n.6) a `thermo`, equation d'etat cubique
choisie par l'utilisateur (``eos = 'SRK'`` Soave 1972, ou ``'PR'``), kij = 0 :
volume molaire du LIQUIDE (racine liquide, sans translation de volume) et
enthalpies reelles H = Hf_gaz(298,15 K) [chemicals] + integrale de cp gaz
parfait + ecart a l'idealite de l'equation d'etat. Chaque alimentation est
flashee (T, P) pour connaitre sa phase ; la sortie est calculee en liquide
et un flash (T, P) VERIFIE qu'elle l'est : si le melange de sortie bout,
le calcul est refuse (invariant n.2), pas force.

NON TRAITES (declares) : mode adiabatique ou a duree de sejour imposee
(T imposee seule), phase vapeur ou diphasique dans le reacteur, cinetique
autre qu'en loi de puissance, equilibre chimique.

RESOLUTION : hybride de Powell (`scipy.optimize.root`) depuis des avancements
nuls ; s'il echoue (reaction rapide), la solution est suivie depuis un volume
minuscule jusqu'au volume demande.

STATUT MESURE : apres resolution,
le residu relatif des bilans max_j |xi_j - V r_j| / sum F0 et l'ecart de bilan
atomique sont calcules ; `status` vaut 'converged' s'ils sont sous `tol`,
'not_converged' sinon.

VALIDATION
----------
Al-Malah, *Aspen Plus: Chemical Engineering Applications*, Wiley 2017,
ch. 15 p. 410-420 (cinetique d'ethylbenzene citee de Luyben) : 0,1 kmol/s
d'ethylene + 0,2 kmol/s de benzene, RCSTR de 60 m3 a 400 K et 15 bar,
liquide seul, PSRK. Aspen (Fig. 15.11 p. 416) : sortie B 0,113, E 0,013,
EB 0,087, DEB < 0,001 kmol/s ; 0,028 m3/s ; conversion de l'ethylene 0,87 ;
puissance -8,08292 MW (Fig. 15.19, eq. 15.10 p. 420).
`test/ThermodynamicCycles/AlMalah/test_aspen_al_malah_ch15_cstr_ethylbenzene.py` :
avec SRK (kij = 0) : B 0,1125, E 0,01248, EB 0,0875 kmol/s, 0,02739 m3/s,
X = 0,8752, Q = -8,185 MW (+1,3 %). Le PSRK d'Aspen (regle de melange UNIFAC,
alpha de Mathias-Copeman, parametres non publies) n'est pas reproduit ;
l'ecart de puissance vient des enthalpies d'alimentation (benzene liquide
+0,5 %, ethylene +0,1 %). DOCUMENTE, NON CORRIGE.
"""
from __future__ import annotations

import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite

CITATION = cite('al_malah_2017', chapter='15', page='410-420',
                note="RCSTR liquide, ethylbenzene (cinetique de Luyben)")
CITATION_SRK = cite('soave_1972', note="equation d'etat SRK (volume et enthalpie du liquide)")
R = 8.314462618          # J/(mol.K), valeur exacte du SI
EOS = ('SRK', 'PR')


class StirredTankSpecificationError(ValueError):
    """Specification du reacteur refusee (invariant n.2)."""


class Object:
    INTERFACE = {'titre': 'Réacteur parfaitement agité (CSTR)', 'entrees': ['Inlets'], 'sorties': ['Outlet'], 'parametres': [{'k': 'species', 'l': 'Espèces', 'u': '', 'defaut': None}, {'k': 'reactions', 'l': 'Réactions (stœchiométrie, ordres, A, E)', 'u': '', 'defaut': None}, {'k': 'volume', 'l': 'Volume réactionnel', 'u': 'm³', 'defaut': None}, {'k': 'T', 'l': 'Température imposée', 'u': 'K', 'defaut': None}, {'k': 'P', 'l': 'Pression imposée', 'u': 'Pa', 'defaut': None}], 'choix': [{'k': 'eos', 'l': "Équation d'état", 'options': ['SRK', 'PR'], 'defaut': None}], 'resultats': [{'k': 'conversion', 'l': 'Conversion du réactif principal', 'u': ''}, {'k': 'Q_W', 'l': 'Chaleur reçue par le réacteur', 'u': 'W'}, {'k': 'residence_time', 'l': 'Temps de séjour', 'u': 's'}, {'k': 'Qv_out', 'l': 'Débit volumique de sortie', 'u': 'm³/s'}, {'k': 'extents', 'l': 'Avancements des réactions', 'u': 'mol/s'}, {'k': 'status', 'l': 'Statut de convergence', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlets = [FluidPort()]
        self.Outlet = FluidPort()

        # --- specifications (aucun defaut physique)
        self.species = None
        self.reactions = None     # [{'nu': {sp: c}, 'orders': {sp: n}, 'A': .., 'E': J/mol}]
        self.volume = None        # m3, volume de liquide reactionnel
        self.T = None             # K, temperature imposee
        self.P = None             # Pa, pression imposee
        self.eos = None           # 'SRK' ou 'PR'
        self.Hf_override = None   # {espece: J/mol}

        # --- resultats
        self.F_in_mol = self.F_out_mol = None
        self.extents = None       # mol/s, une valeur par reaction
        self.conversion = None    # du premier reactif de la premiere reaction
        self.Qv_out = None        # m3/s, debit volumique du liquide de sortie
        self.residence_time = None
        self.concentrations = None  # mol/m3
        self.feed_phases = None   # phase de chaque alimentation ('l', 'g', 'l/g')
        self.Q_W = None           # W, recu par le reacteur (< 0 : chaleur evacuee)
        self.residual = None
        self.atom_balance_error = None
        self.status = 'unknown'

    # ------------------------------------------------------------------
    def _verifier(self):
        for nom in ('species', 'reactions', 'volume', 'T', 'P', 'eos'):
            if getattr(self, nom) is None:
                raise StirredTankSpecificationError("%s non renseigne." % nom)
        if self.eos not in EOS:
            raise StirredTankSpecificationError("eos %r inconnue ; admises : %s" % (self.eos, EOS))
        for nom in ('volume', 'T', 'P'):
            if not getattr(self, nom) > 0:
                raise StirredTankSpecificationError("%s doit etre > 0." % nom)
        if not self.Inlets:
            raise StirredTankSpecificationError("aucune alimentation.")
        for j, r in enumerate(self.reactions):
            if r.get('kinetics', 'power_law') != 'power_law':
                raise StirredTankSpecificationError(
                    "reaction %d : seule la loi de puissance est traitee." % j)
            for cle in ('nu', 'orders', 'A', 'E'):
                if cle not in r:
                    raise StirredTankSpecificationError("reaction %d : %s manquant." % (j, cle))
            for s in list(r['nu']) + list(r['orders']):
                if s not in self.species:
                    raise StirredTankSpecificationError(
                        "reaction %d : espece %r absente de species." % (j, s))

    def calculate(self, tol=1e-8):
        import numpy as np
        from chemicals import Hfg, simple_formula_parser
        from scipy.optimize import root
        from thermo import (CEOSGas, CEOSLiquid, ChemicalConstantsPackage, FlashVL,
                            PRMIX, SRKMIX)

        self._verifier()
        sp = list(self.species)
        n = len(sp)
        const, corr = ChemicalConstantsPackage.from_IDs(sp)
        hf = list(const.Hfgs)
        for k, s in enumerate(sp):
            if self.Hf_override and s in self.Hf_override:
                hf[k] = float(self.Hf_override[s])
            elif hf[k] is None:
                hf[k] = Hfg(const.CASs[k])
            if hf[k] is None:
                raise StirredTankSpecificationError("enthalpie de formation inconnue pour %s." % s)
        mw = np.array(const.MWs) / 1000.0          # kg/mol
        eos = SRKMIX if self.eos == 'SRK' else PRMIX
        kw = dict(eos_kwargs=dict(Tcs=const.Tcs, Pcs=const.Pcs, omegas=const.omegas),
                  HeatCapacityGases=corr.HeatCapacityGases)
        liquide = CEOSLiquid(eos, **kw)
        flasher = FlashVL(const, corr, liquid=liquide, gas=CEOSGas(eos, **kw))
        T, P = float(self.T), float(self.P)

        def h_reel(etat, z):
            return etat.H() + sum(z[i] * hf[i] for i in range(n))

        # --- alimentations : debits molaires et enthalpies a leur (T, P) propres
        F0 = np.zeros(n)
        H_in = 0.0
        self.feed_phases = []
        for port in self.Inlets:
            comp = port.composition or {}
            for s in comp:
                if s not in sp:
                    raise StirredTankSpecificationError("alimentation : espece %r hors species." % s)
            x = np.array([comp.get(s, 0.0) for s in sp], dtype=float)
            if x.sum() <= 0:
                raise StirredTankSpecificationError("alimentation sans composition.")
            x = x / x.sum()
            if port.composition_basis == 'mass':
                x = x / mw
                x = x / x.sum()
            Fk = x * float(port.F) / float(np.dot(x, mw))
            F0 += Fk
            etat = flasher.flash(T=float(port.T), P=float(port.P), zs=list(x))
            self.feed_phases.append(etat.phase.lower())
            H_in += Fk.sum() * h_reel(etat, x)

        nu = np.array([[r['nu'].get(s, 0.0) for s in sp] for r in self.reactions])
        idx = {s: i for i, s in enumerate(sp)}
        k = [float(r['A']) * math.exp(-float(r['E']) / (R * T)) for r in self.reactions]
        V = float(self.volume)
        echelle = float(F0.sum())

        def etat_sortie(xi):
            F = F0 + nu.T @ xi
            Fp = np.clip(F, 0.0, None)
            x = Fp / Fp.sum()
            Qv = Fp.sum() * liquide.to(T=T, P=P, zs=list(x)).V()
            return F, Fp / Qv, Qv

        def vitesses(C):
            return np.array([k[j] * math.prod(C[idx[e]] ** o for e, o in rx['orders'].items())
                             for j, rx in enumerate(self.reactions)])

        def residu(xi):
            return (xi - V * vitesses(etat_sortie(xi)[1])) / echelle

        def valable(xi):
            return bool(np.all(np.isfinite(xi)) and np.max(np.abs(residu(xi))) < tol
                        and min((F0 + nu.T @ xi).min(), 0.0) / echelle >= -tol)

        def residu_fige(xi, vol, Qv):
            """Bilans a debit volumique de sortie fige."""
            return (xi - vol * vitesses(np.clip(F0 + nu.T @ xi, 0.0, None) / Qv)) / echelle

        def par_volumes_croissants():
            """Avancements suivis depuis un reacteur minuscule (reaction presque
            nulle) jusqu'au volume V : Powell part toujours pres de la solution.
            Le debit volumique est fige pendant la montee, puis corrige jusqu'a
            stabilite. None si un pas devient negligeable."""
            Qv, xi = etat_sortie(np.zeros(len(self.reactions)))[2], None
            for _ in range(50):
                if xi is None:
                    xi, lnv, pas = np.zeros(len(self.reactions)), math.log(1e-6), 1.0
                else:
                    lnv, pas = -1e-9, 1.0             # meme volume, debit corrige
                while lnv < 0.0:
                    cible = min(lnv + pas, 0.0)
                    x = root(residu_fige, xi, args=(V * math.exp(cible), Qv), method='hybr', tol=1e-14).x
                    if (np.max(np.abs(residu_fige(x, V * math.exp(cible), Qv))) < tol
                            and min((F0 + nu.T @ x).min(), 0.0) / echelle >= -tol):
                        xi, lnv, pas = x, cible, min(1.5 * pas, 2.0)
                    else:
                        pas *= 0.5
                        if pas < 1e-10:
                            return None
                Qv_new = etat_sortie(xi)[2]
                if abs(Qv_new / Qv - 1.0) < 1e-12:
                    break
                Qv = Qv_new
            return xi

        sol = root(residu, np.zeros(len(self.reactions)), method='hybr', tol=1e-14)
        xi = sol.x
        if not valable(xi):
            # reaction rapide : depart nul trop loin, debits d'essai negatifs
            suivi = par_volumes_croissants()
            if suivi is not None:
                fin = root(residu, suivi, method='hybr', tol=1e-14).x
                xi = fin if valable(fin) else suivi
        F, C, Qv = etat_sortie(xi)
        self.residual = float(np.max(np.abs(residu(xi))))
        negatif = float(min(F.min(), 0.0)) / echelle
        if negatif < -tol:
            self.status = 'not_converged'
            raise RuntimeError("CSTR : debit de sortie negatif (%.2e) ; %s" % (negatif, sol.message))

        # --- sortie : liquide seul, verifie par un flash (T, P)
        x = F / F.sum()
        verif = flasher.flash(T=T, P=P, zs=list(x))
        if verif.VF is not None and verif.VF > 1e-9:
            raise StirredTankSpecificationError(
                "sortie diphasique a T, P imposees (V/F = %.4f) : phase liquide seule "
                "impossible." % verif.VF)
        H_out = F.sum() * h_reel(liquide.to(T=T, P=P, zs=list(x)), x)

        atomes = [simple_formula_parser(f) for f in const.formulas]
        elements = sorted({e for a in atomes for e in a})
        self.atom_balance_error = max(
            abs(sum((F[i] - F0[i]) * atomes[i].get(e, 0) for i in range(n)))
            / max(sum(F0[i] * atomes[i].get(e, 0) for i in range(n)), 1e-300)
            for e in elements)

        self.F_in_mol, self.F_out_mol, self.extents = F0, F, xi
        self.Qv_out, self.residence_time, self.concentrations = Qv, V / Qv, C
        self.Q_W = H_out - H_in
        cle = next(s for s, c in self.reactions[0]['nu'].items() if c < 0)
        kk = sp.index(cle)
        self.conversion = 1.0 - F[kk] / F0[kk] if F0[kk] > 0 else None
        # statut sur le residu MESURE (le drapeau de `root` peut signaler un
        # arret « sans progres » alors que le residu est deja au zero machine)
        ok = self.residual < tol and self.atom_balance_error < tol
        self.status = 'converged' if ok else 'not_converged'

        self.Outlet.set_composition({s: float(x[i]) for i, s in enumerate(sp)},
                                    basis='mole', P=P, F=float(np.dot(F, mw)))
        self.Outlet.T = T
        return self
