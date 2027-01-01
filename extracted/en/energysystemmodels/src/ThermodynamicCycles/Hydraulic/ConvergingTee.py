"""ConvergingTee -- te convergent (Idel'chik, Diagrammes 7.1 a 7.4).

Deux flux entrants se rejoignent en un seul flux sortant :
- Inlet_St : flux principal (axe, section Fst = Fc)
- Inlet_S  : flux lateral (branche, section Fs, angle alpha)
- Outlet   : flux combine (commun, section Fc)

SOURCE PRIMAIRE (correlation 'idelchik', DEFAUT depuis 2026-09)
----------------------------------------------------------------
I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed., Begell House,
2008 (exemplaire detenu, `bibliographie/`) :
  - eq. (7.1) p.487 et Table 7.1 p.487 (facteur A, d'apres Gardel/Zubov) ;
  - Diagrammes 7.1 (30 deg), 7.2 (45 deg), 7.3 (60 deg), 7.4 (90 deg),
    p.501-504, tes convergents du type Fs + Fst > Fc, Fst = Fc.

Avec q = Qs/Qc et fs = Fs/Fc (rapport des sections branche/collecteur) :

    zeta_c.s  = dp_s  / (rho wc^2/2)
              = A [ 1 + (q/fs)^2 - 2 (1 - q)^2 - 2 cos(alpha) (1/fs) q^2 ]
    zeta_c.st = dp_st / (rho wc^2/2)
              = 1 - (1 - q)^2 - 2 cos(alpha) (1/fs) q^2         (alpha < 90)
              = 1.55 q - q^2                                     (alpha = 90,
                << virtually correct for all values of Fs/Fc >>, Diag. 7.4)

    A (Table 7.1) : fs <= 0.35            -> 1.0
                    fs > 0.35 et q <= 0.4 -> 0.9 (1 - q)
                    fs > 0.35 et q >  0.4 -> 0.55

Les diagrammes impriment 1.74 / 1.41 / 1.0 pour le coefficient du dernier
terme a 30 / 45 / 60 deg : c'est 2 cos(alpha) (1.732 / 1.414 / 1.000), forme
retenue ici pour tout angle 0 < alpha <= 90 deg.

Les DEUX coefficients sont rapportes a la vitesse du collecteur wc et
l'ecoulement est rapporte a sa PERTE DE PRESSION TOTALE : une valeur negative
(succion) est physique et la source la publie (Diag. 7.4 : zeta'_c.s = -1.00
a q = 0 pour tout fs).

⚠️ CE QUE LA CORRELATION HISTORIQUE ('legacy') FAISAIT
--------------------------------------------------------
    ksi_St = 0.04 - 0.40 q + 1.30 q^2
    ksi_S  = (-1.20 + 4.00 q - 1.90 q^2) sin(alpha)

Ces polynomes ne reproduisent AUCUNE table du chapitre 7 d'Idel'chik
(recherche des sequences numeriques dans l'exemplaire : aucune occurrence),
ne connaissent pas le rapport de sections Fs/Fc et donnent a 90 deg,
sections egales, q = 0.5 : ksi_St = 0.165 contre 0.525 (Diag. 7.4, -69 %),
ksi_S = 0.325 contre 0.75 (-57 %). La story 80-14 avait deja mesure qu'ils
ne reproduisaient pas la table qu'ils citaient. Ils restent disponibles
bit a bit : `tee.correlation = 'legacy'`.

Bilan masse : F_C = F_St + F_S (conservation).
Bilan thermique : h_C = (F_St*h_St + F_S*h_S) / F_C (melange).

Convention Python :
    Inlet_St -> port axe (entree principale)
    Inlet_S  -> port lateral (entree branche)
    Outlet   -> port C (combined, sortie)
    Parametres : d_hyd (collecteur = passage droit), d_hyd_side (branche,
                 defaut = d_hyd), alpha (rad), correlation
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort import composition as melange
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Mixer.Mixer import mixing_enthalpy
from ThermodynamicCycles.results_frame import finalize_df, stamp


SOURCE = ("I. E. Idel'chik, Handbook of Hydraulic Resistance, 4th ed., "
          "Begell House, 2008, eq. (7.1), Table 7.1 p.487, Diagrams 7.1-7.4 "
          "pp. 501-504")

CORRELATIONS = ('idelchik', 'legacy')

#: Diag. 7.4 (90 deg), passage droit, zeta_c.st = f(Qs/Qc) -- table imprimee.
ZETA_ST_90_TABLE = ((0.0, 0.0), (0.1, 0.16), (0.2, 0.27), (0.3, 0.38),
                    (0.4, 0.46), (0.5, 0.53), (0.6, 0.57), (0.7, 0.59),
                    (0.8, 0.60), (0.9, 0.59), (1.0, 0.55))

#: Diag. 7.4 (90 deg), branche, zeta'_c.s (avant A) a Fs/Fc = 0.6 -- table.
ZETA_S_PRIME_90_FS06_TABLE = ((0.0, -1.00), (0.1, -0.59), (0.2, -0.17),
                              (0.3, 0.27), (0.4, 0.75), (0.5, 1.20),
                              (0.6, 1.68), (0.7, 2.20), (0.8, 2.70),
                              (0.9, 3.20), (1.0, 3.80))


def idelchik_A_factor(q, area_ratio_side):
    """Facteur A de la Table 7.1 (p.487)."""
    fs = float(area_ratio_side)
    q = float(q)
    if fs <= 0.35:
        return 1.0
    if q <= 0.4:
        return 0.9 * (1.0 - q)
    return 0.55


def zeta_converging_idelchik(q, area_ratio_side=1.0, alpha_rad=math.pi / 2):
    """Coefficients (zeta_c.s, zeta_c.st, A) d'un te convergent Fst = Fc.

    q = Qs/Qc (part du debit venant de la branche), rapportes a rho.wc^2/2.
    """
    q = float(q)
    fs = float(area_ratio_side)
    if fs <= 0:
        raise ValueError("Fs/Fc doit etre > 0, recu %r" % (fs,))
    if not 0.0 <= q <= 1.0:
        raise ValueError("Qs/Qc doit etre dans [0, 1], recu %r" % (q,))
    alpha = float(alpha_rad)
    k = 2.0 * math.cos(alpha)
    if abs(alpha - math.pi / 2) < 1e-9:
        k = 0.0
    A = idelchik_A_factor(q, fs)
    zeta_s = A * (1.0 + (q / fs) ** 2 - 2.0 * (1.0 - q) ** 2
                  - k * (1.0 / fs) * q ** 2)
    if k == 0.0:
        zeta_st = 1.55 * q - q ** 2
    else:
        zeta_st = 1.0 - (1.0 - q) ** 2 - k * (1.0 / fs) * q ** 2
    return zeta_s, zeta_st, A


def zeta_converging_legacy(q, alpha_rad=math.pi / 2):
    """Polynomes historiques (non sources), conserves pour reproductibilite."""
    q = float(q)
    zeta_st = 0.04 - 0.40 * q + 1.30 * q ** 2
    zeta_s = (-1.20 + 4.00 * q - 1.90 * q ** 2) * math.sin(alpha_rad)
    return zeta_s, zeta_st, None


class Object(TwoPortPressureMixin):
    INTERFACE = {
        'titre': 'Té convergent', 'entrees': ['Inlet_St', 'Inlet_S'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre du collecteur', 'u': 'm', 'defaut': 0.04}, {'k': 'd_hyd_side', 'l': 'Diamètre de la branche (défaut = collecteur)', 'u': 'm', 'defaut': None}, {'k': 'alpha', 'l': 'Angle de la branche', 'u': 'rad', 'defaut': None}], 'choix': [{'k': 'correlation', 'l': 'Corrélation', 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'}], 'resultats': [{'k': 'dP_St_to_C', 'l': 'Perte de charge depuis le passage droit', 'u': 'Pa'}, {'k': 'dP_S_to_C', 'l': 'Perte de charge depuis la branche', 'u': 'Pa'}, {'k': 'ksi_St', 'l': 'Coefficient passage droit', 'u': ''}, {'k': 'ksi_S', 'l': 'Coefficient branche', 'u': ''}, {'k': 'q_ratio', 'l': 'Part du débit venant de la branche', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet_St = FluidPort()
        self.Inlet_S = FluidPort()
        self.Outlet = FluidPort()

        # Propagation de pression backend : la sortie combinee est la reference
        # aval. Si Outlet.P est imposee -> on remonte les deux entrees.
        self._pp_busy = False
        self.Outlet.callback = self._on_pressure_change

        # Parametres
        self.d_hyd = 0.04                # m -- diametre commun (collecteur = passage droit)
        self.d_hyd_side = None           # m -- diametre de la branche (None = d_hyd)
        self.alpha = math.pi / 2         # rad -- angle de la branche
        self.correlation = 'idelchik'    # 'idelchik' (Diag. 7.1-7.4) | 'legacy'

        # Sorties
        self.rho = None
        self.A = None
        self.A_side = None
        self.V_C = None
        self.q_ratio = None              # Q_S / Q_C
        self.area_ratio_side = None      # Fs / Fc
        self.A_factor = None             # Table 7.1
        self.ksi_St = None
        self.ksi_S = None
        self.dP_St_to_C = None
        self.dP_S_to_C = None
        self.df = []

    def _coefficients(self, q):
        if self.correlation not in CORRELATIONS:
            raise ValueError("correlation inconnue %r ; attendu %s"
                             % (self.correlation, " | ".join(CORRELATIONS)))
        if self.correlation == 'legacy':
            return zeta_converging_legacy(q, self.alpha)
        return zeta_converging_idelchik(q, self.area_ratio_side, self.alpha)

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        fluid = self.Inlet_St.fluid
        P_St = self.Inlet_St.P
        P_S = self.Inlet_S.P
        h_St = self.Inlet_St.h
        h_S = self.Inlet_S.h
        m_St = self.Inlet_St.F if self.Inlet_St.F is not None else 0.0
        m_S = self.Inlet_S.F if self.Inlet_S.F is not None else 0.0

        m_C = m_St + m_S
        if m_C <= 0:
            self.Outlet.fluid = fluid
            self.Outlet.P = P_St
            self.Outlet.h = h_St
            self.Outlet.F = 0.0
            return

        # Enthalpie combinee (melange)
        h_C = mixing_enthalpy((m_St, m_S), (h_St, h_S), m_C)
        # Pression connue pour le rho : entree axe sinon sortie (remontee aval).
        P_ref = P_St if P_St is not None else self.Outlet.P
        self.rho = ThermoPropsSI('D', 'P', P_ref, 'H', h_C, fluid)

        d_side = self.d_hyd_side if self.d_hyd_side is not None else self.d_hyd
        self.A = math.pi * self.d_hyd ** 2 / 4
        self.A_side = math.pi * d_side ** 2 / 4
        self.area_ratio_side = self.A_side / self.A
        self.V_C = m_C / (self.rho * self.A) if self.A > 0 else 0.0
        self.q_ratio = m_S / m_C

        self.ksi_S, self.ksi_St, self.A_factor = self._coefficients(self.q_ratio)

        dynamic_C = 0.5 * self.rho * self.V_C ** 2
        self.dP_St_to_C = self.ksi_St * dynamic_C
        self.dP_S_to_C = self.ksi_S * dynamic_C

        # Nature du fluide (fluid_regime) : liquide inchange, gaz au-dela de
        # 10 % de perte -> masse volumique moyenne, vapeur humide -> refus.
        self.fluid_regime = self.quality = self.flow_method = None
        upstream = P_St is None
        self.dP_St_to_C = self._adapt_branch_dp(self.dP_St_to_C, fluid, P_ref, h_C, upstream)
        self.dP_S_to_C = self._adapt_branch_dp(self.dP_S_to_C, fluid, P_ref, h_C, upstream)

        # Un te convergent est un POINT DE MELANGE : bilan constituant par
        # constituant, comme le melangeur (`composition.merge`).
        melange.merge((self.Inlet_St, self.Inlet_S), self.Outlet)
        self.Outlet.fluid = fluid
        self.Outlet.h = h_C
        self.Outlet._F = m_C   # masse (silencieux : sortie calculee)
        # Propagation bidirectionnelle : si la SORTIE (aval) est imposee -> on
        # remonte les DEUX entrees (P_St = P_C + dP_St->C, P_S = P_C + dP_S->C) ;
        # sinon forward P_C = P_St - dP_St->C.
        if (self.Outlet.P is not None
                and str(getattr(self, "pressure_propagation", "auto")).strip().lower() != "forward"):
            self.Inlet_St.P = self.Outlet.P + self.dP_St_to_C
            self.Inlet_S.P = self.Outlet.P + self.dP_S_to_C
        elif P_St is not None:
            self._set_p_silent(self.Outlet, P_St - self.dP_St_to_C)

        self.df = pd.DataFrame(
            {'ConvergingTee': [self.Timestamp, fluid,
                               m_St, m_S, m_C, self.q_ratio, self.area_ratio_side,
                               self.V_C, self.correlation, self.ksi_St, self.ksi_S,
                               self.dP_St_to_C, self.dP_S_to_C,
                               math.degrees(self.alpha)]},
            index=['Timestamp', 'fluid',
                   'F_St_kgs', 'F_S_kgs', 'F_C_kgs', 'q_ratio', 'Fs_Fc',
                   'V_C_ms', 'correlation', 'ksi_St', 'ksi_S',
                   'dP_St_C_Pa', 'dP_S_C_Pa', 'alpha_deg'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        m_St0 = self.Inlet_St.F or 0.0
        m_S0 = self.Inlet_S.F or 0.0
        tot0 = m_St0 + m_S0
        r_St = (m_St0 / tot0) if tot0 else 0.5   # garde la répartition courante

        def set_flow(m, F):
            m.Inlet_St.F = F * r_St
            m.Inlet_S.F = F * (1.0 - r_St)

        info = [
            "DN: %d mm" % int(self.d_hyd * 1000),
            "Vitesse collecteur: %.2f m/s" % (getattr(self, "V_C", 0.0) or 0.0),
            "ξ droite: %.3f" % (getattr(self, "ksi_St", 0.0) or 0.0),
            "ξ latérale: %.3f" % (getattr(self, "ksi_S", 0.0) or 0.0),
        ]
        return dict(
            dp_series=[("dP_St_to_C", "Branche droite → collecteur"),
                       ("dP_S_to_C", "Branche latérale → collecteur")],
            set_flow=set_flow,
            get_flow=lambda m: (m.Inlet_St.F or 0.0) + (m.Inlet_S.F or 0.0),
            area=self.A,
            title="Courbe de réseau - Té convergent DN%d" % int(self.d_hyd * 1000),
            info=info,
        )

    def Plot(self):
        """DEUX courbes de réseau (perte des deux branches vers le collecteur) vs
        débit combiné, à répartition de débit constante, + point de fonctionnement."""
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
