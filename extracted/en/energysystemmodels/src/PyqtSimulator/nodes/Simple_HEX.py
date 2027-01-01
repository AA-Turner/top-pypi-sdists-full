# -*- coding: utf-8 -*-
"""Nœud Heater_Cooler (Simple_HEX) : échangeur mono-flux qui amène le fluide à
une température cible avec une perte de charge imposée.

Deux chemins d'entrée :
  - fluide thermodynamique classique  -> SingleStreamBalanceSetpointHEX
  - mélange gazeux humide (fumées)    -> HumidGasMixturePort
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_HEXT
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode,
    make_fluid_port,
    fluid_out,
    make_humid_gas_port,
    humid_gas_out,
)
from types import SimpleNamespace

from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import Object as SingleStreamBalanceSetpointHEXObject
from ThermodynamicCycles.Connect import Fluid_connect
import math


MODE_BILAN_DEBIT = "Bilan de débit (Q et T imposées → débit)"
# Désurchauffeur (VB167, 24/12/2026) : même bilan, la consigne est l'état saturé.
MODE_VAPEUR_SATUREE = "Vapeur saturée en sortie (désurchauffeur)"
MODE_LIQUIDE_SATURE = "Liquide saturé en sortie"
_SATURATION = {MODE_VAPEUR_SATUREE: "saturated_vapor", MODE_LIQUIDE_SATURE: "saturated_liquid"}


@register_node(OP_NODE_HEXT)
class CalcNode_Hext(CalcNode):
    icon = "icons/iso_echangeur_simple.svg"
    op_code = OP_NODE_HEXT
    op_title = "Heater_Cooler"
    content_label_objname = "calc_node_hext"
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Icone 2.8 x 2.8 cm : entree a gauche, sortie a droite, toutes deux centrees.
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, -20)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 380
    CHOICES = [
        # Deux consignes possibles pour le meme echangeur monofluide (modele unifie) :
        #   - Temperature cible -> le modele calcule la puissance Qth ;
        #   - Puissance imposee -> le modele calcule la temperature de sortie.
        # 3e consigne (ajoutee le 2026-12-12, VB86, Haydary 2019 ex. 3.2) :
        #   - Bilan de debit -> Q ET T de sortie imposees, le modele calcule le
        #     debit (mode 3 de SingleStreamBalanceSetpointHEX : eau de
        #     refroidissement d'un echangeur « Simple End Point » de HYSYS).
        ("mode", "Consigne", ["Température cible", "Puissance imposée",
                              "Charge partielle (u × Q nominale)",
                              MODE_BILAN_DEBIT, MODE_VAPEUR_SATUREE,
                              MODE_LIQUIDE_SATURE], "Température cible"),
    ]
    FIELDS = [
        ("pdrop", "Perte de pression (bar)", 0.001),
        ("ttarget", "Temp. cible (°C)", 20),
        ("qtarget", "Puissance imposée (kW)", 10.0),
        ("u", "Taux de charge u (0-1), charge partielle", 1.0),
        ("qnom", "Puissance nominale (kW), charge partielle", 10.0),
        ("dtsat", "Surchauffe ou sous-refroidissement (K), sortie saturée", 0.0),
    ]
    # N'afficher que le champ correspondant a la consigne choisie.
    FIELD_VISIBILITY = {
        "ttarget": [("mode", "!Puissance imposée"),
                    ("mode", "!Charge partielle (u × Q nominale)"),
                    ("mode", "!" + MODE_VAPEUR_SATUREE),
                    ("mode", "!" + MODE_LIQUIDE_SATURE)],
        "qtarget": [("mode", "!Température cible"),
                    ("mode", "!Charge partielle (u × Q nominale)"),
                    ("mode", "!" + MODE_VAPEUR_SATUREE),
                    ("mode", "!" + MODE_LIQUIDE_SATURE)],
    }
    FIELD_VISIBILITY["dtsat"] = [("mode", "!Température cible"), ("mode", "!Puissance imposée"),
                                 ("mode", "!Charge partielle (u × Q nominale)"),
                                 ("mode", "!" + MODE_BILAN_DEBIT)]
    # Champ -> attribut modele : verrouille si la consigne arrive par un signal.
    FIELD_SIGNAL_ATTR = {
        "ttarget": "To",
        "qtarget": "Q_flow_W",
    }
    RESULTS = [
        ("qth", "Qth(kW)"),
        ("tout", "Temp. sortie (°C)"),
        ("fcalc", "Débit (kg/h)"),
    ]

    SIGNAL_LABELS = {
        "Qth": "Puissance thermique (W)",
        "Q_flow_W": "Puissance imposée (W)",
        "To": "Température de sortie (°C)",
        "P_drop": "Perte de pression (Pa)",
        "heat_duty_kW": "Puissance thermique (kW)",
        "outlet_temperature_C": "Température de sortie (°C)",
        "pressure_drop_bar": "Perte de pression (bar)",
    }

    SIGNAL_INPUT_ALIASES = {
        "heat_duty_kW": ("Q_flow_W", 1000.0),
        "outlet_temperature_C": ("To", 1.0),
        "pressure_drop_bar": ("P_drop", 1e5),
    }

    @staticmethod
    def _publish_signal_aliases(model):
        try:
            model.heat_duty_kW = None if getattr(model, "Qth", None) is None else float(model.Qth) / 1000.0
        except Exception:
            model.heat_duty_kW = None
        try:
            model.outlet_temperature_C = None if getattr(model, "To", None) is None else float(model.To)
        except Exception:
            model.outlet_temperature_C = None
        try:
            model.pressure_drop_bar = None if getattr(model, "P_drop", None) is None else float(model.P_drop) / 1e5
        except Exception:
            model.pressure_drop_bar = None

    def initSettings(self):
        super().initSettings()
        # Expose un modele des l'initialisation pour que la boite de mapping
        # de signal puisse lister des variables emettrices, meme avant 1er calcul.
        m = SingleStreamBalanceSetpointHEXObject()
        for attr in ("Qth", "To", "Q_flow_W", "P_drop"):
            if not hasattr(m, attr):
                setattr(m, attr, None)
        self._model = m

    @staticmethod
    def _is_finite_number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

    def evalOperation(self, input1, input2):
        s_P_drop = self.num("pdrop")
        target_c = self.num("ttarget")
        mode = self.choice("mode", "Température cible")
        partial_mode = mode.startswith("Charge partielle")
        power_mode = mode == "Puissance imposée"
        flow_mode = mode == MODE_BILAN_DEBIT
        etat_sature = _SATURATION.get(mode)
        q_target_w = self.num("qtarget") * 1000.0
        if partial_mode:
            # Q = u x Q_nominale (modele : rechauffeur regule) ; chemin gaz humide
            # traite en puissance imposee equivalente.
            u_charge, q_nom_w = self.num("u"), self.num("qnom") * 1000.0
            power_mode, q_target_w = True, u_charge * q_nom_w

        # Chemin mélange gazeux humide: [composition, F, P(bar), h(kJ/kg), T(C), T_cond(C)].
        # Préserve le chemin historique FluidPort pour les fluides classiques.
        if isinstance(input1, (list, tuple)) and len(input1) >= 4 and isinstance(input1[0], dict):
            if flow_mode or etat_sature:
                raise ValueError("Heater_Cooler : « %s » non disponible pour un "
                                 "gaz humide (fumées)" % mode)
            gas_in = make_humid_gas_port(input1)

            from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import HumidGasMixturePort

            gas_out = HumidGasMixturePort()
            gas_out.composition = dict(gas_in.composition or {})
            gas_out.F = gas_in.F
            gas_out.P = (gas_in.P if gas_in.P is not None else 101325.0) - (1e5 * s_P_drop)
            if power_mode and gas_in.F not in (None, 0) and gas_in.h is not None:
                # Puissance imposee : enthalpie de sortie = h_in + Q/F, puis T par
                # petite recherche (les fumees n'inversent pas h->T analytiquement).
                h_out = gas_in.h + q_target_w / gas_in.F
                gas_out.T = self._solve_gas_T_from_h(gas_out, h_out, gas_in.T)
            else:
                gas_out.T = target_c + 273.15
            gas_out.calculate_properties()

            if gas_out.h is None or gas_out.P is None or gas_out.F is None:
                raise ValueError(
                    "Heater_Cooler: calcul fumées incomplet (h/P/F non disponibles)."
                )

            q_w = 0.0
            if gas_in.F is not None and gas_in.h is not None and gas_out.h is not None:
                q_w = (gas_out.h - gas_in.h) * gas_in.F

            # Expose aussi un "modele" pour l'emission de signaux dans ce
            # chemin (fumées), sinon le mapping peut afficher une liste vide.
            self._model = SimpleNamespace(
                Qth=q_w,
                Q_flow_W=q_w,
                To=(None if gas_out.T is None else (gas_out.T - 273.15)),
                P_drop=(1e5 * s_P_drop),
            )
            self._publish_signal_aliases(self._model)

            self.value = humid_gas_out(gas_out)
            self.show_result("qth", "%.3f" % (q_w / 1000.0))
            if gas_out.T is not None:
                self.show_result("tout", "%.2f" % (gas_out.T - 273.15))
            return self.value

        from PyqtSimulator.nodes.signal_bus import inject_incoming
        a = make_fluid_port(input1)
        HEXT = SingleStreamBalanceSetpointHEXObject()
        Fluid_connect(HEXT.Inlet, a)
        HEXT.P_drop = 1e5 * s_P_drop
        if etat_sature:
            # sortie saturée à la pression de sortie : le modèle calcule Q et T
            HEXT.outlet_state = etat_sature
            HEXT.outlet_delta_T = self.num("dtsat")
        elif partial_mode:
            HEXT.u = u_charge
            HEXT.Q_flow_nominal = q_nom_w
        elif flow_mode:
            # Q et T imposees -> le modele calcule le debit (mode 3). Le debit
            # amont n'est qu'une estimation : il est remplace.
            HEXT.Qth = q_target_w
            HEXT.To = target_c
        elif power_mode:
            # Puissance imposee -> le modele unifie calcule la temperature de sortie.
            HEXT.Q_flow_W = q_target_w
        else:
            # Le modèle Simple_HEX attend l'attribut `To` (°C).
            HEXT.To = target_c
            # Compat rétro: certains anciens forks utilisent `T_target`.
            if hasattr(HEXT, 'T_target'):
                HEXT.T_target = target_c
        # Bus de signaux : une puissance de chauffe recue (ex. d'un autre echangeur)
        # est injectee AVANT le calcul (role repris de l'ancien noeud Rechauffeur).
        inject_incoming(self, HEXT)
        HEXT.calculate()

        # Validation stricte: si le backend n'a pas produit une sortie exploitable,
        # le nœud doit passer en erreur au lieu d'echouer silencieusement.
        outlet = getattr(HEXT, "Outlet", None)
        if outlet is None:
            raise ValueError("Heater_Cooler: backend sans port de sortie.")
        if not self._is_finite_number(getattr(outlet, "P", None)):
            raise ValueError("Heater_Cooler: pression de sortie invalide.")
        if not self._is_finite_number(getattr(outlet, "h", None)):
            raise ValueError("Heater_Cooler: enthalpie de sortie invalide.")
        if not self._is_finite_number(getattr(outlet, "F", None)):
            raise ValueError("Heater_Cooler: debit de sortie invalide.")
        if not power_mode and HEXT.To is None:
            raise ValueError("Heater_Cooler: temperature de sortie non calculee.")
        if HEXT.Qth is None:
            raise ValueError("Heater_Cooler: puissance thermique Qth non calculee.")

        self.df = HEXT.df
        self._model = HEXT        # expose le modele (emission de signaux, ex. Qth)
        self._publish_signal_aliases(self._model)

        q_kw = (HEXT.Qth / 1000.0) if HEXT.Qth is not None else 0.0
        self.show_result("qth", "%.3f" % q_kw)
        if HEXT.To is not None:
            self.show_result("tout", "%.2f" % HEXT.To)
        self.show_result("fcalc", "%.3f" % (HEXT.Outlet.F * 3600.0))
        if flow_mode and not HEXT.Outlet.F > 0:
            raise ValueError("Heater_Cooler : bilan de débit sans solution (Q et "
                             "ΔT de signes opposés ou enthalpie inchangée)")
        self.value = fluid_out(HEXT.Outlet)
        return self.value

    @staticmethod
    def _solve_gas_T_from_h(gas_port, h_target, t_guess):
        """Inverse h(T) d'un melange gazeux humide par bissection (fumees, pas
        d'inversion analytique). Renvoie la temperature (K) telle que h ~ h_target."""
        import copy

        def h_at(T):
            p = copy.copy(gas_port)
            p.T = T
            p.calculate_properties()
            return p.h

        lo, hi = 233.15, 1773.15                # -40..1500 C
        t0 = t_guess if t_guess is not None else 373.15
        # Encadrement robuste sur toute la plage.
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            hm = h_at(mid)
            if hm is None:
                return t0
            if hm < h_target:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)


