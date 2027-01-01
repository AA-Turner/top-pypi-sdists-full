# -*- coding: utf-8 -*-
"""Reacteur PISTON (piston = plug flow) en phase gaz : equivalent du bloc
« RPlug » des simulateurs de procedes.

    Inlet  --->  |====== V = n_tubes . pi D^2/4 . L ======|  --->  Outlet

Bilans le long du volume V (ecoulement piston, gaz parfait, pression
constante), pour des reactions en LOI DE PUISSANCE :

    dF_i/dV = sum_j nu_ij r_j
    r_j     = A_j exp(-E_j / (R T)) prod_i C_i^(n_ij)       C_i = y_i P / (R T)
    dT/dV   = [ -sum_j r_j DeltaH_j(T) + q_v ] / sum_i F_i cp_i(T)
    q_v     = U (4 / D) (T_c - T)       (fluide de refroidissement a T_c)
              0                         (adiabatique)

Cinetique de LANGMUIR-HINSHELWOOD (option ``'kinetics': 'lhhw'``, forme du
bloc LHHW d'Aspen Plus), vitesse par kg de catalyseur, pressions partielles
p_i en Pa :

    r_j = (1 - eps) rho_p . sum_t c_t exp(B_t/T) prod_i p_i^e_ti
          / (1 + sum_a c_a exp(B_a/T) prod_i p_i^e_ai)^m

termes moteurs ``driving`` (c negatif pour la reaction inverse), termes
d'adsorption ``adsorption``, exposant ``exponent`` ; lit decrit par
``bed_voidage`` et ``particle_density``.
Mode ``'profile'`` : temperature IMPOSEE, lineaire par morceaux entre les
points (fraction de longueur, T) de ``T_profile`` ; Q est alors DEDUIT du
bilan (pas de residu d'enthalpie propre, ``enthalpy_balance_error = None``).

Unites SI : F en mol/s, C en mol/m3, r en mol/(m3.s), E en J/mol, A dans
l'unite qui rend r en mol/(m3.s) (s^-1 pour un ordre global 1).

PROPRIETES : delegation (invariant n.6). cp gaz parfait par
`thermo.HeatCapacityGas`, enthalpie de formation par `chemicals.Hfg` (methode
par defaut de la bibliotheque, ATcT quand elle existe) ; DeltaH_j(T) est
integre de 298,15 K a T. `Hf_override` remplace une enthalpie de formation
(donnee d'un autre jeu, a declarer).

NON TRAITES (declares) : perte de charge (P constante), phase liquide ou
diphasique (gaz parfait seul), dispersion axiale, cinetique non en loi de
puissance (Langmuir-Hinshelwood : refusee faute de forme).

STATUT MESURE : apres integration (`scipy.integrate.solve_ivp`, LSODA), les
ecarts de bilan atomique et d'enthalpie (H_out - H_in - Q) sont calcules ;
`status` vaut 'converged' s'ils sont sous `tol`, 'not_converged' sinon.

VALIDATION
----------
Al-Malah, *Aspen Plus: Chemical Engineering Applications*, Wiley 2017,
ch. 6 p. 155-167 (exemple 8.5 de Fogler, source non detenue) : craquage de
l'acetone en cetene + methane, ln k = 34,34 - 34 222/T, 7 850 kg/h a
1 035 K et 1,621 bar, tube de 3 m x 1 m, adiabatique. Aspen (Fig. 6.16) :
641,2 C, acetone 107,267 kmol/h, X = 0,2064.
`test/ThermodynamicCycles/PlugFlowReactor/test_pfr_aspen_al_malah_ch6.py` :
X = 0,2237 (+8,4 %), 644,2 C (+3,0 K) avec les enthalpies de formation ATcT.
ECART DE DONNEES : avec Hf(cetene) = -37,9 kJ/mol au lieu de -48,57 (ATcT ;
TRC -44,6, CRC -47,5, Yaws -47,7), X et T d'Aspen sont retrouves (0,2064 ;
640,6 C) : la cinetique et les bilans concordent, la base d'Aspen (non
publiee) differe sur le cetene. DOCUMENTE, NON CORRIGE.

Al-Malah 2017 ch. 7 p. 197-214 (cinetique LHHW de Bussche & Froment 1996
reecrite par le livre, eq. 7.3b et 7.6b ; reacteur de Luyben : 8 000 tubes
de 12,2 m x 0,0375 m, lit 0,5 / 2 000 kg/m3, 110 bar, profil 150 -> 280 ->
267 C) : les cinq debits de sortie de la Fig. 7.17 sont retrouves a
0,4 kmol/h pres sur 36 962 kmol/h
(`test_pfr_lhhw_methanol_al_malah_ch7.py`). Puissance : -54,31 MW en gaz
parfait contre -63,6452 (SRK d'Aspen) ; avec les ecarts SRK de thermo
-56,39 ; le reste vient des enthalpies de courant d'Aspen (alimentation
+2,8 %, produit +1,2 %), donnees non publiees. DOCUMENTE, NON CORRIGE.
"""
from __future__ import annotations

