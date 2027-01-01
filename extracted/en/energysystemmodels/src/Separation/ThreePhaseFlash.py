# -*- coding: utf-8 -*-
"""Flash TRIPHASIQUE liquide-liquide-vapeur a T et P imposees (equivalent du
bloc « Flash3 » d'Aspen Plus) : decanteur, separateur huile-eau, extraction
a un etage.

    Inlet  --->  |FLASH3|  ---> Outlet_vapor      (vapeur, souvent nulle)
                    |  |
                    |  +------> Outlet_liquid1    (1re phase liquide)
                    +---------> Outlet_liquid2    (2e phase liquide)

Le calcul est DELEGUE a `thermo` (invariant n.6) : `FlashVLN` avec deux
phases liquides `GibbsExcessLiquid` et un gaz parfait. Le liquide suit le
modele NRTL de Renon & Prausnitz (1968, AIChE J. 14(1), eq. 13 et 19) :

    tau_ij = a_ij + b_ij / T       (T en K)
    G_ij   = exp(-alpha_ij tau_ij) , alpha_ij = alpha_ji = c_ij

forme et notation des parametres binaires d'Aspen Plus (AIJ, AJI, BIJ, BJI,
CIJ). Equilibre de phases « Psat » (gamma-phi a vapeur ideale).

AUCUN PARAMETRE PAR DEFAUT
--------------------------
Les parametres binaires sont une DONNEE (banque Aspen APV88 VLE-IG, DECHEMA,
regression de mesures) : le modele n'en invente aucun et refuse un couple
manquant (`MissingBinaryParametersError`). Un couple reellement ideal se
declare explicitement avec des zeros.

CE QUI EST MESURE, CE QUI NE L'EST PAS
--------------------------------------
* `residual` : plus grand ecart des logarithmes de fugacite d'une meme espece
  entre phases presentes (egalite des potentiels chimiques, Prausnitz) ;
  `status` vaut 'converged' si le residu et l'ecart de bilan matiere sont sous
  `tol`, 'not_converged' sinon. Rien n'est pose en dur.
* La puissance thermique du ballon n'est PAS calculee (l'enthalpie de
  l'alimentation n'est pas transportee par un port en mode composition) :
  `Q_W` reste None plutot que d'etre fabrique.

VALIDATION
----------
Al-Malah, *Aspen Plus: Chemical Engineering Applications*, Wiley 2017,
ch. 4, p. 99-105 (PDF 120-126), parametres NRTL APV88 VLE-IG de la Fig. 3.2
p. 73 ; `test/Separation/test_three_phase_flash.py` :
  * FLSH3-1, ch. 3 p. 90 (50 C, 1 atm ; 100 kg/h d'acetone-eau 50/50 +
    100 kg/h de MIBK) : FL1-H2O et FL1-MIBK de la Fig. 4.2 retrouves a
    0,002 kg/h ;
  * FLSH3-2, Fig. 4.2 p. 100 (50 C, 1 atm ; 10,177 kg/h acetone, 42,865 eau,
    1,428 + 50 MIBK) : les six debits par phase sont retrouves a 0,002 kg/h
    pres (arrondi d'affichage d'Aspen, 3 decimales) ;
  * specification de conception, Fig. 4.8 p. 105 : Aspen trouve 192,877 kg/h
    de MIBK2 pour 95 % massique d'eau ; a ce debit le modele rend 0,94994,
    et la racine exacte est 193,32 kg/h (+0,23 %), ecart de l'ordre de la
    tolerance de la specification d'Aspen (non publiee dans le livre).
"""

from __future__ import annotations

import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import registry as _refs
from ThermodynamicCycles.results_frame import build_df, finalize_df

CITATION = _refs.cite(
    'renon_prausnitz_1968', page='135-144',
    note="NRTL, tau_ij = a_ij + b_ij/T, G_ij = exp(-alpha_ij tau_ij)",
)
CITATION_VALIDATION = _refs.cite(
    'al_malah_2017', chapter='4', page='99-105',
    note="Flash3 acetone-eau-MIBK, Fig. 4.2 et 4.8 ; parametres Fig. 3.2 p. 73",
)


class MissingBinaryParametersError(ValueError):
    """Un couple de constituants n'a pas de parametres NRTL : refus explicite
    (invariant n.2), jamais de zero implicite."""


