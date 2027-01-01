# -*- coding: utf-8 -*-
"""Colonne de distillation multiconstituants a la methode courte (FUG), a ports.

    Inlet  --->  |COLONNE|  ---> Distillate_Outlet  (condenseur total : liquide sature ;
                     |                               option 'partial' : vapeur saturee)
                     |
                     +-------> Bottoms_Outlet     (rebouilleur partiel, liquide sature)

Assemble les fonctions validees de :mod:`Distillation.shortcut` (Fenske,
Underwood, Gilliland) et les proprietes de CoolProp (``AbstractState``,
PR / SRK / HEOS) : AUCUNE equation d'etat ni correlation recodee.

Etapes (Seader, Henley & Roper 2011, ch. 9, `seader_2011`) :

1. volatilites relatives a la cle lourde, alpha_i = K_i / K_HK, prises au point
   de bulle de l'ALIMENTATION a la pression de colonne (CoolProp,
   ``PQ_INPUTS``, Q = 0) -- HYPOTHESE DECLAREE : alpha constants dans la
   colonne (Seader §9.1) ;
2. N_min : Fenske, eq. 9-12 ;
3. non-cles : repartition a reflux total, eq. 9-15 / 9-16 (p. 363) ;
4. R_min : Underwood classe 1 (seules les cles distribuent au pincement),
   racine theta entre alpha_HK et alpha_LK de l'eq. 9-28, puis eq. 9-29 ;
5. N : Gilliland (Molokanov, eq. 9-34) au reflux R ;
6. bilans : produits en liquide sature a P (CoolProp), condenseur total
   Q_c = (R + 1) D (h_V - h_L) au point de rosee / bulle du distillat (debits
   molaires constants), rebouilleur par bilan global sur l'enthalpie de
   l'alimentation reconstruite par q.

ENTREES SANS DEFAUT (donnees de procede) : cles legere et lourde, taux de
recuperation de la cle legere au distillat et de la cle lourde au residu,
reflux (``reflux_ratio`` OU ``reflux_factor`` = R / R_min), etat thermique q de
l'alimentation. La composition de l'alimentation est lue sur ``Inlet`` (base
molaire, noms CoolProp).

OPTIONS (defaut inchange au bit pres, 2026-12-11) :

* ``condenser = 'total'`` (defaut) ou ``'partial'`` : condenseur partiel, le
  distillat sort en VAPEUR saturee ; T_distillate_K = point de ROSEE du
  distillat, port a l'enthalpie de la vapeur saturee, Q_c = R D (h_V - h_L) a
  la composition du distillat (debits molaires constants, meme approximation
  que le condenseur total). HYPOTHESE DECLAREE : le condenseur partiel n'est
  PAS compte comme un etage d'equilibre (N, N_min inchanges) ; Q_r inchange
  par construction (bilan global : D h_V + R D lambda = D h_L + (R+1) D lambda).
* etage d'alimentation par Kirkbride, Haydary 2019 eq. 6.13 p. 129 (toujours
  calcule, attributs supplementaires) :
  log(N_R / N_S) = 0,206 log[(B/D) (x_HK/x_LK)_F (x_LK,B / x_HK,D)^2] ;
  ``N_rectifying_Kirkbride`` = N r / (1 + r), ``N_stripping_Kirkbride``,
  ``feed_stage_Kirkbride`` = N_R compte depuis la tete (convention de
  l'« Optimal Feed Stage » HYSYS, Haydary Fig. 6.8).

NON TRAITES (declares) : classe 2 dans la classe (disponible en fonction :
``shortcut.underwood_class2``) ; kij ; enthalpie de l'alimentation lue sur le
port (sa reference doit etre celle de CoolProp : q est demande a la place).

VALIDATION (test/Distillation/test_colonne_courte_ports.py, 2026-12-01)
---------------------------------------------------------------------
* cas binaire d'Oliver (Seader 2011 p. 368) rejoue DE BOUT EN BOUT par la
  classe avec alpha impose (``alpha=``) : N_min = 4,04 ; R_min = 1,21 ;
  N = 10,3 (exact 15,7 : limite de Gilliland documentee) ;
* benzene-toluene de Gilliland 1940 (Tableau I, cas V : 0,55 -> 0,95 / 0,05,
  alimentation liquide saturee) avec alpha CoolProp PR a 1 atm : R_min
  publie 1,0 -- ecart mesure dans le test ;
* bilans matiere par constituant (1e-12) et enthalpique (rebouilleur) fermes.

VALIDATION des options (test/Distillation/test_colonne_courte_options.py,
2026-12-11) -- Haydary 2019, Example 6.3 p. 129-131, Fig. 6.8 (HYSYS
Short-Cut, PR ; C3/nC4/nC5/nC6 0,1/0,2/0,3/0,4, 700 kPa, q = 0,8,
R = 1,5 R_min) :

* etage d'alimentation (Kirkbride, eq. 6.13 p. 129) : 6,04 contre 6,116
  publie (-0,08 etage ; DOCUMENTE, NON CORRIGE : vient de N = 10,60 contre
  10,738, alpha au point de bulle de l'alimentation) ;
* condenseur partiel : T de tete 56,36 C contre 56,34 C publie ; Q_c 340,9 kW
  contre 367,04 publie (-7,1 %, DOCUMENTE, NON CORRIGE : debits molaires
  constants et enthalpies CoolProp PR contre HYSYS PR) ;
* defaut ``'total'`` : toutes les sorties identiques au bit pres a celles
  calculees sans l'attribut.
"""
from __future__ import annotations

