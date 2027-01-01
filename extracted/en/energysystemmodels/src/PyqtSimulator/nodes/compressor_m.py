# -*- coding: utf-8 -*-
"""Nœud Compresseur (modèle « m ») : rendements isentropique/volumétrique
asymptotiques (K1, K2, K3 ou eta_lim/eta_max/t_max) et cylindrée imposée."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COMP_M
from PyqtSimulator.calc_node_base import lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import fmt, CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Compressor import Compressor_m
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_COMP_M)
class CalcNode_Comp(CalcNode):
    LAYOUT_ROLE = "monte"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_compresseur_piston.svg"
    op_code = OP_NODE_COMP_M
    op_title = "Compresseur volumetrique"
    content_label_objname = "calc_node_comp_m"
    SOCKET_POS_INPUTS = [("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -30)]

    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 560
    CHOICES = [
        ("cooled", "Compresseur refroidi", ["Non", "Oui"], "Non"),
        ("eta_mode", "Mode rendement isentropique", ["K directs", "eta_lim/eta_max/t_max"], "K directs"),
        ("coefficients", "Coefficients a0, a1, K", ["Saisis", "Winandy 2002 (R12, Table 1)"], "Saisis"),
    ]
    FIELDS = [
        ("hp", "pression de ref (bar)", 15.0),
        ("tref", "refoidissement cible (°C)", 80),
        ("k1", "K1", 0.8),
        ("k2", "K2", 0.0037),
        ("k3", "K3", -0.16),
        ("eta_lim", "eta_lim", 0.80),
        ("eta_max", "eta_max", 0.88),
        ("t_max", "t_max", 4.0),
        ("a0", "a0", 0.9),
        ("a1", "a1", 0.038),
        ("meceff", "Rendement mécanique", 0.7),
        ("cyl", "cylindrée (m3)", 0.0200),
        ("fhz", "Fréquence d'alimentation moteur (Hz)", 50.0),
        ("poles", "Paires de pôles (-)", 1),
    ]
    RESULTS = [
        ("pu", "Puissance utile (kW)"),
        ("pel", "Puissance électrique (kW)"),
        ("iseneff", "Rendement isentropique"),
        ("voleff", "Rendement volumétrique"),
        ("qlosses", "refroidissement (kW)"),
        ("tis", "Temp. isentrop. (°C)"),
        ("rpm", "Vitesse de rotation (tr/min)"),
    ]

    @staticmethod
    def _num_from(overrides, key, fallback):
        raw = overrides.get(key, fallback)
        try:
            return lire_nombre(raw, fallback, key)
        except (TypeError, ValueError):          # aperçu pendant la frappe
            return lire_nombre(fallback, 0.0, key)

    def _preview_payload(self, overrides=None):
        values = dict(overrides or {})
        hp_bar = self._num_from(values, "hp", self.get_param_text("hp", 15.0))
        eta_mode = str(values.get("eta_mode", self.get_choice_text("eta_mode", "K directs")))
        k1 = self._num_from(values, "k1", self.get_param_text("k1", 0.8))
        k2 = self._num_from(values, "k2", self.get_param_text("k2", 0.0037))
        k3 = self._num_from(values, "k3", self.get_param_text("k3", -0.16))
        eta_lim = self._num_from(values, "eta_lim", self.get_param_text("eta_lim", 0.80))
        eta_max = self._num_from(values, "eta_max", self.get_param_text("eta_max", 0.88))
        t_max_value = self._num_from(values, "t_max", self.get_param_text("t_max", 4.0))
        a0 = self._num_from(values, "a0", self.get_param_text("a0", 0.9))
        a1 = self._num_from(values, "a1", self.get_param_text("a1", 0.038))

        if eta_mode == "eta_lim/eta_max/t_max" and abs(t_max_value) > 1e-12:
            # eta_max = k1 - k2^2/(4*k3) ; t_max = -2*k3/k2
            # => k3 = (k1-eta_max)*t_max^2 ; k2 = -2*k3/t_max
            k1 = eta_lim
            k3 = (k1 - eta_max) * (t_max_value ** 2)
            k2 = -2.0 * k3 / t_max_value
        pin_ref_bar = 1.01325
        taux_ref = max(1.01, hp_bar / pin_ref_bar)

        def eta_is(taux):
            if abs(taux) < 1e-12:
                return None
            return k1 + k2 / taux + k3 / (taux ** 2)

        def vol_eff(taux):
            return a0 - a1 * taux

        t_min = 1.1
        t_curve_max = max(2.0, taux_ref * 1.25)
        step_count = 120

        samples = []
        for i in range(step_count + 1):
            t = t_min + (t_curve_max - t_min) * (i / step_count)
            samples.append((t, vol_eff(t), eta_is(t)))

        return {
            "eta_mode": eta_mode,
            "hp_bar": hp_bar,
            "k1": k1,
            "k2": k2,
            "k3": k3,
            "eta_lim": eta_lim,
            "eta_max": eta_max,
            "t_max": t_max_value,
            "a0": a0,
            "a1": a1,
            "pin_ref_bar": pin_ref_bar,
            "taux_ref": taux_ref,
            "samples": samples,
        }

    def get_config_preview_text(self, overrides=None):
        payload = self._preview_payload(overrides)
        hp_bar = payload["hp_bar"]
        eta_mode = payload["eta_mode"]
        k1 = payload["k1"]
        k2 = payload["k2"]
        k3 = payload["k3"]
        eta_lim = payload["eta_lim"]
        eta_max = payload["eta_max"]
        t_max = payload["t_max"]
        a0 = payload["a0"]
        a1 = payload["a1"]
        pin_ref_bar = payload["pin_ref_bar"]
        taux_ref = payload["taux_ref"]
        samples = payload["samples"]

        lines = ["Rendement volumetrique: VolEff(t) = a0 - a1*t"]
        if eta_mode == "eta_lim/eta_max/t_max":
            lines += [
                "Rendement isentropique: eta_is(t) = K1 + K2/t + K3/t^2",
                "",
                "Parametres actifs (mode eta_lim/eta_max/t_max):",
                f"  eta_lim={eta_lim:.6g}  eta_max={eta_max:.6g}  t_max={t_max:.6g}",
                f"  -> K1={k1:.6g}  K2={k2:.6g}  K3={k3:.6g}",
                f"  hp={hp_bar:.6g} bar  -> taux de reference t = hp/Pin_ref = {taux_ref:.4f} (Pin_ref={pin_ref_bar} bar)",
                "",
            ]
        else:
            lines += [
                "Rendement isentropique: eta_is(t) = K1 + K2/t + K3/t^2",
                "",
                "Parametres actifs (mode K directs):",
                f"  a0={a0:.6g}  a1={a1:.6g}  K1={k1:.6g}  K2={k2:.6g}  K3={k3:.6g}",
                f"  hp={hp_bar:.6g} bar  -> taux de reference t = hp/Pin_ref = {taux_ref:.4f} (Pin_ref={pin_ref_bar} bar)",
                "",
            ]

        eta_ref = None
        vol_ref = None
        for t, v, e in samples:
            if abs(t - taux_ref) < 1e-8:
                vol_ref = v
                eta_ref = e
                break
        if vol_ref is None:
            # fallback interpolation simple sur le point de reference
            eta_ref = None if abs(taux_ref) < 1e-12 else k1 + k2 / taux_ref + k3 / (taux_ref ** 2)
            vol_ref = a0 - a1 * taux_ref

        if eta_ref is None:
            lines.append("Au point de reference: eta_is non definie (t proche de 0).")
        else:
            lines.append(f"Au point de reference: eta_is={eta_ref:.4f}  VolEff={vol_ref:.4f}")

        lines.append("")
        lines.append("Voir le mini-graphe interactif pour le detail des points (survol souris).")

        return "\n".join(lines)

    def get_config_preview_plot_data(self, overrides=None):
        payload = self._preview_payload(overrides)
        samples = payload["samples"]

        vol_points = [(t, v) for (t, v, _e) in samples]
        eta_points = [(t, e) for (t, _v, e) in samples if e is not None]

        return {
            "x_ref": payload["taux_ref"],
            "curves": [
                {
                    "name": "VolEff",
                    "color": "#1f77b4",
                    "points": vol_points,
                },
                {
                    "name": "eta_is",
                    "color": "#d35400",
                    "points": eta_points,
                },
            ],
        }

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        COMP = Compressor_m.Object()
        Fluid_connect(COMP.Inlet, a)
        COMP.HP = 1e5 * self.num("hp")
        COMP.K1 = self.num("k1")
        COMP.K2 = self.num("k2")
        COMP.K3 = self.num("k3")
        if self.choice("eta_mode", "K directs") == "eta_lim/eta_max/t_max":
            COMP.eta_lim = self.num("eta_lim")
            COMP.eta_max = self.num("eta_max")
            COMP.t_max = self.num("t_max")
        else:
            COMP.eta_lim = None
            COMP.eta_max = None
            COMP.t_max = None
        COMP.a0 = self.num("a0")
        COMP.a1 = self.num("a1")
        # Option : coefficients identifies sur les 25 essais de Winandy et al.
        # (2002), Table 1 p. 187 -- remplacent a0, a1, K1-K3 saisis.
        if self.choice("coefficients", "Saisis").startswith("Winandy"):
            COMP.coefficients = "winandy_2002_r12"
        COMP.MecEff = self.num("meceff")
        COMP.cyl = self.num("cyl")
        COMP.f = self.num("fhz")                      # vitesse = f / p x 60 (tr/min)
        COMP.p = max(1, int(round(self.num("poles", 1))))
        # "Compresseur refroidi" : Oui -> cible ; Non -> adiabatique (Tdischarge_target=None)
        if self.choice("cooled", "Non") == "Oui":
            COMP.Tdischarge_target = self.num("tref")
        else:
            COMP.Tdischarge_target = None
        COMP.calculate()
        self._model = COMP          # publie (etude de pincement, tests)
        self.show_result("pu", "%.2f" % (COMP.Pu / 1000))
        self.show_result("pel", "%.2f" % (COMP.Pel / 1000))
        self.show_result("iseneff", "%.4f" % COMP.eta_is)
        self.show_result("voleff", "%.4f" % COMP.VolEff)
        self.show_result("qlosses", "%.2f" % (COMP.Q_losses / 1000))
        self.show_result("tis", "%.2f" % (COMP.To_is - 273.15))
        self.show_result("rpm", fmt(COMP.VitesseDeRotation, "%.0f"))
        self.df = COMP.df        # expose le DataFrame du modele (tous les resultats)
        self.value = fluid_out(COMP.Outlet)
        return self.value