import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite

CITATION = cite('al_malah_2017', chapter='6', page='155-167',
                note="RPlug, craquage de l'acetone (Fogler ex. 8.5)")
R = 8.314462618          # J/(mol.K), valeur exacte du SI
T_REF = 298.15
MODES = ('adiabatic', 'coolant', 'profile')


class PlugFlowSpecificationError(ValueError):
    """Specification du reacteur refusee (invariant n.2)."""


class Object:
    INTERFACE = {
        'titre': 'Réacteur piston (PFR)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'species', 'l': 'Espèces', 'u': '-', 'defaut': None},
            {'k': 'reactions', 'l': 'Réactions (stœchiométrie, ordres, A, E)', 'u': '-', 'defaut': None},
            {'k': 'length', 'l': 'Longueur', 'u': 'm', 'defaut': None},
            {'k': 'diameter', 'l': "Diamètre intérieur d'un tube", 'u': 'm', 'defaut': None},
            {'k': 'n_tubes', 'l': 'Nombre de tubes', 'u': '-', 'defaut': 1},
            {'k': 'T_coolant', 'l': 'Température du caloporteur', 'u': 'K', 'defaut': None},
            {'k': 'U', 'l': "Coefficient d'échange", 'u': 'W/m2/K', 'defaut': None},
        ],
        'choix': [
            {'k': 'mode', 'l': 'Mode thermique', 'options': ['adiabatic', 'coolant', 'profile'], 'defaut': 'adiabatic'},
        ],
        'resultats': [
            {'k': 'conversion', 'l': 'Conversion du réactif clé', 'u': '-'},
            {'k': 'T_out', 'l': 'Température de sortie', 'u': 'K'},
            {'k': 'Q_W', 'l': 'Puissance thermique échangée', 'u': 'W'},
            {'k': 'volume', 'l': 'Volume réactionnel', 'u': 'm3'},
            {'k': 'status', 'l': 'État du calcul', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # --- specifications (aucun defaut physique)
        self.species = None
        self.reactions = None     # [{'nu': {sp: c}, 'orders': {sp: n}, 'A': .., 'E': J/mol}]
        self.length = None        # m
        self.diameter = None      # m, diametre interieur d'un tube
        self.n_tubes = 1
        self.mode = 'adiabatic'
        self.T_coolant = None     # K
        self.U = None             # W/(m2.K)
        self.Hf_override = None   # {espece: J/mol}
        # mode 'profile' : [(fraction de longueur 0..1, T en K), ...] interpole
        self.T_profile = None
        # lit catalytique (cinetique 'lhhw' a base catalyseur)
        self.bed_voidage = None
        self.particle_density = None   # kg/m3

        # --- resultats
        self.volume = None
        self.F_in_mol = self.F_out_mol = None
        self.conversion = None    # du premier reactif de la premiere reaction
        self.T_out = None
        self.Q_W = None
        self.atom_balance_error = None
        self.enthalpy_balance_error = None
        self.status = 'unknown'
        self.profile = None       # (V, F_i, T) aux points d'integration

    # ------------------------------------------------------------------
    def _verifier(self):
        if not self.species:
            raise PlugFlowSpecificationError("species manquant.")
        if not self.reactions:
            raise PlugFlowSpecificationError("aucune reaction.")
        for k in ('length', 'diameter'):
            v = getattr(self, k)
            if v is None or not v > 0:
                raise PlugFlowSpecificationError("%s manquant ou nul." % k)
        if self.mode not in MODES:
            raise PlugFlowSpecificationError("mode %r inconnu ; admis : %s" % (self.mode, MODES))
        if self.mode == 'coolant' and (self.T_coolant is None or self.U is None):
            raise PlugFlowSpecificationError("mode 'coolant' : T_coolant et U obligatoires.")
        if self.mode == 'profile':
            pts = sorted(self.T_profile or [])
            if len(pts) < 2 or pts[0][0] != 0.0 or pts[-1][0] != 1.0:
                raise PlugFlowSpecificationError(
                    "mode 'profile' : T_profile doit couvrir les fractions 0 et 1.")
        for j, r in enumerate(self.reactions):
            if r.get('kinetics', 'power_law') == 'lhhw':
                for cle in ('nu', 'driving', 'adsorption', 'exponent'):
                    if cle not in r:
                        raise PlugFlowSpecificationError("reaction %d (lhhw) : %r manquant."
                                                         % (j, cle))
                if self.bed_voidage is None or self.particle_density is None:
                    raise PlugFlowSpecificationError(
                        "cinetique 'lhhw' (base catalyseur) : bed_voidage et "
                        "particle_density obligatoires.")
                noms = set(r['nu'])
                for terme in list(r['driving']) + list(r['adsorption']):
                    noms |= set(terme[2])
                inconnus = noms - set(self.species)
            elif r.get('kinetics', 'power_law') == 'power_law':
                for cle in ('nu', 'orders', 'A', 'E'):
                    if cle not in r:
                        raise PlugFlowSpecificationError("reaction %d : %r manquant." % (j, cle))
                inconnus = (set(r['nu']) | set(r['orders'])) - set(self.species)
            else:
                raise PlugFlowSpecificationError("reaction %d : cinetique %r inconnue "
                                                 "('power_law' ou 'lhhw')." % (j, r['kinetics']))
            if inconnus:
                raise PlugFlowSpecificationError("reaction %d : especes %s absentes de species."
                                                 % (j, sorted(inconnus)))
        if self.Inlet.T is None or self.Inlet.P is None:
            raise PlugFlowSpecificationError("Inlet.T et Inlet.P sont obligatoires.")
        if not self.Inlet.composition or self.Inlet.composition_basis != 'mole':
            raise PlugFlowSpecificationError("composition d'entree attendue en base molaire.")
        if self.Inlet.F is None or not self.Inlet.F > 0:
            raise PlugFlowSpecificationError("debit d'entree (kg/s) manquant.")

    def calculate(self, tol=1e-6, rtol=1e-10, atol=1e-10):
        import numpy as np
        from chemicals import CAS_from_any, Hfg, MW, simple_formula_parser
        from chemicals.identifiers import search_chemical
        from scipy.integrate import solve_ivp
        from thermo import HeatCapacityGas

        self._verifier()
        sp = list(self.species)
        n = len(sp)
        cas = [CAS_from_any(s) for s in sp]
        cp = [HeatCapacityGas(CASRN=c) for c in cas]
        hf = [Hfg(c) for c in cas]
        for k, s in enumerate(sp):
            if self.Hf_override and s in self.Hf_override:
                hf[k] = float(self.Hf_override[s])
            if hf[k] is None:
                raise PlugFlowSpecificationError("enthalpie de formation inconnue pour %s." % s)
        mw = np.array([MW(c) for c in cas]) / 1000.0
        atomes = [simple_formula_parser(search_chemical(c).formula) for c in cas]

        z = np.array([self.Inlet.composition.get(s, 0.0) for s in sp], dtype=float)
        z = z / z.sum()
        F0 = z * self.Inlet.F / float(np.dot(z, mw))
        T0, P = float(self.Inlet.T), float(self.Inlet.P)
        self.volume = self.n_tubes * math.pi * self.diameter ** 2 / 4 * self.length
        nu = np.array([[r['nu'].get(s, 0.0) for s in sp] for r in self.reactions])
        idx = {s: i for i, s in enumerate(sp)}
        m_cat = (0.0 if self.bed_voidage is None
                 else (1.0 - self.bed_voidage) * self.particle_density)   # kg cat / m3

        def _terme(coef, B, expo, T, p):
            return coef * math.exp(B / T) * math.prod(p[idx[e]] ** x for e, x in expo.items())

        def vitesses(F, T):
            C = F / F.sum() * P / (R * T)
            p = F / F.sum() * P
            out = []
            for r in self.reactions:
                if r.get('kinetics', 'power_law') == 'lhhw':
                    moteur = sum(_terme(c, B, ex, T, p) for c, B, ex in r['driving'])
                    ads = 1.0 + sum(_terme(c, B, ex, T, p) for c, B, ex in r['adsorption'])
                    out.append(m_cat * moteur / ads ** r['exponent'])
                else:
                    out.append(float(r['A']) * math.exp(-float(r['E']) / (R * T))
                               * math.prod(C[idx[e]] ** x for e, x in r['orders'].items()))
            return np.array(out)

        L_tot = self.volume

        def T_impose(V):
            fr = [a for a, _ in sorted(self.T_profile)]
            Ts = [b for _, b in sorted(self.T_profile)]
            return float(np.interp(V / L_tot, fr, Ts))

        def h(T, i):
            return hf[i] + cp[i].T_dependent_property_integral(T_REF, T)

        def rhs(V, y):
            F, T = np.clip(y[:n], 0.0, None), y[n]
            if self.mode == 'profile':
                T = T_impose(V)
            r = vitesses(F, T)
            if self.mode == 'profile':
                return [*(nu.T @ r), 0.0, 0.0]
            hT = np.array([h(T, i) for i in range(n)])
            dH = nu @ hT
            cpm = sum(F[i] * cp[i].T_dependent_property(T) for i in range(n))
            qv = 0.0 if self.mode == 'adiabatic' else self.U * 4.0 / self.diameter * (self.T_coolant - T)
            return [*(nu.T @ r), (-float(r @ dH) + qv) / cpm, qv]

        if self.mode == 'profile':
            T0 = T_impose(0.0)
        # profil impose : pas maximal = 1/200 du volume, pour ne pas sauter un
        # coude du profil lineaire par morceaux
        options = {'max_step': self.volume / 200.0} if self.mode == 'profile' else {}
        sol = solve_ivp(rhs, [0.0, self.volume], [*F0, T0, 0.0], **options,
                        method='LSODA', rtol=rtol, atol=atol, dense_output=False)
        if not sol.success:
            self.status = 'not_converged'
            raise RuntimeError("Integration du reacteur piston : %s" % sol.message)
        F, T = sol.y[:n, -1], sol.y[n, -1]
        if self.mode == 'profile':
            T = T_impose(self.volume)
            sol.y[n] = [T_impose(v) for v in sol.t]
        self.profile = (sol.t, sol.y[:n].T, sol.y[n])
        self.F_in_mol, self.F_out_mol, self.T_out = F0, F, T

        # puissance echangee : integree comme une variable d'etat (dQ/dV = q_v)
        H_in = sum(F0[i] * h(T0, i) for i in range(n))
        H_out = sum(F[i] * h(T, i) for i in range(n))
        if self.mode == 'profile':
            # T imposee : Q est DEDUIT du bilan (gaz parfait), pas de residu propre
            self.Q_W = H_out - H_in
            self.enthalpy_balance_error = None
        else:
            self.Q_W = float(sol.y[n + 1, -1])
            self.enthalpy_balance_error = abs(H_out - H_in - self.Q_W) / max(abs(H_in), 1.0)
        elements = sorted({e for a in atomes for e in a})
        bilan = [abs(sum((F[i] - F0[i]) * atomes[i].get(e, 0) for i in range(n)))
                 / max(sum(F0[i] * atomes[i].get(e, 0) for i in range(n)), 1e-300)
                 for e in elements]
        self.atom_balance_error = max(bilan)
        cle = next(s for s, c in self.reactions[0]['nu'].items() if c < 0)
        k = sp.index(cle)
        self.conversion = 1.0 - F[k] / F0[k] if F0[k] > 0 else None
        ecart_h = self.enthalpy_balance_error
        ok = self.atom_balance_error < tol and (ecart_h is None or ecart_h < tol)
        self.status = 'converged' if ok else 'not_converged'

        y_out = F / F.sum()
        self.Outlet.set_composition({s: float(y_out[i]) for i, s in enumerate(sp)},
                                    basis='mole', P=P, F=float(np.dot(F, mw)))
        self.Outlet.T = T
        return self