import math

import CoolProp.CoolProp as CP

from Distillation import shortcut as sc
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite

CITATION_NONCLES = cite('seader_2011', chapter='9', page='363', note='eq. 9-15, 9-16')
CITATION_KIRKBRIDE = cite('haydary_2019', chapter='6', page='129',
                          note='eq. 6.13, correlation de Kirkbride (etage d\'alimentation)')
CONDENSEURS = ('total', 'partial')


class Object:
    INTERFACE = {'titre': 'Colonne de distillation (méthode abrégée Fenske-Underwood-Gilliland)', 'entrees': ['Inlet'], 'sorties': ['Distillate_Outlet', 'Bottoms_Outlet'], 'parametres': [{'k': 'light_key', 'l': 'Clé légère', 'u': '', 'defaut': None}, {'k': 'heavy_key', 'l': 'Clé lourde', 'u': '', 'defaut': None}, {'k': 'recovery_LK', 'l': 'Taux de récupération de la clé légère au distillat', 'u': '', 'defaut': 0.99}, {'k': 'recovery_HK', 'l': 'Taux de récupération de la clé lourde au résidu', 'u': '', 'defaut': 0.99}, {'k': 'reflux_ratio', 'l': 'Taux de reflux R = L/D', 'u': '', 'defaut': None}, {'k': 'reflux_factor', 'l': 'Rapport R/R_min (si taux de reflux absent)', 'u': '', 'defaut': 1.3}, {'k': 'q', 'l': "État thermique de l'alimentation", 'u': '', 'defaut': 1.0}, {'k': 'P_column', 'l': "Pression de colonne (None = pression d'entrée)", 'u': 'Pa', 'defaut': None}, {'k': 'backend', 'l': 'Modèle thermodynamique CoolProp (PR, SRK, HEOS)', 'u': '', 'defaut': 'PR'}], 'choix': [{'k': 'condenser', 'l': 'Condenseur', 'options': ['total', 'partial'], 'defaut': 'total'}], 'resultats': [{'k': 'N_min', 'l': "Nombre minimal d'étages (Fenske)", 'u': ''}, {'k': 'R_min', 'l': 'Taux de reflux minimal (Underwood)', 'u': ''}, {'k': 'N', 'l': "Nombre d'étages théoriques (Gilliland)", 'u': ''}, {'k': 'feed_stage_Kirkbride', 'l': "Étage d'alimentation (Kirkbride)", 'u': ''}, {'k': 'D_mol', 'l': 'Débit molaire de distillat', 'u': 'mol/s'}, {'k': 'B_mol', 'l': 'Débit molaire de résidu', 'u': 'mol/s'}, {'k': 'Q_condenser_W', 'l': 'Puissance au condenseur', 'u': 'W'}, {'k': 'Q_reboiler_W', 'l': 'Puissance au rebouilleur', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Distillate_Outlet = FluidPort()
        self.Bottoms_Outlet = FluidPort()

        # --- specifications (aucun defaut : donnees de procede) ---
        self.light_key = None
        self.heavy_key = None
        self.recovery_LK = None        # fraction de la cle legere au distillat
        self.recovery_HK = None        # fraction de la cle lourde au residu
        self.reflux_ratio = None       # R = L / D
        self.reflux_factor = None      # R / R_min (si reflux_ratio absent)
        self.q = None                  # etat thermique de l'alimentation
        self.P_column = None           # Pa ; None -> Inlet.P
        self.backend = 'PR'            # 'PR' | 'SRK' | 'HEOS' (CoolProp)
        self.alpha = None              # {espece: alpha / HK} impose (sinon CoolProp)
        self.feed_molar_flow = None    # mol/s, OBLIGATOIRE si alpha impose (pas de masses molaires)
        self.condenser = 'total'       # 'total' (defaut) | 'partial' (distillat vapeur saturee)

        # --- resultats ---
        self.alpha_used = None
        self.P_used = None             # Pa, pression de colonne retenue
        self.N_min = self.R_min = self.R = self.N = self.theta = None
        self.F_mol = self.D_mol = self.B_mol = None
        self.d = self.b = None         # debits molaires par espece
        self.Q_condenser_W = self.Q_reboiler_W = None
        self.T_distillate_K = self.T_bottoms_K = None
        # etage d'alimentation (Kirkbride, Haydary 2019 eq. 6.13 p. 129)
        self.N_rectifying_Kirkbride = self.N_stripping_Kirkbride = None
        self.feed_stage_Kirkbride = None
        self.df = None

    # ------------------------------------------------------------------
    def _alimentation(self):
        comp = getattr(self.Inlet, 'composition', None)
        if not comp or getattr(self.Inlet, 'composition_basis', None) != 'mole':
            raise sc.ShortcutSpecificationError(
                "colonne courte : l'alimentation doit porter une composition "
                "MOLAIRE (Inlet.set_composition(..., basis='mole'))")
        tot = math.fsum(comp.values())
        z = {e: v / tot for e, v in comp.items() if v > 0}
        for cle in (self.light_key, self.heavy_key):
            if cle not in z:
                raise sc.ShortcutSpecificationError(
                    "colonne courte : cle %r absente de l'alimentation" % (cle,))
        return z

    def _etat(self, especes, x):
        AS = CP.AbstractState(self.backend, '&'.join(especes))
        AS.set_mole_fractions(list(x))
        return AS

    def _saturation(self, especes, x, Q):
        """(T, h molaire, y ou x de l'autre phase) au point de bulle (Q=0) ou de rosee."""
        AS = self._etat(especes, x)
        AS.update(CP.PQ_INPUTS, self.P_used, Q)
        autre = AS.mole_fractions_vapor() if Q == 0 else AS.mole_fractions_liquid()
        return AS.T(), AS.hmolar(), list(autre)

    def _masse_molaire(self, especes, x):
        AS = self._etat(especes, x)
        return AS.molar_mass()

    # ------------------------------------------------------------------
    def calculate(self):
        for nom in ('light_key', 'heavy_key', 'recovery_LK', 'recovery_HK', 'q'):
            if getattr(self, nom) is None:
                raise sc.ShortcutSpecificationError(
                    "colonne courte : %s a specifier (aucune valeur par defaut)" % nom)
        if (self.reflux_ratio is None) == (self.reflux_factor is None):
            raise sc.ShortcutSpecificationError(
                "colonne courte : donner reflux_ratio OU reflux_factor")
        if self.condenser not in CONDENSEURS:
            raise sc.ShortcutSpecificationError(
                "colonne courte : condenser = %r ; valeurs admises : %s"
                % (self.condenser, ', '.join(CONDENSEURS)))
        if not (0 < self.recovery_LK < 1 and 0 < self.recovery_HK < 1):
            raise sc.ShortcutSpecificationError("taux de recuperation dans ]0 ; 1[")
        P = self.P_column if self.P_column is not None else self.Inlet.P
        self.P_used = P
        z = self._alimentation()
        especes = list(z)
        zs = [z[e] for e in especes]

        # debit molaire d'alimentation (Inlet.F en kg/s)
        coolprop = self.alpha is None
        if coolprop and (self.Inlet.F is None or self.Inlet.F <= 0):
            raise sc.ShortcutSpecificationError("colonne courte : debit d'alimentation absent")
        if coolprop:
            if P is None:
                raise sc.ShortcutSpecificationError("colonne courte : pression de colonne absente")
            _, _, y_bulle = self._saturation(especes, zs, 0)
            K = [y / x for y, x in zip(y_bulle, zs)]
            k_hk = K[especes.index(self.heavy_key)]
            alpha = {e: k / k_hk for e, k in zip(especes, K)}
            self.F_mol = self.Inlet.F / self._masse_molaire(especes, zs)
        else:
            alpha = {e: float(self.alpha[e]) for e in especes}
            if not self.feed_molar_flow or self.feed_molar_flow <= 0:
                raise sc.ShortcutSpecificationError(
                    "colonne courte : alpha impose -> feed_molar_flow (mol/s) requis ; "
                    "les debits massiques des produits restent alors None")
            self.F_mol = float(self.feed_molar_flow)
        self.alpha_used = alpha
        f = {e: z[e] * self.F_mol for e in especes}
        LK, HK = self.light_key, self.heavy_key
        if alpha[LK] <= alpha[HK]:
            raise sc.ShortcutSpecificationError("la cle legere doit etre plus volatile")

        d = {LK: f[LK] * self.recovery_LK, HK: f[HK] * (1.0 - self.recovery_HK)}
        b = {LK: f[LK] - d[LK], HK: f[HK] - d[HK]}
        self.N_min = sc.fenske_nmin(d[LK], b[LK], d[HK], b[HK], alpha[LK] / alpha[HK])
        rapport = d[HK] / b[HK]
        for e in especes:
            if e in (LK, HK):
                continue
            t = rapport * (alpha[e] / alpha[HK]) ** self.N_min      # eq. 9-14
            d[e] = f[e] * t / (1.0 + t)                             # eq. 9-16
            b[e] = f[e] - d[e]                                      # eq. 9-15
        self.d, self.b = d, b
        self.D_mol = math.fsum(d.values())
        self.B_mol = math.fsum(b.values())
        xD = [d[e] / self.D_mol for e in especes]
        xB = [b[e] / self.B_mol for e in especes]

        al = [alpha[e] for e in especes]
        self.theta = sc.underwood_roots(al, zs, self.q, alpha[HK], alpha[LK])[0]
        self.R_min = math.fsum(a * x / (a - self.theta) for a, x in zip(al, xD)) - 1.0
        self.R = (self.reflux_ratio if self.reflux_ratio is not None
                  else self.reflux_factor * self.R_min)
        self.N = sc.gilliland_stages(self.N_min, self.R_min, self.R)
        self._kirkbride(z, xD, xB, especes)

        self._produits(especes, xD, xB, zs, coolprop)
        return self

    def _kirkbride(self, z, xD, xB, especes):
        """Etage d'alimentation, Haydary 2019 eq. 6.13 p. 129 (CITATION_KIRKBRIDE)."""
        LK, HK = self.light_key, self.heavy_key
        x_lk_b = xB[especes.index(LK)]
        x_hk_d = xD[especes.index(HK)]
        if x_lk_b <= 0 or x_hk_d <= 0:
            return                       # rapport non defini : attributs laisses a None
        arg = (self.B_mol / self.D_mol) * (z[HK] / z[LK]) * (x_lk_b / x_hk_d) ** 2
        r = 10.0 ** (0.206 * math.log10(arg))          # N_R / N_S
        self.N_rectifying_Kirkbride = self.N * r / (1.0 + r)
        self.N_stripping_Kirkbride = self.N - self.N_rectifying_Kirkbride
        self.feed_stage_Kirkbride = self.N_rectifying_Kirkbride

    def _produits(self, especes, xD, xB, zs, coolprop):
        for port, x, n in ((self.Distillate_Outlet, xD, self.D_mol),
                           (self.Bottoms_Outlet, xB, self.B_mol)):
            port.callback = None
            port.set_composition(dict(zip(especes, x)), basis='mole', P=self.P_used)
            port._F = n * self._masse_molaire(especes, x) if coolprop else None
        if not coolprop:
            return                       # alpha imposes : pas de thermodynamique
        TD, hD_L, _ = self._saturation(especes, xD, 0)
        TD_V, hD_V, _ = self._saturation(especes, xD, 1)
        TB, hB_L, _ = self._saturation(especes, xB, 0)
        _, hF_L, _ = self._saturation(especes, zs, 0)
        _, hF_V, _ = self._saturation(especes, zs, 1)
        hF = hF_V - self.q * (hF_V - hF_L)
        if self.condenser == 'partial':
            # distillat vapeur saturee : point de rosee, reflux seul condense
            self.T_distillate_K, self.T_bottoms_K = TD_V, TB
            self.Q_condenser_W = self.R * self.D_mol * (hD_V - hD_L)
            self.Q_reboiler_W = (self.D_mol * hD_V + self.B_mol * hB_L
                                 + self.Q_condenser_W - self.F_mol * hF)
            TD, hD = TD_V, hD_V
        else:
            self.T_distillate_K, self.T_bottoms_K = TD, TB
            self.Q_condenser_W = (self.R + 1.0) * self.D_mol * (hD_V - hD_L)
            self.Q_reboiler_W = (self.D_mol * hD_L + self.B_mol * hB_L
                                 + self.Q_condenser_W - self.F_mol * hF)
            hD = hD_L
        for port, x, T, h in ((self.Distillate_Outlet, xD, TD, hD),
                              (self.Bottoms_Outlet, xB, TB, hB_L)):
            port.T = T
            port.h = h / self._masse_molaire(especes, x)