class Object:
    INTERFACE = {
        'titre': 'Flash triphasique liquide-liquide-vapeur (NRTL)',
        'entrees': ['Inlet'], 'sorties': ['Outlet_vapor', 'Outlet_liquid1', 'Outlet_liquid2'],
        'parametres': [
            {'k': 'species', 'l': 'Constituants', 'u': '-', 'defaut': None},
            {'k': 'nrtl', 'l': 'Paramètres NRTL binaires', 'u': '-', 'defaut': None},
            {'k': 'T', 'l': 'Température du flash', 'u': 'K', 'defaut': None},
            {'k': 'P', 'l': 'Pression du flash', 'u': 'Pa', 'defaut': None},
            {'k': 'key_component_liquid2', 'l': 'Constituant clé de la 2e phase liquide (sinon : la plus dense)', 'u': '-', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'vapor_fraction', 'l': 'Fraction molaire vaporisée', 'u': '-'},
            {'k': 'phase_count', 'l': 'Nombre de phases', 'u': '-'},
            {'k': 'mass_flows', 'l': 'Débits massiques par phase et espèce', 'u': 'kg/s'},
            {'k': 'mass_fractions', 'l': 'Fractions massiques par phase', 'u': '-'},
            {'k': 'mass_balance_error', 'l': 'Erreur du bilan matière', 'u': '-'},
            {'k': 'status', 'l': 'État de convergence', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet_vapor = FluidPort()
        self.Outlet_liquid1 = FluidPort()
        self.Outlet_liquid2 = FluidPort()

        # --- donnees
        self.species = None        # noms reconnus par `thermo` / `chemicals`
        self.nrtl = None           # {(i, j): (a_ij, a_ji, b_ij, b_ji, c_ij)}
        self.T = None              # K
        self.P = None              # Pa
        # constituant qui designe la 2e phase liquide (elle en est la plus
        # riche) ; None = la phase la plus DENSE
        self.key_component_liquid2 = None

        # --- resultats
        self.vapor_fraction = None     # fraction molaire vaporisee
        self.phase_count = None
        self.mass_flows = None         # {'vapor'|'liquid1'|'liquid2': {espece: kg/s}}
        self.mass_fractions = None
        self.residual = None
        self.mass_balance_error = None
        self.status = 'unknown'
        self.Q_W = None
        self.df = None

    # ------------------------------------------------------------------
    def _matrices(self, n):
        idx = {s: k for k, s in enumerate(self.species)}
        A = [[0.0] * n for _ in range(n)]
        B = [[0.0] * n for _ in range(n)]
        C = [[0.0] * n for _ in range(n)]
        vus = set()
        for (i, j), valeurs in (self.nrtl or {}).items():
            if i not in idx or j not in idx:
                raise MissingBinaryParametersError(
                    "Couple NRTL (%s, %s) : constituant absent de species %s"
                    % (i, j, self.species))
            a_ij, a_ji, b_ij, b_ji, c_ij = (float(v) for v in valeurs)
            p, q = idx[i], idx[j]
            A[p][q], A[q][p], B[p][q], B[q][p] = a_ij, a_ji, b_ij, b_ji
            C[p][q] = C[q][p] = c_ij
            vus.add(frozenset((p, q)))
        manquants = [(self.species[p], self.species[q])
                     for p in range(n) for q in range(p + 1, n)
                     if frozenset((p, q)) not in vus]
        if manquants:
            raise MissingBinaryParametersError(
                "Parametres NRTL manquants pour %s : les fournir (banque, "
                "regression) ou declarer le couple ideal avec des zeros."
                % ", ".join("(%s, %s)" % m for m in manquants))
        return A, B, C

    def _alimentation_massique(self):
        comp = self.Inlet.composition
        if not comp:
            raise ValueError("Flash3 : l'entree ne porte pas de composition "
                             "(Inlet.set_composition).")
        if self.Inlet.composition_basis != 'mass':
            raise ValueError("Flash3 : composition d'entree attendue en base "
                             "massique ('mass'), recu %r." % self.Inlet.composition_basis)
        F = self.Inlet.F
        if F is None or not F > 0:
            raise ValueError("Flash3 : debit d'entree (kg/s) manquant ou nul.")
        inconnus = set(comp) - set(self.species)
        if inconnus:
            raise ValueError("Flash3 : constituants %s absents de species."
                             % sorted(inconnus))
        total = sum(comp.values())
        return {s: F * comp.get(s, 0.0) / total for s in self.species}

    # ------------------------------------------------------------------
    def calculate(self, tol=1e-6):
        from thermo import (ChemicalConstantsPackage, FlashVLN,
                            GibbsExcessLiquid, IdealGas, NRTL)

        if not self.species or len(self.species) < 2:
            raise ValueError("Flash3 : au moins deux constituants (species).")
        if self.T is None or self.P is None:
            raise ValueError("Flash3 : T (K) et P (Pa) sont imposees, les fournir.")
        n = len(self.species)
        A, B, C = self._matrices(n)
        m_in = self._alimentation_massique()

        const, cor = ChemicalConstantsPackage.from_IDs(list(self.species))
        MW = [M / 1000.0 for M in const.MWs]                      # kg/mol
        N_in = [m_in[s] / MW[k] for k, s in enumerate(self.species)]
        N = sum(N_in)
        z = [x / N for x in N_in]

        ge = NRTL(T=self.T, xs=z, tau_as=A, tau_bs=B, alpha_cs=C)
        liq = GibbsExcessLiquid(
            VaporPressures=cor.VaporPressures, HeatCapacityGases=cor.HeatCapacityGases,
            VolumeLiquids=cor.VolumeLiquids, GibbsExcessModel=ge,
            equilibrium_basis='Psat', caloric_basis='Psat', T=self.T, P=self.P, zs=z)
        gas = IdealGas(HeatCapacityGases=cor.HeatCapacityGases, T=self.T, P=self.P, zs=z)
        res = FlashVLN(const, cor, liquids=[liq, liq], gas=gas).flash(
            T=self.T, P=self.P, zs=z)

        phases = []
        if res.gas is not None and (res.gas_beta or 0.0) > 0.0:
            phases.append(('vapor', res.gas, res.gas_beta))
        liquides = [(ph, b) for ph, b in zip(res.liquids, res.liquids_betas) if b > 0.0]
        if len(liquides) == 2:
            l_a, l_b = liquides
            if self.key_component_liquid2 is not None:
                k = self.species.index(self.key_component_liquid2)
                deuxieme = l_a if l_a[0].zs[k] > l_b[0].zs[k] else l_b
            else:
                deuxieme = l_a if l_a[0].rho_mass() > l_b[0].rho_mass() else l_b
            premier = l_b if deuxieme is l_a else l_a
            phases += [('liquid1',) + premier, ('liquid2',) + deuxieme]
        elif len(liquides) == 1:
            phases.append(('liquid1',) + liquides[0])

        self.phase_count = len(phases)
        self.vapor_fraction = res.gas_beta or 0.0
        self.mass_flows, self.mass_fractions = {}, {}
        for nom, ph, beta in phases:
            m = {s: beta * N * ph.zs[k] * MW[k] for k, s in enumerate(self.species)}
            tot = sum(m.values())
            self.mass_flows[nom] = m
            self.mass_fractions[nom] = {s: v / tot for s, v in m.items()}

        # residu MESURE : egalite des fugacites entre phases presentes
        lnf = []
        for _nom, ph, _b in phases:
            lnphis = ph.lnphis()
            lnf.append([math.log(max(ph.zs[k], 1e-300)) + lnphis[k] for k in range(n)])
        self.residual = max((abs(a[k] - b[k]) for i, a in enumerate(lnf)
                             for b in lnf[i + 1:] for k in range(n)), default=0.0)
        sortie = {s: sum(self.mass_flows[p][s] for p in self.mass_flows) for s in self.species}
        F = sum(m_in.values())
        self.mass_balance_error = max(abs(sortie[s] - m_in[s]) for s in self.species) / F
        ok = self.residual < tol and self.mass_balance_error < tol
        self.status = 'converged' if ok else 'not_converged'

        for nom, port in (('vapor', self.Outlet_vapor), ('liquid1', self.Outlet_liquid1),
                          ('liquid2', self.Outlet_liquid2)):
            if nom in self.mass_flows:
                port.set_composition(self.mass_fractions[nom], basis='mass', P=self.P,
                                     F=sum(self.mass_flows[nom].values()))
            else:
                port.set_composition({}, basis='mass', P=self.P, F=0.0)
            port.T = self.T

        lignes = {"T_K": self.T, "P_Pa": self.P, "phases": self.phase_count,
                  "fraction_vaporisee": self.vapor_fraction,
                  "residu_ln_fugacite": self.residual,
                  "ecart_bilan_matiere": self.mass_balance_error}
        for nom, m in self.mass_flows.items():
            for s, v in m.items():
                lignes["%s_%s_kg_s" % (nom, s)] = v
        self.df = build_df(self, lignes)
        finalize_df(self)
        return self
