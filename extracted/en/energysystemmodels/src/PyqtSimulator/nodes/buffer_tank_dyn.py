# -*- coding: utf-8 -*-
"""Nœud Ballon tampon (dynamique) : ``FlashTank.FlashTankDynamique``.

Entrée 0 : alimentation (fluide pur CoolProp, ou air humide de
``FluidPort.humid_air``, mélange N2/O2/Ar/eau). Sortie 0 : soutirage HAUT
(vapeur ou air humide, débit saisi = appel du réseau) ; sortie 1 : PURGE
BASSE (liquide / condensat). Modèle de COMPORTEMENT physique (états masse
et énergie interne sur un volume rigide), validé Moran 2003 ex. 4.3 et
Atlas Copco 2015 § 5.6 (voir sa docstring). Le dimensionnement est
``FlashTank.receiver_sizing`` (modèle de design distinct).

Pas de temps : hors simulation, une évaluation = un pas depuis l'état
initial ; piloté par « Séries chronologiques » (même protocole que la bâche
et le ballon de stockage), l'état passe d'un pas au suivant et une
réévaluation sans pas armé rejoue le dernier pas sans avancer.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_BUFFER_TANK_DYN
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.FlashTank import FlashTankDynamique as FD
from ThermodynamicCycles.Connect import Fluid_connect

MODES = ["Air humide (air comprimé)", "Fluide pur (ballon flash)"]
_ETAT = ('M', 'U', 'P', 'T', 'rho', 'u', 'x', 'niveau', 'Ma', 'Mw', 'M_liquide',
         'M0', 'U0')


@register_node(OP_NODE_BUFFER_TANK_DYN)
class CalcNode_BufferTankDyn(CalcNode):
    icon = "icons/iso_ballon_tampon_dynamique.svg"
    op_code = OP_NODE_BUFFER_TANK_DYN
    op_title = "Ballon tampon (dynamique)"
    content_label_objname = "calc_node_buffer_tank_dyn"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22), ("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 600
    WIDTH = 270
    CHOICES = [("mode", "Contenu", MODES, MODES[0])]
    FIELDS = [
        ("v", "Volume (m³)", 1.0),
        ("p0", "Pression initiale (bar abs)", 8.0),
        ("t0", "Température initiale (°C)", 30.0),
        ("rh0", "Humidité relative initiale (%) / titre (fluide pur)", 0.0),
        ("fout", "Soutirage haut = appel du réseau (kg/s)", 0.0),
        ("fpurge", "Purge basse (kg/s, limitée au condensat présent)", 0.0),
        ("ua", "UA paroi (W/K, 0 = adiabatique)", 0.0),
        ("tamb", "Température ambiante (°C)", 20.0),
        ("dt", "Pas de temps (s)", 10.0),
    ]
    #: grandeurs pilotables par signal (en plus des attributs du modele)
    SIGNAL_INPUTS_DOC = ("appel_kg_s", "purge_kg_s")
    RESULTS = [
        ("p", "Pression (bar abs)"),
        ("t", "Température (°C)"),
        ("dpdt", "dP/dt (bar/min)"),
        ("cond", "Condensat au fond (kg)"),
        ("purge", "Purge (kg/h)"),
    ]

    # --- pilotage par une série chronologique ---
    _sim_driven = False
    _sim_dt = None
    _sim_pending = False
    _sim_state_start = None
    _sim_state_now = None

    def reset_time_state(self):
        self._sim_driven = True
        self._sim_dt = None
        self._sim_pending = False
        self._sim_state_start = self._sim_state_now = None

    def arm_time_step(self, dt_s):
        self._sim_dt = max(1e-6, float(dt_s))
        self._sim_pending = True

    def time_step_pending(self):
        return bool(self._sim_pending)

    def evalOperation(self, input1, input2):
        b = FD.Object()
        Fluid_connect(b.Inlet, make_fluid_port(input1))
        humide = self.choice("mode", MODES[0]) == MODES[0]
        b.humid_air = humide
        b.V = self.num("v")
        b.P0 = self.num("p0") * 1e5
        b.T0 = self.num("t0") + 273.15
        if humide:
            b.RH0 = self.num("rh0", 0.0) / 100.0
        else:
            b.fluid = b.Inlet.fluid
            b.x0 = self.num("rh0", 0.0) / 100.0 if self.num("rh0", 0.0) > 0 else None
            if b.x0 is not None:
                b.T0 = None
        b.dt = self.num("dt")
        if self.num("ua", 0.0) > 0:
            b.UA_paroi, b.T_amb = self.num("ua"), self.num("tamb") + 273.15
        # appel du reseau et purge : saisis, ou recus par SIGNAL (appel_kg_s,
        # purge_kg_s) -- ex. profil d'appel d'une serie chronologique
        from types import SimpleNamespace
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        cmd = SimpleNamespace(appel_kg_s=self.num("fout", 0.0),
                              purge_kg_s=self.num("fpurge", 0.0))
        inject_incoming(self, cmd)
        b.Outlet.F = float(cmd.appel_kg_s)
        b.Drain.F = float(cmd.purge_kg_s)
        if self._sim_driven and self._sim_dt is not None:
            b.dt = self._sim_dt
            if self._sim_pending:
                self._sim_state_start = self._sim_state_now
            if self._sim_state_start is not None:
                for k, v in self._sim_state_start.items():
                    setattr(b, k, v)
        b.calculate()
        b.P_bar = b.P / 1e5                     # emis par signal (ex. mesure d'un PID)
        self._model = b
        if self._sim_driven and self._sim_pending:
            self._sim_state_now = {k: getattr(b, k, None) for k in _ETAT}
            self._sim_pending = False
        self.show_result("p", fmt(b.P, "%.4f", 1e-5))
        self.show_result("t", fmt(b.T - 273.15 if b.T is not None else None, "%.2f"))
        self.show_result("dpdt", fmt(b.dPdt, "%.4f", 60e-5))
        self.show_result("cond", fmt(b.M_liquide, "%.3f") if humide else "-")
        self.show_result("purge", fmt(getattr(b, 'purge_flow', None), "%.3f", 3600.0)
                         if humide else fmt(b.Drain.F, "%.3f", 3600.0))
        self.value = [fluid_out(b.Outlet), fluid_out(b.Drain)]
        return self.value
