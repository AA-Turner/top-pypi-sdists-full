"""DivergingTee -- te divergent (Idel'chik, Diagrammes 7.18 et 7.20).

Un seul flux entrant (port commun C, "combined") se separe en deux flux sortants :
- branche straight (St) : continue dans l'axe (section Fst = Fc)
- branche side (S)      : derive a un angle alpha (section Fs)

SOURCE PRIMAIRE (correlation 'idelchik', DEFAUT depuis 2026-09)
----------------------------------------------------------------
I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed., Begell House,
2008 (exemplaire detenu, `bibliographie/`), tes divergents du type
Fs + Fst > Fc, Fst = Fc :
  - Diagramme 7.20 (No 1), p.525 : PASSAGE DROIT, alpha = 0-90 deg ;
  - Diagramme 7.18, p.523 : BRANCHE LATERALE, alpha = 0-90 deg.

Avec q = Qs/Qc, fs = Fs/Fc et w = ws/wc = q/fs (rapport des vitesses) :

    Passage droit (Diag. 7.20) :  zeta_c.st = tau_st . q^2
        fs <= 0.4              : tau_st = 0.4
        fs >  0.4 et q <= 0.5  : tau_st = 2 (2q - 1)     (negatif : recuperation)
        fs >  0.4 et q >  0.5  : tau_st = 0.3 (2q - 1)

    Branche (Diag. 7.18) :
        alpha < 90 deg          : zeta_c.s = A' [1 + w^2 - 2 w cos(alpha)]
                                  A' = 1.0 retenu (la source renvoie a la
                                  Figure 7.1, un abaque non transcrit -> signale)
        alpha = 90, hs/hc <= 2/3: zeta_c.s = 1 + w^2
        alpha = 90, hs/hc = 1   : zeta_c.s = 1 + 0.3 w^2   (jusqu'a w ~ 2)
        (hs/hc = hauteur de la branche / hauteur du collecteur ; pour des
        tubes circulaires hs/hc = Ds/Dc = sqrt(fs). Entre 2/3 et 1 la source
        ne dit rien : interpolation lineaire du coefficient de w^2 entre 1.0
        et 0.3, signalee par `domain_note`.)

Les deux coefficients sont rapportes a rho.wc^2/2 (vitesse du collecteur).

⚠️ CE QUE LA CORRELATION HISTORIQUE ('legacy') FAISAIT
--------------------------------------------------------
    ksi_St = 0.04 + 0.65 q + 0.05 q^2
    ksi_S  = (1.00 + 0.20 q^2) sin(alpha)

  - Le passage droit ne reproduit aucune table d'Idel'chik : a sections
    egales (fs = 1 > 0.4) et q = 0.5, la source donne 0.0 (tau_st = 0) la ou
    le polynome rend 0.377. A q = 0.2 la source donne -0.048 (recuperation
    de pression statique), le polynome +0.172. Le polynome SURESTIME
    systematiquement le passage droit, ce que la story 80-14 avait mesure
    sans en identifier l'origine.
  - La branche a 90 deg, sections egales, est bien de la forme 1 + c.q^2,
    mais avec c = 0.20 au lieu du 0.30 imprime (Diag. 7.18, colonne
    hs/hc = 1.0 : 1.30 a w = 1) : -8 % a q = 1.
  Disponible bit a bit : `tee.correlation = 'legacy'`.

Convention Python :
    Inlet     -> port C (combined, entree)
    Outlet_St -> port St (straight, sortie axe)
    Outlet_S  -> port S (side, sortie laterale)
    L'utilisateur impose F_C en entree et F_S sur la branche side.
    F_St est calcule par bilan masse : F_St = F_C - F_S.
    Parametres : d_hyd (collecteur), d_hyd_side (branche, defaut = d_hyd),
                 alpha (rad), correlation
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort import composition as melange
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


SOURCE = ("I. E. Idel'chik, Handbook of Hydraulic Resistance, 4th ed., "
          "Begell House, 2008, Diagram 7.18 p.523 (side branch) and "
          "Diagram 7.20 p.525 (straight passage)")

CORRELATIONS = ('idelchik', 'legacy')

#: Diag. 7.20, table 1 (Fs/Fc <= 0.4) : zeta_c.st = f(Qs/Qc).
ZETA_ST_FS_LE_04_TABLE = ((0.0, 0.0), (0.1, 0.004), (0.2, 0.016), (0.3, 0.036),
                          (0.4, 0.064), (0.5, 0.100), (0.6, 0.144),
                          (0.7, 0.196), (0.8, 0.256), (0.9, 0.324), (1.0, 0.40))

#: Diag. 7.18, colonne alpha = 90 deg, hs/hc = 1.0 : zeta_c.s = f(ws/wc).
ZETA_S_90_H1_TABLE = ((0.0, 1.0), (0.1, 1.0), (0.2, 1.01), (0.4, 1.05),
                      (0.6, 1.11), (0.8, 1.19), (1.0, 1.30), (1.2, 1.43),
                      (1.4, 1.59), (1.6, 1.77), (2.0, 2.20))

#: Diag. 7.18, colonne alpha = 90 deg, hs/hc <= 2/3 : zeta'_c.s = f(ws/wc).
ZETA_S_90_H23_TABLE = ((0.0, 1.0), (0.1, 1.01), (0.2, 1.04), (0.4, 1.16),
                       (0.6, 1.35), (0.8, 1.64), (1.0, 2.00), (1.2, 2.44),
                       (1.4, 2.96), (1.6, 3.54), (2.0, 4.60))


def idelchik_tau_st(q, area_ratio_side):
    """tau_st du Diagramme 7.20 (No 1, Fs + Fst > Fc, Fst = Fc)."""
    q = float(q)
    fs = float(area_ratio_side)
    if fs <= 0.4:
        return 0.4
    if q <= 0.5:
        return 2.0 * (2.0 * q - 1.0)
    return 0.3 * (2.0 * q - 1.0)


def zeta_diverging_idelchik(q, area_ratio_side=1.0, alpha_rad=math.pi / 2,
                            height_ratio=None):
    """Coefficients (zeta_c.s, zeta_c.st, note) d'un te divergent Fst = Fc.

    q = Qs/Qc, rapportes a rho.wc^2/2. `height_ratio` = hs/hc ; None ->
    sqrt(Fs/Fc) (tubes circulaires).
    """
    q = float(q)
    fs = float(area_ratio_side)
    if fs <= 0:
        raise ValueError("Fs/Fc doit etre > 0, recu %r" % (fs,))
    if not 0.0 <= q <= 1.0:
        raise ValueError("Qs/Qc doit etre dans [0, 1], recu %r" % (q,))
    alpha = float(alpha_rad)
    w = q / fs
    notes = []
    zeta_st = idelchik_tau_st(q, fs) * q ** 2

    if abs(alpha - math.pi / 2) < 1e-9:
        h = math.sqrt(fs) if height_ratio is None else float(height_ratio)
        if h >= 1.0:
            c = 0.3
        elif h <= 2.0 / 3.0:
            c = 1.0
        else:
            c = 1.0 + (h - 2.0 / 3.0) / (1.0 / 3.0) * (0.3 - 1.0)
            notes.append("hs/hc = %.2f entre 2/3 et 1 : coefficient de w^2 "
                         "interpole lineairement entre 1.0 et 0.3 (la source "
                         "ne publie que les deux bornes)" % h)
        zeta_s = 1.0 + c * w ** 2
        if w > 2.0:
            notes.append("ws/wc = %.2f > 2 : hors domaine (Diag. 7.18 : la "
                         "forme 1 + 0.3 w^2 vaut jusqu'a w ~ 2 ; la table "
                         "hs/hc <= 2/3 s'ecarte de 1 + w^2 au-dela de w = 2)"
                         % w)
    else:
        zeta_s = 1.0 + w ** 2 - 2.0 * w * math.cos(alpha)
        notes.append("alpha = %.0f deg : A' pris egal a 1.0 (abaque Figure "
                     "7.1 non transcrit)" % math.degrees(alpha))
    return zeta_s, zeta_st, "; ".join(notes)


def zeta_diverging_legacy(q, alpha_rad=math.pi / 2):
    """Polynomes historiques (non sources), conserves pour reproductibilite."""
    q = float(q)
    zeta_st = 0.04 + 0.65 * q + 0.05 * q ** 2
    zeta_s = (1.00 + 0.20 * q ** 2) * math.sin(alpha_rad)
    return zeta_s, zeta_st, ''


class Object(TwoPortPressureMixin):
    INTERFACE = {
        'titre': 'Té divergent', 'entrees': ['Inlet'], 'sorties': ['Outlet_St', 'Outlet_S'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre du collecteur', 'u': 'm', 'defaut': 0.04}, {'k': 'd_hyd_side', 'l': 'Diamètre de la dérivation (défaut = collecteur)', 'u': 'm', 'defaut': None}, {'k': 'alpha', 'l': 'Angle de la dérivation', 'u': 'rad', 'defaut': None}], 'choix': [{'k': 'correlation', 'l': 'Corrélation', 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'}], 'resultats': [{'k': 'dP_C_to_St', 'l': 'Perte de charge vers le passage droit', 'u': 'Pa'}, {'k': 'dP_C_to_S', 'l': 'Perte de charge vers la dérivation', 'u': 'Pa'}, {'k': 'ksi_St', 'l': 'Coefficient passage droit', 'u': ''}, {'k': 'ksi_S', 'l': 'Coefficient dérivation', 'u': ''}, {'k': 'q_ratio', 'l': 'Part du débit en dérivation', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()         # port C (combined)
        self.Outlet_St = FluidPort()     # port straight
        self.Outlet_S = FluidPort()      # port side branch

        # Propagation de pression backend : la sortie principale (straight) est la
        # reference aval. Si Outlet_St.P est imposee -> on remonte l'entree.
        self._pp_busy = False
        self.Outlet_St.callback = self._on_pressure_change

        # Parametres
        self.d_hyd = 0.04                # m -- diametre commun (collecteur = passage droit)
        self.d_hyd_side = None           # m -- diametre de la branche (None = d_hyd)
        self.height_ratio = None         # hs/hc (None = sqrt(Fs/Fc), tubes circulaires)
        self.alpha = math.pi / 2         # rad -- angle de la branche (defaut 90°)
        self.correlation = 'idelchik'    # 'idelchik' (Diag. 7.18/7.20) | 'legacy'

        # Sorties
        self.rho = None
        self.A = None
        self.A_side = None
        self.V_C = None
        self.q_ratio = None              # Q_s / Q_c
        self.area_ratio_side = None      # Fs / Fc
        self.ksi_St = None
        self.ksi_S = None
        self.domain_note = ''
        self.dP_C_to_St = None
        self.dP_C_to_S = None
        self.df = []

    def _coefficients(self, q):
        if self.correlation not in CORRELATIONS:
            raise ValueError("correlation inconnue %r ; attendu %s"
                             % (self.correlation, " | ".join(CORRELATIONS)))
        if self.correlation == 'legacy':
            return zeta_diverging_legacy(q, self.alpha)
        return zeta_diverging_idelchik(q, self.area_ratio_side, self.alpha,
                                       self.height_ratio)

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        fluid = self.Inlet.fluid
        # Pression connue pour le rho : entree sinon sortie principale (remontee aval).
        P = self.Inlet.P if self.Inlet.P is not None else self.Outlet_St.P
        h = self.Inlet.h
        m_C = self.Inlet.F if self.Inlet.F is not None else 0.0
        m_S = self.Outlet_S.F if self.Outlet_S.F is not None else 0.0

        # Bilan masse : m_St = m_C - m_S
        m_St = m_C - m_S
        if m_St < 0:
            raise ValueError("DivergingTee : F_S > F_C (impossible)")

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        d_side = self.d_hyd_side if self.d_hyd_side is not None else self.d_hyd
        self.A = math.pi * self.d_hyd ** 2 / 4
        self.A_side = math.pi * d_side ** 2 / 4
        self.area_ratio_side = self.A_side / self.A
        self.V_C = m_C / (self.rho * self.A) if self.A > 0 else 0.0
        self.q_ratio = m_S / m_C if m_C > 0 else 0.0

        self.ksi_S, self.ksi_St, self.domain_note = self._coefficients(self.q_ratio)

        # Pertes (referencees a V_C)
        dynamic_C = 0.5 * self.rho * self.V_C ** 2
        self.dP_C_to_St = self.ksi_St * dynamic_C
        self.dP_C_to_S = self.ksi_S * dynamic_C

        # Nature du fluide (fluid_regime) : liquide inchange, gaz au-dela de
        # 10 % de perte -> masse volumique moyenne, vapeur humide -> refus.
        self.fluid_regime = self.quality = self.flow_method = None
        upstream = self.Inlet.P is None
        self.dP_C_to_St = self._adapt_branch_dp(self.dP_C_to_St, fluid, P, h, upstream)
        self.dP_C_to_S = self._adapt_branch_dp(self.dP_C_to_S, fluid, P, h, upstream)

        # Connecteurs sortie
        # Un te divergent partage un DEBIT, pas des especes : les deux branches
        # portent la composition de l'amont (`composition.split`).
        melange.split(self.Inlet, (self.Outlet_St, self.Outlet_S))
        self.Outlet_St.fluid = fluid
        self.Outlet_St.h = h
        self.Outlet_St._F = m_St
        self.Outlet_S.fluid = fluid
        self.Outlet_S.h = h
        self.Outlet_S._F = m_S

        # Propagation bidirectionnelle : si la SORTIE PRINCIPALE (straight) est
        # imposee (aval) -> on remonte l'entree P_C = P_St + dP_C->St, puis la
        # branche laterale P_S = P_C - dP_C->S. Sinon forward depuis l'entree.
        if (self.Outlet_St.P is not None
                and str(getattr(self, "pressure_propagation", "auto")).strip().lower() != "forward"):
            P_C = self.Outlet_St.P + self.dP_C_to_St
            self.Inlet.P = P_C
            self.Outlet_S.P = P_C - self.dP_C_to_S
        elif self.Inlet.P is not None:
            self._set_p_silent(self.Outlet_St, self.Inlet.P - self.dP_C_to_St)
            self.Outlet_S.P = self.Inlet.P - self.dP_C_to_S

        self.df = pd.DataFrame(
            {'DivergingTee': [self.Timestamp, fluid,
                              m_C, m_St, m_S, self.q_ratio, self.area_ratio_side,
                              self.V_C, self.correlation, self.ksi_St, self.ksi_S,
                              self.dP_C_to_St, self.dP_C_to_S,
                              math.degrees(self.alpha)]},
            index=['Timestamp', 'fluid',
                   'F_C_kgs', 'F_St_kgs', 'F_S_kgs', 'q_ratio', 'Fs_Fc',
                   'V_C_ms', 'correlation', 'ksi_St', 'ksi_S',
                   'dP_C_St_Pa', 'dP_C_S_Pa', 'alpha_deg'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        m_C0 = self.Inlet.F or 0.0
        ratio = (self.Outlet_S.F or 0.0) / m_C0 if m_C0 else 0.5   # part branche latérale

        def set_flow(m, F):
            m.Inlet.F = F
            m.Outlet_S.F = F * ratio

        info = [
            "DN: %d mm" % int(self.d_hyd * 1000),
            "Vitesse collecteur: %.2f m/s" % (getattr(self, "V_C", 0.0) or 0.0),
            "ξ vers droite: %.3f" % (getattr(self, "ksi_St", 0.0) or 0.0),
            "ξ vers latérale: %.3f" % (getattr(self, "ksi_S", 0.0) or 0.0),
        ]
        return dict(
            dp_series=[("dP_C_to_St", "Collecteur → branche droite"),
                       ("dP_C_to_S", "Collecteur → branche latérale")],
            set_flow=set_flow,
            get_flow=lambda m: m.Inlet.F,
            area=self.A,
            title="Courbe de réseau - Té divergent DN%d" % int(self.d_hyd * 1000),
            info=info,
        )

    def Plot(self):
        """DEUX courbes de réseau (perte du collecteur vers chaque branche) vs
        débit combiné, à répartition de débit constante, + point de fonctionnement."""
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
