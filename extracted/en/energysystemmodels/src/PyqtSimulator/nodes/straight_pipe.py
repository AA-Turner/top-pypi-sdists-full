# -*- coding: utf-8 -*-
"""Nœud Tuyau droit hydraulique : perte de charge linéaire Darcy-Weisbach.

Déperdition thermique (option) :
* « Disabled » (défaut) : aucune ;
* « Enabled » : ``PipeInsulationAnalysis`` jusqu'à l'ambiance (inchangé) ;
* « Port de chaleur » (2026-11-23) : le tuyau expose une socket de CHALEUR
  (type 7, ajoutée APRÈS la socket de signal : aucun index existant ne bouge).
  Il apporte au réseau thermique le fluide (température d'entrée imposée), son
  film intérieur, la paroi du tube et son isolant, avec les coefficients de
  ``PipeInsulationAnalysis`` ; l'extérieur (convection, rayonnement, ambiance,
  enveloppe...) vient des nœuds « Élément / Limite thermique » reliés. Le flux
  résolu par ``ThermalNetwork`` est la déperdition, appliquée au fluide si
  « Appliquer perte thermique au fluide » = Yes.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_STRAIGHT_PIPE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import StraightPipe
from ThermodynamicCycles.Hydraulic import crane_data
from ThermodynamicCycles.Hydraulic.fluid_regime import FluidRegimeError

PROCESS_ADIABATIC = "adiabatique (tube court calorifugé)"
PROCESS_ISOTHERMAL = "isotherme (longue conduite, gazoduc)"
TWO_PHASE_LM = "Lockhart-Martinelli (Perry 2008)"
TWO_PHASE_HOMOGENEOUS = "homogène (hypothèse déclarée)"
TWO_PHASE_MSH = "Müller-Steinhagen & Heck (1986, tube lisse)"
REGIME_LABELS = {"liquid": "liquide", "gas": "gaz / vapeur",
                 "two_phase": "vapeur humide", "undetermined": "non déterminé"}
from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from PyqtSimulator.nodes.signal_bus import scene_time, scene_time_hold
from PyqtSimulator.nodes.thermal_network import HeatPortMixin

try:
    from HeatTransfer import PipeInsulationAnalysis
except Exception:
    PipeInsulationAnalysis = None


@register_node(OP_NODE_STRAIGHT_PIPE)
class CalcNode_StraightPipe(HeatPortMixin, CalcNode):
    icon = "icons/iso_tuyauterie.svg"
    op_code = OP_NODE_STRAIGHT_PIPE
    op_title = "Tuyau droit"
    content_label_objname = "calc_node_straight_pipe"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Entree baissee de 10px, sortie de 20px ; signal au milieu.
    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    #HEIGHT = 360

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 40.0),
        ("length", "Longueur (m)", 10.0),
        ("rough", "Rugosité (mm)", 0.0015),
        ("alpha", "Inclinaison (deg)", 0.0),
        ("ins_thk", "Epaisseur isolant (m)", 0.04),
        ("tamb", "T° ambiante (°C)", 20.0),
        ("rh", "Humidité ambiante (%)", 40.0),
        ("eps", "Emissivité (-)", 0.01),
        # 25/12/2026 : conduite enterrée (HeatTransfer.BuriedPipe), mode « Enterrée (sol) »
        ("dext", "Enterrée : diamètre extérieur du tube (mm, vide = diamètre hydraulique)", ""),
        ("layers", "Enterrée : couches « épaisseur mm|k ; … » (vide = tube nu)", ""),
        ("depth", "Enterrée : profondeur de l'axe (m)", 1.0),
        ("k_soil", "Enterrée : conductivité du sol (W/m.K)", 1.5),
        ("t_soil", "Enterrée : T° du sol (°C)", 10.0),
    ]

    _INS_CHOICES = ["laine minérale"]
    _MAT_CHOICES = ["Acier"]
    if PipeInsulationAnalysis is not None:
        try:
            _INS_CHOICES = list(PipeInsulationAnalysis.Object.INSULATION_MATERIALS.keys())
            _MAT_CHOICES = list(PipeInsulationAnalysis.Object.MATERIALS.keys())
        except Exception:
            pass

    CHOICES = [
        ("roughness", "Prise en compte rugosité",
         ["Considered", "Neglected"], "Considered"),
        # 2026-12-02 : rugosite absolue tabulee (Rennels, Pipe Flow, Table 8.1,
        # via crane_data) au lieu du champ saisi ; borne pour les intervalles.
        ("crane", "Rugosité tabulée (Rennels Table 8.1)",
         ["Saisie"] + list(crane_data.list_materials()), "Saisie"),
        ("crane_bound", "Borne si la table donne un intervalle", ["min", "max"], "min"),
        # 2026-09 : terme hydrostatique rho.g.L.sin(alpha) (opt-in, defaut No)
        ("static_head", "Terme hydrostatique (rho g dz)", ["No", "Yes"], "No"),
        ("thermal", "Déperdition thermique",
         ["Disabled", "Enabled", "Port de chaleur", "Enterrée (sol)"], "Disabled"),
        ("insulation", "Isolant", _INS_CHOICES, "laine minérale"),
        ("mat", "Matériau tube", _MAT_CHOICES, "Acier"),
        ("apply_heat", "Appliquer perte thermique au fluide",
         ["No", "Yes"], "No"),
        # 2026-11-16 : retard de transport V/Qv (écoulement piston), opt-in.
        # N'agit que sous l'horloge d'un régulateur qui fait avancer le temps.
        ("transport", "Retard de transport (V/Qv)", ["No", "Yes"], "No"),
        # 2026-11-28 : nature du fluide (Hydraulic/fluid_regime). Sans effet
        # pour un liquide ; un gaz n'est recalcule qu'au-dela de 10 % de perte.
        ("cprocess", "Gaz : évolution (Crane p.1-8)",
         [PROCESS_ADIABATIC, PROCESS_ISOTHERMAL], PROCESS_ADIABATIC),
        ("twophase", "Vapeur humide",
         [TWO_PHASE_LM, TWO_PHASE_HOMOGENEOUS, TWO_PHASE_MSH], TWO_PHASE_LM),
    ]

    FIELD_VISIBILITY = {
        "ins_thk": [("thermal", "!Disabled"), ("thermal", "!Enterrée (sol)"),
                    ("insulation", "!aucun isolant")],
        "tamb": ("thermal", "Enabled"),
        "rh": ("thermal", "Enabled"),
        "eps": ("thermal", "Enabled"),
        "dext": ("thermal", "Enterrée (sol)"),
        "layers": ("thermal", "Enterrée (sol)"),
        "depth": ("thermal", "Enterrée (sol)"),
        "k_soil": ("thermal", "Enterrée (sol)"),
        "t_soil": ("thermal", "Enterrée (sol)"),
    }

    CHOICE_VISIBILITY = {
        "insulation": [("thermal", "!Disabled"), ("thermal", "!Enterrée (sol)")],
        "mat": [("thermal", "!Disabled"), ("thermal", "!Enterrée (sol)")],
        "apply_heat": ("thermal", "!Disabled"),
    }
    _BURIED_MODE = "Enterrée (sol)"
    #: libellés affichés (les valeurs enregistrées dans les scènes ne changent pas)
    CHOICE_LABELS = {
        "thermal": {"Disabled": "Sans déperdition",
                    "Enabled": "À l'air (tube nu ou isolé)",
                    "Port de chaleur": "Port de chaleur (réseau thermique)",
                    "Enterrée (sol)": "Enterrée (sol)"},
    }

    RESULTS = [
        ("dpstat", "Variation de pression hydrostatique (Pa)"),
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("qloss", "Déperdition (kW)"),
        ("tsurf", "Temp. surface (°C)"),
        ("tout", "Temp. sortie (°C)"),
        ("transit", "Temps de transit V/Qv (s)"),
        ("regime", "Régime du fluide"),
        ("methode", "Méthode ΔP"),
    ]

    SIGNAL_LABELS = {
        "V": "Vitesse (m/s)",
        "Re": "Reynolds (-)",
        "delta_P": "Perte de charge (Pa)",
        "pressure_drop_bar": "Perte de charge (Pa)",
        "heat_loss_W": "Déperdition thermique (W)",
        "heat_loss_kW": "Déperdition thermique (kW)",
        "surface_temperature_C": "Température de surface (°C)",
        "outlet_temperature_C": "Température de sortie (°C)",
        "thermal_loss_applied": "Perte thermique appliquée au fluide (0/1)",
    }

    @staticmethod
    def _publish_signal_outputs(model, q_loss_w=None, t_surf_c=None, t_out_c=None, apply_heat=False):
        """Expose des alias explicites sur le modèle pour la socket de signal."""
        try:
            model.pressure_drop_bar = float(getattr(model, "delta_P", 0.0) or 0.0) / 1e5
        except Exception:
            model.pressure_drop_bar = None

        model.heat_loss_W = None if q_loss_w is None else float(q_loss_w)
        model.heat_loss_kW = None if q_loss_w is None else float(q_loss_w) / 1000.0
        model.surface_temperature_C = None if t_surf_c is None else float(t_surf_c)
        model.outlet_temperature_C = None if t_out_c is None else float(t_out_c)
        model.thermal_loss_applied = 1.0 if apply_heat else 0.0

    @staticmethod
    def _nearest_dn_mm(d_mm):
        if PipeInsulationAnalysis is None:
            return None
        try:
            keys = [int(k) for k in PipeInsulationAnalysis.Object.DN_TABLE.keys()]
            if not keys:
                return None
            return min(keys, key=lambda k: abs(float(k) - float(d_mm)))
        except Exception:
            return None

    @staticmethod
    def _to_celsius_from_ph(port):
        t_k = ThermoPropsSI("T", "P", port.P, "H", port.h, port.fluid)
        return float(t_k) - 273.15

    def _apply_pipe_insulation(self, inlet_port, outlet_port):
        pipe, F = self._pipe_insulation_model(inlet_port)
        pipe.calculate()

        q_loss_w = float(getattr(pipe, "q_total", 0.0) or 0.0)
        t_surf_c = float(getattr(pipe, "Tc", 0.0) or 0.0)

        t_out_c = self._to_celsius_from_ph(outlet_port)
        apply_heat = self.choice("apply_heat", "No") == "Yes"
        if apply_heat and F > 0:
            outlet_port.h = float(outlet_port.h) - (q_loss_w / F)
            t_out_c = self._to_celsius_from_ph(outlet_port)

        return q_loss_w, t_surf_c, t_out_c

    def _apply_buried_pipe(self, inlet_port, outlet_port):
        """Conduite enterrée : ``HeatTransfer.BuriedPipe.Object`` alimenté par l'entrée du
        tuyau (perte intégrée le long de la longueur, ASHRAE HVAC S&E 2024 ch. 12). La perte
        de charge reste celle du tuyau ; la perte est retirée à la sortie si demandé."""
        from HeatTransfer import BuriedPipe
        from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
        b = BuriedPipe.Object()
        entree = FluidPort()
        entree.fluid, entree.P, entree.h, entree.F = (inlet_port.fluid, inlet_port.P,
                                                      inlet_port.h, inlet_port.F)
        b.Inlet = entree
        d_ext = self.num("dext", float("nan"))
        b.D = (self.num("dmm") if d_ext != d_ext else d_ext) / 1000.0
        b.layers = str(self.get_param_text("layers", "") or "").strip()
        b.depth, b.k_soil, b.T_soil = self.num("depth"), self.num("k_soil"), self.num("t_soil")
        b.L = self.num("length")
        b.calculate()
        q_loss_w, t_surf_c = float(b.Q), float(b.T_surface)
        F = float(inlet_port.F or 0.0)
        t_out_c = self._to_celsius_from_ph(outlet_port)
        if self.choice("apply_heat", "No") == "Yes" and F > 0:
            outlet_port.h = float(outlet_port.h) - q_loss_w / F
            t_out_c = self._to_celsius_from_ph(outlet_port)
        return q_loss_w, t_surf_c, t_out_c

    def _pipe_insulation_model(self, inlet_port):
        """``PipeInsulationAnalysis`` construit (non calculé) et débit massique."""
        if PipeInsulationAnalysis is None:
            raise RuntimeError("PipeInsulationAnalysis indisponible.")

        if not isinstance(getattr(inlet_port, "fluid", None), str):
            raise ValueError("Fluide non supporté par PipeInsulationAnalysis.")

        rho = getattr(inlet_port, "rho", None)
        if rho in (None, 0):
            rho = ThermoPropsSI("D", "P", inlet_port.P, "H", inlet_port.h, inlet_port.fluid)
        if rho in (None, 0):
            raise ValueError("Masse volumique introuvable pour calcul volumique.")

        F = float(getattr(inlet_port, "F", 0.0) or 0.0)
        F_m3h = (F / float(rho)) * 3600.0
        if F_m3h <= 0:
            raise ValueError("Débit volumique nul pour PipeInsulationAnalysis.")

        dn_mm = self._nearest_dn_mm(self.num("dmm"))
        if dn_mm is None:
            raise ValueError("DN introuvable pour PipeInsulationAnalysis.")

        t_fluid_c = self._to_celsius_from_ph(inlet_port)

        pipe = PipeInsulationAnalysis.Object(
            fluid=str(inlet_port.fluid),
            T_fluid=t_fluid_c,
            F_m3h=F_m3h,
            DN=int(dn_mm),
            L_tube=self.num("length"),
            material=self.choice("mat", "Acier"),
            insulation=self.choice("insulation", "laine minérale"),
            insulation_thickness=max(0.0, self.num("ins_thk")),
            emissivity=max(0.0, self.num("eps", 0.01)),
            Tamb=self.num("tamb", 20.0),
            humidity=self.num("rh", 40.0),
            # pression REELLE du fluide (2026-09-24) : a 1 atm, une eau a
            # 120 degC sous pression etait lue en vapeur
            P_fluid=float(getattr(inlet_port, "P", None) or 101325.0),
        )
        return pipe, F

    # -- port de chaleur (mode « Port de chaleur ») : socket gérée par HeatPortMixin
    _HEAT_MODE = "Port de chaleur"
    HEAT_PORT_CHOICE = ("thermal", _HEAT_MODE)
    HEAT_SOCKET_TIP = ("Port de CHALEUR : surface extérieure du tuyau (température + "
                       "déperdition), à relier à un réseau thermique.")

    def build_thermal(self):
        """Fluide + film intérieur + tube + isolant ; port = surface extérieure."""
        from HeatTransfer.ThermalNetwork import (Convection, CylindricalLayer,
                                                 FixedTemperature, Heat_connect)
        inlet = getattr(self, "_thermal_inlet", None)
        if inlet is None:
            raise ValueError("Tuyau « %s » pas encore calculé (débit, température)." % self.title)
        pipe, _F = self._pipe_insulation_model(inlet)
        pipe.calculate()                   # coefficient de film intérieur h_fluid
        fluide = FixedTemperature(self._to_celsius_from_ph(inlet))
        film = Convection(pipe.h_fluid, pipe.A_i)
        tube = CylindricalLayer(pipe.di, pipe.de, pipe.k_pipe, pipe.L_tube)
        chaine = [film, tube]
        if (pipe.insulation_thickness > 0 and pipe.k_insulation > 0
                and pipe.de_with_insulation > pipe.de):
            chaine.append(CylindricalLayer(pipe.de, pipe.de_with_insulation,
                                           pipe.k_insulation, pipe.L_tube))
        Heat_connect(fluide.port, chaine[0].port_a)
        for a, b in zip(chaine, chaine[1:]):
            Heat_connect(a.port_b, b.port_a)
        self._thermal_chain = (fluide, chaine)
        return [chaine[-1].port_b]

    def publish_thermal(self, net):
        fluide, chaine = self._thermal_chain
        q_loss_w = float(fluide.Q_W)                 # chaleur cédée par le fluide
        t_surf_c = float(chaine[-1].Tb_degC)
        outlet = self._thermal_outlet
        t_out_c = self._to_celsius_from_ph(outlet)
        apply_heat = self.choice("apply_heat", "No") == "Yes"
        F = float(getattr(self._thermal_inlet, "F", 0.0) or 0.0)
        if apply_heat and F > 0 and not getattr(self, "_thermal_applied", False):
            outlet.h = float(outlet.h) - (q_loss_w / F)
            t_out_c = self._to_celsius_from_ph(outlet)
            self._thermal_applied = True
        self._thermal_result = (q_loss_w, t_surf_c, t_out_c)
        self.show_result("qloss", "%.3f" % (q_loss_w / 1000.0))
        self.show_result("tsurf", "%.2f" % t_surf_c)
        self.show_result("tout", "%.2f" % t_out_c)
        if getattr(self, "_model", None) is not None:
            self._publish_signal_outputs(self._model, q_loss_w=q_loss_w, t_surf_c=t_surf_c,
                                         t_out_c=t_out_c, apply_heat=apply_heat)

    def imposed_pressure_bar(self):
        """Pression imposée à l'amont, composée avec la perte de charge du tuyau.

        Le nœud lit la pression aval déjà imposée par un terminal (ex. Sortie) et
        la remonte de sa propre perte de charge pour que la pompe amont voie la
        pression réseau complète, pas seulement la consigne terminale."""
        down = self.downstream_imposed_pressure_bar()
        if down is None:
            return None
        model = getattr(self, "_model", None)
        delta_p_bar = 0.0
        try:
            delta_p_bar = float(getattr(model, "delta_P", 0.0) or 0.0) / 1e5
        except Exception:
            delta_p_bar = 0.0
        return float(down) + delta_p_bar

    # --- protocole d'équipement à mémoire (nœud « Séries chronologiques ») ---
    # La mémoire du retard de transport avance avec l'horloge de scène ; une
    # simulation sur toute la série doit repartir d'un tuyau vide de passé (sinon
    # la 2e simulation reprend l'état de fin de la 1re : « le temps recule »).
    _time_pending = False

    def reset_time_state(self):
        self._transport_state = None
        self._time_pending = False

    def arm_time_step(self, dt_s):
        self._time_pending = True

    def time_step_pending(self):
        return bool(self._time_pending)

    def time_memory_active(self):
        """Vrai si le tuyau garde un passé d'un pas au suivant (retard de transport coché)."""
        return self.choice("transport", "No") == "Yes"

    #: épargné à lectures identiques (CalcNode.MEMO_EVAL), sauf retard de transport et port de chaleur
    MEMO_EVAL = True

    def memo_eval_extra(self):
        # retard de transport : passé gardé d'un pas au suivant ; port de chaleur : le réseau
        # thermique lit et écrit d'autres nœuds -> calcul systématique
        if (self.choice("transport", "No") == "Yes"
                or self.choice("thermal", "Disabled") == self._HEAT_MODE):
            return None
        return ()

    def memo_eval_rejoue(self):
        self._time_pending = False

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = StraightPipe.Object()
        # Desactiver les callbacks de pression (solveur reseau bidirectionnel) :
        # en eval FORWARD (amont -> aval), poser Inlet.P NE doit PAS declencher un
        # calculate() premature qui poserait Outlet.P puis basculerait en mode
        # INVERSE (Inlet.P = dP + Outlet.P) -> pression gonflee, chute non appliquee.
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None                 # force le MODE DIRECT : Outlet = Inlet - dP

        m.d_hyd = self.num("dmm") / 1000.0
        m.L = self.num("length")
        m.K = self.num("rough") * 1e-3
        m.roughness = self.choice("roughness", "Considered")
        materiau = self.choice("crane", "Saisie")
        if materiau != "Saisie":
            m.material = materiau                   # K lu dans la table (prioritaire)
            try:
                crane_data.absolute_roughness(materiau)
                m.material_bound = None            # valeur unique tabulee
            except ValueError as exc:
                if "range" not in str(exc):
                    raise                          # valeur inutilisable : refus nomme
                m.material_bound = self.choice("crane_bound", "min")
        m.alpha = self.num("alpha") * 3.141592653589793 / 180.0
        m.include_static_head = self.choice("static_head", "No") == "Yes"
        m.compressible_process = ('isothermal' if self.choice(
            "cprocess", PROCESS_ADIABATIC) == PROCESS_ISOTHERMAL else 'adiabatic')
        m.two_phase_policy = {TWO_PHASE_HOMOGENEOUS: 'homogeneous',
                              TWO_PHASE_MSH: 'muller_steinhagen_heck'}.get(
            self.choice("twophase", TWO_PHASE_LM), 'lockhart_martinelli')
        if self.choice("transport", "No") == "Yes":
            clock = scene_time(getattr(self, "scene", None))
            if clock is None:
                self._transport_state = None     # regime permanent
            m.transport_delay = True
            m.transport_state = getattr(self, "_transport_state", None)
            m.transport_hold = scene_time_hold(getattr(self, "scene", None))
            m.Timestamp = clock
        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)

        try:
            m.calculate()
        except (FluidRegimeError, NotImplementedError) as exc:
            # Fluide hors du domaine de la methode publiee (debit bloque,
            # phase laminaire en diphasique...) : on dit pourquoi.
            self.markInvalid()
            self.grNode.setToolTip(str(exc))
            for key in ("v", "re", "pout"):
                self.show_result(key, "-")
            self.show_result("dp", "hors domaine")
            self.show_result("methode", str(exc)[:80])
            self.value = fluid_out(a)
            return self.value
        except Exception:
            # SUR-CONTRAINTE hydraulique : la perte de charge calculee depasse la
            # pression disponible -> pression de sortie negative (infaisable), le
            # solveur thermo plante. On signale sans casser la scene.
            self.markInvalid()
            self.grNode.setToolTip(
                "Perte de charge > pression disponible :\n"
                "débit et/ou longueur trop élevés pour la pression amont.")
            self.show_result("v", "-")
            self.show_result("re", "-")
            self.show_result("dp", "sur-contrainte")
            self.show_result("pout", "< 0 (infaisable)")
            self.value = fluid_out(a)     # laisse passer l'etat amont (pas de chute valide)
            return self.value

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("dpstat", "%.2f" % (getattr(m, "delta_P_static", 0.0) or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))
        self.show_result("transit", "%.1f" % m.transport_delay_s
                         if m.transport_delay_s is not None else "-")
        self.show_result("regime", REGIME_LABELS.get(m.fluid_regime, "-")
                         + ("" if m.quality is None else " (x = %.3f)" % m.quality))
        self.show_result("methode", m.flow_method or "-")
        if m.transport_delay:
            self._transport_state = m.transport_state
        self._time_pending = False

        # Mode thermique optionnel : conserve le comportement historique par défaut.
        self.show_result("qloss", "-")
        self.show_result("tsurf", "-")
        self.show_result("tout", "-")
        self._publish_signal_outputs(m)
        if self.choice("thermal", "Disabled") == self._HEAT_MODE:
            from PyqtSimulator.nodes.thermal_network import solve_island
            self._thermal_inlet, self._thermal_outlet = a, m.Outlet
            self._thermal_applied = False
            self._thermal_result = None
            try:
                solve_island(self)
            except Exception as exc:
                self.show_result("qloss", "n/a")
                self.show_result("tsurf", "n/a")
                self.show_result("tout", "n/a")
                self.grNode.setToolTip("Réseau thermique non résolu : %s" % str(exc))
            self.markInvalid(False)
        elif self.choice("thermal", "Disabled") in ("Enabled", self._BURIED_MODE):
            try:
                if self.choice("thermal", "Disabled") == self._BURIED_MODE:
                    q_loss_w, t_surf_c, t_out_c = self._apply_buried_pipe(a, m.Outlet)
                else:
                    q_loss_w, t_surf_c, t_out_c = self._apply_pipe_insulation(a, m.Outlet)
                self.show_result("qloss", "%.3f" % (q_loss_w / 1000.0))
                self.show_result("tsurf", "%.2f" % t_surf_c)
                self.show_result("tout", "%.2f" % t_out_c)
                self._publish_signal_outputs(
                    m,
                    q_loss_w=q_loss_w,
                    t_surf_c=t_surf_c,
                    t_out_c=t_out_c,
                    apply_heat=(self.choice("apply_heat", "No") == "Yes"),
                )
            except Exception as exc:
                self.show_result("qloss", "n/a")
                self.show_result("tsurf", "n/a")
                self.show_result("tout", "n/a")
                self.grNode.setToolTip("Calcul thermique non disponible: %s" % str(exc))

        self.value = fluid_out(m.Outlet)
        return self.value
