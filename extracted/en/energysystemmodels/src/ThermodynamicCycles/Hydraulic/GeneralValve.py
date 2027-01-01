"""GeneralValve -- Vanne générique avec coefficient Kv.

Modèle de perte de charge pour vannes utilisant le coefficient Kv.
Le coefficient Kv (ou Cv en unités US) représente le débit volumique
d'eau à 15°C causant une perte de charge de 1 bar.

Formule de perte de charge :
    ΔP = (Q / Kv)² × 10⁵   (Q en m³/h, ΔP en Pa)
    OU
    ΔP = (Q / Kvs)² × Cv_factor × f_ouverture   (avec facteur ouverture)

Conversion Cv (m³/h) <-> ζ (coefficient sans dimension) :
    ζ = 2.148 × 10⁻³ × D⁴_mm / Cv²
    avec D_mm = diamètre nominal en mm

⚠️ CETTE CONSTANTE EST CELLE DU Cv, PAS DU Kv. Elle se dérive de la
définition du coefficient de débit (débit d'eau, ρ = 1000, sous Δp = 1 bar) :

    ζ = 1.5989e-3 × D⁴_mm / Kv²      (constante exacte pour un Kv)
    ζ = 2.1369e-3 × D⁴_mm / Cv²      (la même, via Kv = 0.865 · Cv)

La valeur 2.148e-3 écrite ci-dessus est l'arrondi publié de la seconde
(écart 0.52 %). Lui passer un Kv au lieu d'un Cv surestime ζ d'un facteur
1/0.865² = 1.3365.

zeta_model : 'legacy' (défaut) ou 'iec'
--------------------------------------
'legacy' reproduit BIT À BIT le comportement historique et est conservé
par défaut : l'attribut `Cv` y est celui figé à la construction.

⚠️ Ce comportement historique est faux au-delà de la seule configuration
par défaut. `self.Cv = self.Kvs` n'est évalué qu'une fois, dans __init__,
et n'est jamais rafraîchi : régler `Kvs` après construction — l'usage
normal — laisse ζ inchangé. Erreur mesurée : +33.6 % à Kvs=10, ×100 à
Kvs=100, ×625 à Kvs=250 ; et ζ ignore complètement l'ouverture alors que
ΔP en dépend. En pratique, le ζ 'legacy' ne dépend que de D_mm.

'iec' dérive Cv du Kv EFFECTIF (donc de l'ouverture) via Kv = 0.865 · Cv.
Le basculement du défaut vers 'iec' est un arbitrage humain, pas une
décision de ce module (règle D1 de l'Epic 80).

ΔP n'est affecté par AUCUN des deux modes : il est calculé depuis Kv.

Facteur d'ouverture
-------------------
⚠️ SOURCE NON TRACÉE. Les constantes de `_equal_percentage_curve`
(c = 3.5, plancher 0.001) ne proviennent d'aucune source identifiée.
Fisher ne tabule que des caractéristiques inhérentes normalisées. Elles
sont conservées telles quelles et ne doivent pas être présentées comme
normatives.

DENSITE RELATIVE (option le 08/12/2026, DEFAUT depuis le 09/12/2026 -- VB6,
decision deleguee de Zoheir : source publiee d'abord) :
ANSI/ISA-75.01.01-2002 (IEC 60534-2-1 Mod), eq. 1 p. 14 (relue sur l'image) :
C = Q/N1 . sqrt((rho1/rho0)/dP), d'ou dP = (Q/Kv)^2 . (rho1/rho0) en bar
(N1 = 1 pour Kv, m3/h, bar) ; p. 13 : rho1/rho0 = 1,0 pour l'eau a 15 degC,
rho0 est donc la masse volumique de l'eau a 15 degC (CoolProp, 101 325 Pa :
999,10 kg/m3). DEFAUT ``densite_relative = True`` : le rapport est applique.
``densite_relative = False`` = ancien calcul (sans le rapport), conserve au bit
pres ; son ecart a la norme, sous 3 bar : +0,08 % sur l'eau a 20 degC,
+2,8 % a 80 degC, -4,4 % sur un MEG a 30 % a 0 degC (rho > rho0).

Références :
- IEC 60534-2-1 — équations de dimensionnement des vannes de réglage,
  transposée par ANSI/ISA-75.01.01-2002 dont la p.13 définit C comme
  « Flow coefficient (K_v, C_v) », unité selon IEC 60534-1.
  (Remplace la citation ISO 6358 antérieure, qui traite des composants
  PNEUMATIQUES en écoulement compressible et n'est pas la source d'un Kv
  de liquide.)
- Fisher/Emerson, Control Valve Handbook, 2001, ch.5 p.113 : Kv = 0.865 Cv.
- CRANE TP-410 ed. 2009, Examples 7-27 et 7-28.

Convention Python :
    Inlet  -> port amont
    Outlet -> port aval
    Paramètres : Kvs (m³/h), ouverture (%), D_mm (diamètre nominal mm)

VALIDATION
----------
Contre ASPEN PLUS (VB86) : Al-Malah 2017, *Aspen Plus: Chemical Engineering
Applications*, ch. 8, Fig. 8.17 p. 240 et Fig. 8.18 p. 241 -- eau 10 000 kg/h,
25 °C, 2 atm, Cv 103 (Kv 89,10), F_L 0,83 : ΔP 1 264,4 Pa pour 1 268,4 (-0,31 %),
pression de blocage 0,65134 bar pour 0,651329 (IEC 60534-2-1), indice de
cavitation 0,00636 pour 0,00635854. Scène « Transfert d'eau entre deux bacs
(Aspen Plus, Al-Malah 2017 ch. 8) », tests
``test/PyqtSimulator/test_scenes_validation_publications.py`` et
``test/PyqtSimulator/test_aspen_al_malah_ch8.py``.
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic import control_valve
from ThermodynamicCycles.results_frame import finalize_df, stamp



def rho_eau_15C():
    """rho0 de la densite relative rho1/rho0 : eau a 15 degC (ANSI/ISA-75.01.01-2002,
    symboles p. 13 : << rho1/rho0 = 1.0 for water at 15 degC >>), sous 101 325 Pa."""
    return ThermoPropsSI('D', 'T', 288.15, 'P', 101325.0, 'Water')

class Object(TwoPortPressureMixin):
    """Vanne générique utilisant coefficient Kv pour perte de charge."""

    INTERFACE = {'titre': 'Vanne de régulation 2 voies', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'Kvs', 'l': 'Kv à pleine ouverture', 'u': 'm³/h', 'defaut': 10.0}, {'k': 'ouverture', 'l': 'Ouverture (0 à 1)', 'u': '', 'defaut': 1.0}, {'k': 'D_mm', 'l': 'Diamètre nominal', 'u': 'mm', 'defaut': 50}, {'k': 'F_L', 'l': 'Facteur de récupération de pression', 'u': '', 'defaut': None}, {'k': 'p_v', 'l': "Pression de vapeur à l'entrée", 'u': 'Pa', 'defaut': None}, {'k': 'p_c', 'l': 'Pression critique du fluide', 'u': 'Pa', 'defaut': None}, {'k': 'F_P', 'l': 'Facteur de géométrie de tuyauterie', 'u': '', 'defaut': 1.0}], 'choix': [{'k': 'zeta_model', 'l': 'Modèle du zeta', 'options': ['legacy', 'iec'], 'defaut': 'legacy'}, {'k': 'densite_relative', 'l': 'Correction de densité relative', 'options': [True, False], 'defaut': True}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'Q_m3_h', 'l': 'Débit volumique', 'u': 'm³/h'}, {'k': 'Kv_effective', 'l': 'Kv effectif', 'u': ''}, {'k': 'zeta', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'choked', 'l': 'Écoulement bloqué', 'u': ''}, {'k': 'cavitation_state', 'l': 'État de cavitation', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Outlet.callback = self.on_pressure_change
        self.df = []

        # Paramètres
        self.Kvs = 10.0  # Coefficient Kv à ouverture maximale (m³/h)
        self.ouverture = 1.0  # Position d'ouverture (0.0 à 1.0 = 0% à 100%)
        self.D_mm = 50  # Diamètre nominal (mm)
        self.Cv = self.Kvs  # Alias US fige a la construction (mode 'legacy')

        # Modele du zeta EXPORTE. 'legacy' = comportement historique bit-a-bit
        # (defaut, regle D1). 'iec' = Cv derive du Kv effectif, Fisher p.113.
        self.zeta_model = 'legacy'

        # Dimensionnement normalise (story 80-13) -- tous OPTIONNELS.
        # None => la grandeur n'est pas evaluee et le comportement est inchange.
        self.F_L = None   # facteur de recuperation de pression (constructeur)
        self.p_v = None   # pression de vapeur absolue a l'entree (Pa)
        self.p_c = None   # pression critique absolue du fluide (Pa)
        self.F_P = 1.0    # geometrie de tuyauterie ; 1.0 = sans raccords (AC6)
        self.F_LP = None  # recuperation AVEC raccords ; NE se deduit PAS de
        #                   F_L et F_P (Fisher p.114 : depend de somme(K1),
        #                   Cv, d et N2). Entree utilisateur, jamais calculee
        #                   ici. Utiliser control_valve.flp_factor() en amont.

        # Caractéristique d'ouverture (pour vannes avec ouverture partielle)
        self.cv_curve = self._equal_percentage_curve  # Par défaut logarithmique

        # Résultats
        self.rho = 998.2  # kg/m³
        self.eta = None  # Viscosité dynamique (Pa·s)
        self.V = None  # Vitesse (m/s)
        self.Re = None  # Nombre de Reynolds
        self.Kv_effective = None  # Kv à l'ouverture actuelle (m³/h)
        self.zeta = None  # Coefficient de perte (-)
        self.delta_P = 0  # Perte de charge (Pa)
        self.densite_relative = True  # defaut (VB6) : dP x rho1/rho0 (ISA-75.01.01 eq. 1) ; False = ancien calcul
        self.m_flow = None  # Débit massique (kg/s)
        self.Q_m3_h = None  # Débit volumique (m³/h)

        # Sorties de dimensionnement (None tant que F_L/p_v/p_c ne sont pas fournis)
        self.choked = None            # True/False : ecoulement bloque
        self.q_max = None             # debit maximal admissible (m³/h)
        self.dp_max = None            # perte de charge maximale admissible (Pa)
        self.cavitation_state = None  # 'aucune' | 'cavitation' | 'flashing'

    def on_pressure_change(self):
        """Callback appelé lors d'un changement de pression."""
        self.calculate()

    def set_opening(self, opening_percent):
        """Définit l'ouverture de la vanne (0-100%)."""
        self.ouverture = max(0.0, min(1.0, opening_percent / 100.0))
        self.calculate()

    def calculate(self):
        """Calcule la perte de charge selon le coefficient Kv."""
        stamp(self)  # horodatage commun (results_frame)
        self.m_flow = self.Inlet.F

        # Propriétés du fluide
        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        self.eta = ThermoPropsSI('V', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

        # Débit volumique
        self.Q_m3_h = (self.Inlet.F * 3600) / self.rho if self.rho > 0 else 0

        # Kv effectif selon l'ouverture (courbe de vanne)
        self.Kv_effective = self.Kvs * self.cv_curve(self.ouverture)

        # Perte de charge : ΔP = (Q / Kv)² × 10⁵  (Q en m³/h, résultat en Pa)
        if self.Kv_effective > 0:
            self.delta_P = ((self.Q_m3_h / self.Kv_effective)**2) * 1e5
            if self.densite_relative:
                self.delta_P *= self.rho / rho_eau_15C()
        else:
            self.delta_P = float('inf')  # Vanne fermée

        # Convertir en coefficient ζ pour cohérence avec autres modèles
        # ζ = 2.148×10⁻³ × D⁴_mm / Cv²
        if self.zeta_model == 'legacy':
            # Comportement historique conserve BIT A BIT (regle D1) : self.Cv
            # est celui fige dans __init__, il ne suit ni Kvs ni l'ouverture.
            cv_for_zeta = self.Cv
        elif self.zeta_model == 'iec':
            # Cv derive du Kv EFFECTIF : Kv = 0.865 . Cv
            # Fisher, Control Valve Handbook, 2001, ch.5, p.113.
            cv_for_zeta = control_valve.kv_to_cv(self.Kv_effective)
        else:
            raise ValueError(
                "zeta_model inconnu : %r (attendu 'legacy' ou 'iec')"
                % (self.zeta_model,))

        if cv_for_zeta > 0:
            self.zeta = (2.148e-3 * (self.D_mm**4)) / (cv_for_zeta**2)
        else:
            self.zeta = 0

        # Dimensionnement normalise : cavitation et ecoulement bloque (AC4/AC5).
        # Evalue SEULEMENT si les trois donnees constructeur/fluide sont fournies.
        self.choked = None
        self.q_max = None
        self.dp_max = None
        self.cavitation_state = None
        if (self.F_L is not None and self.p_v is not None
                and self.p_c is not None and self.Kv_effective > 0):
            # Kv, m³/h et bar forment un jeu coherent : par definition du Kv,
            # Q = Kv.sqrt(dp_bar/Gf), donc N1 = 1.0 dans ces unites.
            p1_bar = self.Inlet.P / 1e5
            gf = self.rho / 1000.0
            # F_LP NE SE DEDUIT PAS de F_L et F_P : Fisher (CVH 2001, ch.5,
            # p.114) le calcule depuis somme(K1), Cv, d et N2, donnees de
            # geometrie que ce modele ne porte pas. Il est donc une ENTREE
            # optionnelle. Absent -> cas sans raccords attenants, recuperation
            # = F_L. Aucune valeur n'est inventee ici.
            use_flp = self.F_LP is not None
            dp_max_bar = control_valve.dp_max_liquid(
                p1_bar, self.p_v / 1e5, self.p_c / 1e5,
                fl=(None if use_flp else self.F_L),
                flp=(self.F_LP if use_flp else None),
                fp=(self.F_P if use_flp else None))
            self.dp_max = dp_max_bar * 1e5
            if dp_max_bar > 0:
                self.q_max = control_valve.q_max_liquid(
                    self.Kv_effective, p1_bar, self.p_v / 1e5,
                    self.p_c / 1e5, gf,
                    n1=1.0,
                    fl=(None if use_flp else self.F_L),
                    flp=(self.F_LP if use_flp else None),
                    fp=(self.F_P if use_flp else None))
            # dp_max <= 0 : q_max reste None. L'equation du debit bloque est
            # hors domaine (elle leve control_valve.OutOfRangeError) et
            # aucune valeur n'est fabriquee pour combler la case.
            self.choked = self.delta_P >= self.dp_max
            if self.choked and self.dp_max > 0:
                # AC5 : jamais de debit extrapole au-dela du blocage.
                self.delta_P = self.dp_max
            # dp_max <= 0 signifie p1 < FF.pv : l'ENTREE de la vanne est deja
            # sous la pression de vapeur du fluide. Le plafond de Fisher
            # (CVH 2001, ch.5, p.114) n'y est pas applicable -- l'appliquer
            # publierait une perte de charge NEGATIVE, donc une pression aval
            # SUPERIEURE a l'amont. La perte de charge est laissee telle
            # quelle et l'etat est signale par choked / cavitation_state.
            p2_bar = p1_bar - self.delta_P / 1e5
            self.cavitation_state = control_valve.cavitation_state(
                self.delta_P / 1e5, dp_max_bar, p2_bar, self.p_v / 1e5)

        # Nombre de Reynolds (pour information)
        d_hyd = math.sqrt((4 * (math.pi * self.D_mm**2 / 4)) / math.pi) / 1000
        A = (math.pi * d_hyd**2) / 4
        self.V = self.Inlet.F / (self.rho * A) if A > 0 else 0
        self.Re = self._calculate_reynolds(self.rho, self.V, d_hyd, self.eta)

        # Propagation de pression
        self.Outlet.h = self.Inlet.h
        self.Outlet.F = self.Inlet.F
        self.Outlet.fluid = self.Inlet.fluid

        # Nature du fluide (fluid_regime) : liquide inchange ; gaz au-dela de
        # 10 % de perte -> masse volumique moyenne ; vapeur humide -> refus.
        self.delta_P = self._adapt_dp_to_fluid(self.delta_P, self.Inlet.P, None, False)
        # Outlet.P IMPOSEE -> on remonte Inlet.P ; Outlet.P calculee par nous au
        # tour precedent -> calcul direct (VB62, regle de TwoPortPressureMixin)
        if self._pp_prefer_upstream(self.Inlet.P, self.Outlet.P):
            self._pp_outlet_value = None
            # Mode inverse
            self.Inlet.P = self.delta_P + self.Outlet.P
        else:
            # Mode direct
            if self.Inlet.P is not None:
                p_out = self.Inlet.P - self.delta_P
                if not p_out > 0.0:
                    # Garde-fou (corrige le 28/09/2026, defaut releve par le
                    # guide) : sans lui, Outlet.P negatif partait vers CoolProp,
                    # qui levait un ValueError de flash illisible. Meme forme de
                    # message que StraightPipe.
                    raise ValueError(
                        "GeneralValve : pression de sortie non physique (%.0f Pa) -- "
                        "la perte de charge (%.0f Pa a %.3g m3/h, Kv effectif "
                        "%.3g m3/h, ouverture %.0f %%) depasse la pression "
                        "d'entree (%.0f Pa). Ouvrir la vanne, reduire le debit, "
                        "ou renseigner F_L, p_v et p_c pour plafonner la perte "
                        "au debit bloque."
                        % (p_out, self.delta_P, self.Q_m3_h, self.Kv_effective,
                           self.ouverture * 100, self.Inlet.P))
                self._pp_outlet_value = p_out
                self.Outlet.P = p_out

        # Logging
        self.df = pd.DataFrame(
            {
                'GeneralValve': [
                    self.Timestamp,
                    self.Inlet.fluid,
                    round(self.Q_m3_h, 3),
                    round(self.Kv_effective, 2),
                    round(self.ouverture * 100, 1),
                    round(self.delta_P, 1),
                    round(self.Inlet.P, 0),
                    round(self.Outlet.P, 0),
                ]
            },
            index=[
                'Timestamp',
                'fluid',
                'Q (m³/h)',
                'Kv_eff (m³/h)',
                'Ouverture (%)',
                'ΔP (Pa)',
                'P_in (Pa)',
                'P_out (Pa)',
            ]
        )
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    @staticmethod
    def _calculate_reynolds(rho, V, d_hyd, eta):
        """Calcule le nombre de Reynolds."""
        if eta > 0:
            return (rho * V * d_hyd) / eta
        return 0

    @staticmethod
    def _equal_percentage_curve(opening_fraction):
        """
        Courbe caractéristique à pourcentage égal (logarithmique).
        Ouverture 0→1 → Kv multiplie par un facteur exponentiel.
        """
        if opening_fraction <= 0:
            return 0.001  # Presque fermée
        elif opening_fraction >= 1.0:
            return 1.0
        else:
            # Courbe logarithmique : Kv/Kvs = exp(c × (opening - 1))
            # avec c ≈ 3.5 pour un taux 50:1 typique
            c = 3.5
            return math.exp(c * (opening_fraction - 1))

    @staticmethod
    def _linear_curve(opening_fraction):
        """Courbe caractéristique linéaire (simple proportionnalité)."""
        return max(0, min(1.0, opening_fraction))

    def network_plot_kwargs(self):
        """Arguments pour le tracé de courbe réseau."""
        return {
            'model': self,
            'x_label': 'Débit (m³/h)',
            'y_label': 'ΔP (Pa)',
            'title': f'Vanne - Kvs={self.Kvs} m³/h, Ouverture={self.ouverture*100:.0f}%',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        # Plage de débits
        Q_min = 0.1
        Q_max = max(self.Kvs * 2, 50) if self.Kvs > 0 else 50
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            kv_eff = self.Kvs * self.cv_curve(self.ouverture)
            if kv_eff > 0:
                dP = ((Q / kv_eff)**2) * 1e5  # Pa
                if self.densite_relative and self.rho:
                    dP *= self.rho / rho_eau_15C()
            else:
                dP = float('inf')
            delta_P_array.append(dP)

        fig, ax = plt.subplots()
        ax.plot(Q_array, delta_P_array, 'b-', linewidth=2, label=f'Kv={self.Kv_effective:.2f} m³/h')
        ax.scatter([self.Q_m3_h], [self.delta_P], color='red', s=100, zorder=5, label='Point actuel')
        ax.set_xlabel('Débit (m³/h)')
        ax.set_ylabel('ΔP (Pa)')
        ax.set_title(f'Vanne générique : Kvs={self.Kvs} m³/h, Ouverture={self.ouverture*100:.0f}%')
        ax.grid(True)
        ax.legend()
        return fig
