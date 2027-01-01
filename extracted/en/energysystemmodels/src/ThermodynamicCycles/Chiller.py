# =============================================================================
# Chiller Model (Evaporator + Compressor + Desuperheater + Condenser + Expansion_Valve)
# =============================================================================

import logging
import CoolProp.CoolProp as CP
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.Evaporator import Evaporator
from ThermodynamicCycles.Compressor import Compressor
from ThermodynamicCycles.Desuperheater import Desuperheater
from ThermodynamicCycles.Expansion_Valve import Expansion_Valve
from ThermodynamicCycles.Condenser import Condenser
from ThermodynamicCycles.Connect import Fluid_connect

from ThermodynamicCycles import Temperature_Entropy_Chart
from ThermodynamicCycles.results_frame import tableaux_demandes, with_timestamp

class Object:
    """Groupe frigorifique assemblé : évaporateur, compresseur, désurchauffeur,
    condenseur et détendeur.

    VALIDATION
    ----------
    Moran & Shapiro 2003 (`moran_2003`), ch. 8, **Examples 8.5, 8.6, 8.7
    p. 212-216** (R-134a, 0,08 kg/s, vapeur saturée à l'aspiration) :
    W = 1,4 / 2,48 / 3,1 kW, Q = 3,67 / 3,23 / 3,41 tonnes (211 kJ/min),
    COP = 9,24 / 4,57 / 3,86 publiés. La classe rend 1,409 / 2,498 / 3,123 kW,
    3,700 / 3,250 / 3,434 tonnes, COP 9,236 / 4,575 / 3,867 (écarts ≤ 0,8 %,
    tables R-134a du livre contre CoolProp). Test :
    ``test/ThermodynamicCycles/test_chiller_moran_2003_exemples_8_5_8_7.py``
    (10 tests). Scène PyqtSimulator : « 2 - Froid et cryogenie / Groupe frigorifique assemble (Moran 2003 ex. 8.5 a 8.7) » (exemple par défaut) (nœud 450).

    Arpagaus et al. 2018 (`arpagaus_2018`), **table 9 p. 26** du manuscrit (pompe
    à chaleur haute température, 60/130 °C, rendement 0,7) : COP et puissance
    volumique à 0,5 % près pour R1233zd(E), R245fa, R600, R601, R365mfc,
    R1336mzz(Z) et Novec 649. ÉCARTS : R1234ze(Z), COP 2,94 pour 3,06 publié ;
    SES36, refoulement diphasique (refusé) là où l'article donne 138,6 °C ;
    R1224yd(Z) absent de CoolProp. L'article utilise les propriétés d'EES.
    Surchauffe minimale du R600, p. 23 : 5, 18 et 14 K à 1 K près. Test :
    ``test/ThermodynamicCycles/test_fluides_sans_conductivite.py``.

    M. Bernier, Design et efficacité énergétique en mécanique du bâtiment, École Polytechnique de
    Montréal, 2000 (``bernier_2000``), **Exemple 5.1 p. 210-211** (cycle idéal, condensation à 100 °F,
    évaporation à 10 puis 40 °F ; le fluide, non nommé, est le R-12 : pressions du diagramme retrouvées à
    0,2 %). Classe / document, en Btu/lb : effet réfrigérant 47,43 / 48,20 et 50,66 / 51,55 ; travail
    11,50 / 11,54 et 7,17 / 7,49 ; puissance 1,144 / 1,13 et 0,667 / 0,683 HP par tonne (+1,2 % et −2,3 %).
    Tolérances : 2 % sur l'effet, 5 % sur le travail, 3 % sur la puissance par tonne (enthalpies du
    document lues sur un diagramme ancien du R-12, CoolProp ici). La figure 5.8 du document, légendée
    R-22, porte des pressions de R-12. Test :
    ``test/Reference/test_vb178_groupe_frigorifique_bernier.py`` (25/12/2026, VB178).
    """

    INTERFACE = {'titre': 'Groupe froid (cycle à compression)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'fluid', 'l': 'Fluide frigorigène', 'u': '', 'defaut': 'R134a'}], 'choix': [], 'resultats': [{'k': 'EER', 'l': 'Efficacité frigorifique (EER)', 'u': ''}, {'k': 'COP', 'l': 'Coefficient de performance chaud', 'u': ''}, {'k': 'Q_evap_W', 'l': 'Puissance frigorifique', 'u': 'W'}, {'k': 'W_comp_W', 'l': 'Puissance du compresseur', 'u': 'W'}, {'k': 'Q_cond_W', 'l': 'Puissance de condensation', 'u': 'W'}, {'k': 'T_discharge_degC', 'l': 'Température de refoulement', 'u': '°C'}]}

    def __init__(self, fluid='R134a', evap_params=None, comp_params=None, cond_params=None):
        # Horloge de la simulation : posee par l'appelant, sinon datee au
        # premier calcul. Le composite la propage a ses cinq composants, sans
        # quoi une iteration quasi dynamique ne serait datable qu'a moitie.
        self.Timestamp = None

        # Initialize chiller components
        self.EVAP = Evaporator.Object()
        self.COMP = Compressor.Object()
        self.DESURCH = Desuperheater.Object()
        self.COND = Condenser.Object()
        self.DET = Expansion_Valve.Object()

        # Set fluid for all components
        self.fluid = fluid
        self.EVAP.fluid = self.fluid
        self.COMP.fluid = self.fluid
        self.DESURCH.fluid = self.fluid
        self.COND.fluid = self.fluid
        self.DET.fluid = self.fluid

        # Set parameters for each component
        self.set_evaporator_parameters(evap_params)
        self.set_compressor_parameters(comp_params)
        self.set_condenser_parameters(cond_params)

        self.points=[]

    def set_evaporator_parameters(self, params):
        if params:
            self.EVAP.Ti_degC= params.get('Ti_degC', 5)
            self.EVAP.surchauff = params.get('surchauff', 2)
            self.EVAP.Inlet.F = params.get('F', 1)
            

    def set_compressor_parameters(self, params):
        if params:
            self.COMP.Tcond_degC = params.get('Tcond_degC', 40)
            self.COMP.eta_is = params.get('eta_is', 0.8)
            self.COMP.Tdischarge_target = params.get('Tdischarge_target', 80)
            # Compression humide (refoulement diphasique) : refusee sauf accord
            # explicite (item 2m ; `Compressor.WetDischargeError`).
            self.COMP.allow_wet_discharge = bool(params.get('allow_wet_discharge', False))
            if 'Q_comp' in params:
                self.COMP.Q_comp = params['Q_comp']

    def set_condenser_parameters(self, params):
        if params:
            self.COND.subcooling = params.get('subcooling', 2)

    def calculate_cycle(self):
        # Calculation algorithm
        E = self.EVAP                            # VB49 : sinon TypeError de CoolProp
        if E.Ti_degC is None and E.LP_bar is None and E.Inlet.P is None:
            raise ValueError("Chiller : temperature d'evaporation manquante ; donner evap_params = "
                             "{'Ti_degC': ..., 'surchauff': ..., 'F': ...}")
        if E.Inlet.F is None:
            raise ValueError("Chiller : debit de fluide frigorigene manquant (evap_params['F'], kg/s)")
        with_timestamp(self)
        for composant in (self.EVAP, self.COMP, self.DESURCH, self.COND,
                          self.DET):
            composant.Timestamp = self.Timestamp
        self.EVAP.Inlet.h = ThermoPropsSI('H', 'P', 1 * 1e5, 'T', 40 + 273.15, self.fluid)
        self.EVAP.calculate() 
        Fluid_connect(self.COMP.Inlet, self.EVAP.Outlet)
        self.COMP.calculate()
        Fluid_connect(self.DESURCH.Inlet, self.COMP.Outlet)
        self.DESURCH.calculate()
        Fluid_connect(self.COND.Inlet, self.DESURCH.Outlet)
        self.COND.calculate()
        Fluid_connect(self.DET.Inlet, self.COND.Outlet)
        Fluid_connect(self.DET.Outlet, self.EVAP.Inlet)
        self.DET.calculate()
        Fluid_connect(self.EVAP.Inlet, self.DET.Outlet)
        self.EVAP.calculate() # Recalculate evaporator

        self.EER = self.EVAP.Q_evap / self.COMP.Q_comp
        self.Q_condTot = self.COND.Q_cond + self.DESURCH.Qdesurch
        self.COP = self.Q_condTot / self.COMP.Q_comp
        # Grandeurs à plat, lisibles par le bus de signaux (les composants
        # imbriqués ne sont pas parcourus par list_model_signals).
        self.Q_evap_W = self.EVAP.Q_evap
        self.W_comp_W = self.COMP.Q_comp
        self.T_discharge_degC = self.COMP.Outlet.T - 273.15
        # Titre au refoulement si compression humide acceptee, None sinon. Le
        # desurchauffeur recoit alors un melange et publie Qdesurch < 0 (il
        # porte le melange a la rosee) : seule la somme Q_condTot a un sens
        # physique, et elle reste exacte (F * (h_refoulement - h_sortie)).
        self.discharge_quality = self.COMP.discharge_quality

        T_evap = self.EVAP.Ti_degC
        T_cond = self.COMP.Tcond_degC
        lift = T_cond - T_evap
        COP_Carnot = (T_cond + 273.15) / lift if lift > 0 else float('inf')

        if tableaux_demandes():                  # faux : point fixe d'un appelant, tableaux non construits
            self.df = pd.DataFrame({'Chiller': [
                self.fluid,
                round(T_evap, 1), round(T_cond, 1), round(lift, 1),
                round(self.EER, 3), round(self.COP, 3),
                round(COP_Carnot, 2),
                round(self.COP / COP_Carnot * 100, 1) if COP_Carnot < float('inf') else 0,
                round(self.COMP.Q_comp / 1000, 2),
                round(self.COMP.Q_losses / 1000, 2),
                round(self.EVAP.Q_evap / 1000, 2),
                round(self.Q_condTot / 1000, 2),
                round(self.COMP.Outlet.T - 273.15, 1),
                round(self.EVAP.Inlet.P / 1e5, 2),
                round(self.COND.Inlet.P / 1e5, 2),
            ]}, index=[
                'Fluid', 'T_evap (C)', 'T_cond (C)', 'Lift (K)',
                'EER', 'COP', 'COP_Carnot', 'Eta_Carnot (%)',
                'Q_comp (kW)', 'Q_losses (kW)', 'Q_evap (kW)', 'Q_condTot (kW)',
                'T_refoulement (C)', 'P_evap (bar)', 'P_cond (bar)',
            ])
            with_timestamp(self)


        self.points = [
            {"T": self.EVAP.Tsv - 273.15, "S": self.EVAP.Ssv},
            {"T": self.EVAP.Outlet.T - 273.15, "S": self.EVAP.Outlet.S},
            {"T": self.COMP.Outlet.T - 273.15, "S": self.COMP.Outlet.S},
            {"T": self.DESURCH.Outlet.T - 273.15, "S": self.DESURCH.Outlet.S},
            {"T": self.COND.Tl_sat- 273.15, "S": self.COND.Sl_sat},
            {"T": self.COND.Outlet.T - 273.15, "S": self.COND.Outlet.S},
            {"T": self.DET.Outlet.T- 273.15, "S": self.DET.Outlet.S},
            {"T": self.EVAP.Tsv - 273.15, "S": self.EVAP.Ssv}
        ]

        # Bilan détaillé, à plat (bus de signaux) : désurchauffe, condensation
        # (sous-refroidissement compris, Condenser.Q_cond) et pertes du
        # compresseur refroidi. Q_condTot = Q_desurch_W + Q_cond_W.
        self.Q_desurch_W = self.DESURCH.Qdesurch
        self.Q_cond_W = self.COND.Q_cond
        self.Q_losses_W = self.COMP.Q_losses
        self.T_crit_degC = CP.PropsSI('Tcrit', self.fluid) - 273.15
        self.T_triple_degC = CP.PropsSI('Ttriple', self.fluid) - 273.15
        if tableaux_demandes():
            self.states = self._states_frame()

    def _states_frame(self):
        """Points d'état du cycle (T, P, h, s), LUS sur les composants calculés.

        Mêmes points que l'ancienne interface Tkinter ``TkinterGUI/Chiller.py``
        (retirée le 12/12/2026) : vapeur saturée et sortie de l'évaporateur,
        refoulement isentropique, refoulement avant refroidissement, sortie du
        compresseur, vapeur et liquide saturés au condenseur, sortie du
        condenseur, sortie du détendeur. Aucun calcul de propriété ici.
        """
        E, C, D, K, V = self.EVAP, self.COMP, self.DESURCH, self.COND, self.DET
        lignes = [
            ("1 Vapeur saturée évaporateur", E.Tsv, E.Outlet.P, E.Hsv, E.Ssv),
            ("2 Sortie évaporateur", E.Outlet.T, E.Outlet.P, E.Outlet.h, E.Outlet.S),
            ("3is Refoulement isentropique", C.To_is, C.Outlet.P, C.Ho_is, C.So_is),
            ("3ref Refoulement (rendement)", C.To_ref, C.Outlet.P, C.Ho_ref, C.So_ref),
            ("3 Sortie compresseur", C.Outlet.T, C.Outlet.P, C.Outlet.h, C.Outlet.S),
            ("4 Vapeur saturée condenseur", D.Tsv, D.Outlet.P, D.Hsv, D.Ssv),
            ("5 Liquide saturé condenseur", K.Tl_sat, K.Inlet.P, K.Hl_sat, K.Sl_sat),
            ("6 Sortie condenseur", K.Outlet.T, K.Outlet.P, K.Outlet.h, K.Outlet.S),
            ("7 Sortie détendeur", V.Outlet.T, V.Outlet.P, V.Outlet.h, V.Outlet.S),
        ]
        return pd.DataFrame(
            [(round(T - 273.15, 2), round(P / 1e5, 3), round(h / 1e3, 2),
              round(s / 1e3, 4)) for _, T, P, h, s in lignes],
            index=[l[0] for l in lignes],
            columns=["T (°C)", "P (bar)", "h (kJ/kg)", "s (kJ/kg/K)"])

    def ts_diagram_data(self, n_sat=60):
        """Données du diagramme T-s : cloche de saturation et cycle (aucun tracé).

        Cloche : s(T, titre 0 et 1) de CoolProp, du point triple à 0,5 K sous
        le point critique (le flash au point critique lui-même est instable).
        Le cycle reprend ``self.points``. Unités : °C et J/kg/K.
        """
        if not self.points:
            raise RuntimeError("calculate_cycle() doit être appelé avant ts_diagram_data()")
        T_lo = self.T_triple_degC + 0.01
        T_hi = self.T_crit_degC - 0.5
        pas = (T_hi - T_lo) / max(n_sat - 1, 1)
        T_sat, s_liq, s_vap = [], [], []
        for i in range(n_sat):
            T = T_lo + i * pas
            try:
                sl = CP.PropsSI('S', 'T', T + 273.15, 'Q', 0, self.fluid)
                sv = CP.PropsSI('S', 'T', T + 273.15, 'Q', 1, self.fluid)
            except ValueError:
                continue
            T_sat.append(T)
            s_liq.append(sl)
            s_vap.append(sv)
        return {
            "T_sat": T_sat, "s_liq": s_liq, "s_vap": s_vap,
            "cycle_T": [p["T"] for p in self.points],
            "cycle_s": [p["S"] for p in self.points],
        }
      



    def print_results(self):
        print(self.df)
        # Print Results
        print("COMPONENT DATAFRAMES:\n")
        print("Compressor:")
        print(self.COMP.df)
        print("\nEvaporator:")
        print(self.EVAP.df)
        print("\nDesuperheater:")
        print(self.DESURCH.df)
        print("\nCondenser:")
        print(self.COND.df)
        print("\nExpansion Valve:")
        print(self.DET.df)



    def summary(self):
        """Retourne un DataFrame de synthese du cycle frigorifique."""
        T_evap = self.EVAP.Ti_degC
        T_cond = self.COMP.Tcond_degC
        lift = T_cond - T_evap
        COP_carnot = (T_cond + 273.15) / lift if lift > 0 else float('inf')
        eta_carnot = self.COP / COP_carnot if COP_carnot < float('inf') else 0

        rows = [
            ("Fluide", self.fluid),
            ("T evaporation (degC)", f"{T_evap:.1f}"),
            ("T condensation (degC)", f"{T_cond:.1f}"),
            ("Lift thermique (K)", f"{lift:.1f}"),
            ("COP chauffage", f"{self.COP:.2f}"),
            ("EER froid", f"{self.EER:.2f}"),
            ("COP Carnot", f"{COP_carnot:.2f}"),
            ("Efficacite Carnot", f"{eta_carnot:.1%}"),
            ("Q condenseur (kW)", f"{self.Q_condTot/1000:.1f}"),
            ("Q evaporateur (kW)", f"{self.EVAP.Q_evap/1000:.1f}"),
            ("W compresseur (kW)", f"{self.COMP.Q_comp/1000:.1f}"),
            ("T refoulement (degC)", f"{self.COMP.Outlet.T - 273.15:.1f}"),
            ("P evaporation (bar)", f"{self.EVAP.Outlet.P/1e5:.2f}"),
            ("P condensation (bar)", f"{self.COMP.Outlet.P/1e5:.2f}"),
        ]
        return pd.DataFrame(rows, columns=["Indicateur", "Valeur"])

    @staticmethod
    def parametric_study(fluid, T_source_range, T_cible_range,
                         superheat=5, subcool=3, eta_is=0.78,
                         save_fig=None):
        """Etude parametrique COP vs temperatures source/cible.

        Parameters
        ----------
        fluid : str
            Fluide frigorigene (ex: 'R134a').
        T_source_range : list or array
            Temperatures source a tester (degC).
        T_cible_range : list or array
            Temperatures cible a tester (degC).
        superheat : float
            Surchauffe evaporateur (K).
        subcool : float
            Sous-refroidissement condenseur (K).
        eta_is : float
            Rendement isentropique compresseur.
        save_fig : str or None
            Chemin image a sauvegarder.

        Returns
        -------
        pd.DataFrame
            Resultats pour chaque combinaison (T_source, T_cible).
        """
        import numpy as np
        import matplotlib.pyplot as plt

        resultats = []
        for T_src in T_source_range:
            for T_cib in T_cible_range:
                if T_cib <= T_src:
                    continue
                try:
                    ch = Object(
                        fluid=fluid,
                        evap_params={'Ti_degC': T_src, 'surchauff': superheat, 'F': 1.0},
                        comp_params={'Tcond_degC': T_cib, 'eta_is': eta_is,
                                     'Tdischarge_target': T_cib + 40},
                        cond_params={'subcooling': subcool}
                    )
                    ch.calculate_cycle()
                    lift = T_cib - T_src
                    COP_carnot = (T_cib + 273.15) / lift
                    resultats.append({
                        'T_source (degC)': T_src,
                        'T_cible (degC)': T_cib,
                        'Lift (K)': lift,
                        'COP': round(ch.COP, 2),
                        'EER': round(ch.EER, 2),
                        'COP Carnot': round(COP_carnot, 2),
                        'Eta Carnot (%)': round(ch.COP / COP_carnot * 100, 1),
                        'W_comp (kW)': round(ch.COMP.Q_comp / 1000, 1),
                        'Q_cond (kW)': round(ch.Q_condTot / 1000, 1),
                    })
                except Exception:
                    logging.getLogger(__name__).info("Erreur contournée : point de fonctionnement absent du tableau des COP", exc_info=True)

        df = pd.DataFrame(resultats)

        if not df.empty and save_fig is not None:
            # Graphique COP vs Lift pour chaque T_source
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

            for T_src in sorted(df['T_source (degC)'].unique()):
                sub = df[df['T_source (degC)'] == T_src]
                ax1.plot(sub['Lift (K)'], sub['COP'], 'o-', label=f'T_src={T_src} degC')
                ax2.plot(sub['T_cible (degC)'], sub['W_comp (kW)'], 's-',
                         label=f'T_src={T_src} degC')

            ax1.set_xlabel('Lift thermique (K)')
            ax1.set_ylabel('COP chauffage')
            ax1.set_title('COP PAC vs Lift thermique')
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            ax2.set_xlabel('Temperature cible (degC)')
            ax2.set_ylabel('Puissance compresseur (kW)')
            ax2.set_title('Consommation electrique vs Temperature')
            ax2.grid(True, alpha=0.3)
            ax2.legend()

            fig.tight_layout()
            fig.savefig(save_fig, dpi=150)
            plt.show()

        return df

    def plot(self, figsize=(10, 6)):
        chart = Temperature_Entropy_Chart.Object(self.fluid)
        chart.add_points(self.points)
        chart.show(draw_arrows=True, figsize=figsize)

    # Alias pour compatibilite
    plot_TS_diagram = plot


