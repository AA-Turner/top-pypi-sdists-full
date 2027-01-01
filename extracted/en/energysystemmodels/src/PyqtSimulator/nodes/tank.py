# -*- coding: utf-8 -*-
"""Nœud Bâche / réservoir à niveau variable (2026-09-24).

En calcul permanent, la bâche impose au réseau la pression de son fond,
``p = P_ciel + ρ·g·h`` : c'est un nœud à pression imposée dont la valeur
dépend du niveau. En **simulation temporelle** (bouton « Simulation
temporelle »), le niveau évolue selon ``A·dh/dt = Q_entrant − Q_sortant`` —
``HydraulicNetwork.simulate``, validé contre une solution analytique et contre
EPANET en période étendue.

Les niveaux mini et maxi ne sont pas des butées : les franchir ARRÊTE la
simulation (« bâche vide » / « déborde »), ils ne sont jamais écrêtés.
Plusieurs tuyauteries peuvent arriver sur l'entrée et partir de la sortie.

**Pilotée par une série chronologique** (nœud 980, 2026-11-26) : la bâche suit
le protocole d'équipement à mémoire (``reset_time_state`` / ``arm_time_step`` /
``time_step_pending``) ; son niveau se propage d'un pas au suivant par le même
bilan que la simulation temporelle (``network.Tank.advance`` : section
constante ou courbe de volume), sur la durée réelle du pas du fichier. Le
moteur historique transmet le débit entrant à la sortie : sans soutirage
imposé, le débit net est nul et le niveau ne bouge pas (défaut, inchangé). Le
choix « Soutirage » = « Débit imposé » fixe le débit sortant (champ, ou signal
``F_out_kgs`` relié à une série). Franchir un niveau d'alarme rend la bâche
invalide (``TankLevelError``) ; avec « Débordement » = « Oui », le niveau reste
au maximum et l'excès est compté comme déversé. La ligne relevée au pas i est
l'état en FIN de pas (convention du nœud 980).
"""

from types import SimpleNamespace

from PyqtSimulator.calc_conf import register_node, OP_NODE_TANK
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

G = 9.80665


class TankLevelError(ValueError):
    """Niveau d'alarme franchi pendant une simulation pilotée (jamais écrêté)."""


@register_node(OP_NODE_TANK)
class CalcNode_Tank(CalcNode):
    icon = "icons/iso_reservoir_atmospherique.svg"
    op_code = OP_NODE_TANK
    op_title = "Bâche (niveau variable)"
    content_label_objname = "calc_node_tank"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 380

    _DRAW_INLET = "Débit entrant"
    _DRAW_IMPOSED = "Débit imposé"

    FIELDS = [
        ("area", "Section de la bâche (m²)", 2.0),
        ("level", "Niveau initial (m)", 1.5),
        ("level_min", "Niveau bas d'alarme (m)", 0.2),
        ("level_max", "Niveau haut d'alarme (m)", 3.0),
        ("ptop", "Pression du ciel (bar abs)", 1.01325),
        # Cuve non cylindrique (2026-11-09), comme EPANET : « niveau:volume, … »
        # en m et m3, niveaux et volumes croissants. Vide = section constante.
        ("volume_curve", "Courbe de volume (niveau m : volume m³, …) — vide = section", ""),
        ("fout", "Débit soutiré imposé (kg/s)", 0.0),
    ]
    CHOICES = [
        # Plein : le niveau reste au maximum et l'exces est deverse (simulation
        # temporelle), au lieu d'arreter la simulation (defaut, inchange).
        ("overflow", "Débordement (simulation temporelle)", ["Non", "Oui"], "Non"),
        # Moteur historique : débit sortant = débit entrant (défaut, inchangé)
        # ou imposé (bilan de niveau sous une série chronologique).
        ("draw", "Soutirage", [_DRAW_INLET, _DRAW_IMPOSED], _DRAW_INLET),
    ]
    FIELD_VISIBILITY = {"fout": ("draw", _DRAW_IMPOSED)}
    RESULTS = [
        ("p", "Pression au fond (bar)"),
        ("qnet", "Débit net entrant (m³/h)"),
        ("level_end", "Niveau final (simulation, m)"),
        ("autonomie", "Temps avant alarme (h)"),
        ("spill", "Volume déversé (m³)"),
    ]
    SIGNAL_LABELS = {
        "level_m": "Niveau (m)",
        "volume_m3": "Volume (m³)",
        "q_net_m3h": "Débit net entrant (m³/h)",
        "P_bottom_bar": "Pression au fond (bar)",
        "F_in_kgs": "Débit entrant (kg/s)",
        "F_out_kgs": "Débit soutiré (kg/s)",
        "spill_m3": "Volume déversé cumulé (m³)",
        "autonomy_h": "Temps avant alarme (h)",
    }

    # --- protocole d'équipement à mémoire (nœud « Séries chronologiques ») ---
    # Hors simulation pilotée : niveau = niveau initial (inchangé). Piloté : le
    # niveau se propage d'un pas au suivant ; une réévaluation sans pas armé
    # (affichage) rejoue le DERNIER pas depuis son état de départ.
    _sim_driven = False
    _sim_dt = None
    _sim_pending = False
    _sim_level_start = None
    _sim_level_now = None
    _sim_spill_start = 0.0
    _sim_spill_now = 0.0

    def reset_time_state(self):
        self._sim_driven = True
        self._sim_dt = None
        self._sim_pending = False
        self._sim_level_start = self._sim_level_now = self.num("level", 0.0)
        self._sim_spill_start = self._sim_spill_now = 0.0

    def arm_time_step(self, dt_s):
        self._sim_dt = max(1e-6, float(dt_s))
        self._sim_pending = True

    def time_step_pending(self):
        return bool(self._sim_pending)

    # --- modèle -------------------------------------------------------------
    def tank_model(self, level=None):
        """``network.Tank`` des paramètres saisis (bilan et contrôles partagés
        avec la simulation temporelle)."""
        from ThermodynamicCycles.Hydraulic.network import Tank
        from energysystemmodels.adapters.nodal_network import _volume_curve
        curve = _volume_curve(self.get_param_text("volume_curve", "") or "")
        return Tank(self.title or "bâche",
                    None if curve is not None else self.num("area", 2.0),
                    self.num("level", 0.0) if level is None else level,
                    level_min=self.num("level_min", 0.0),
                    level_max=self.num("level_max", float("inf")),
                    P_top=self.num("ptop", 1.01325) * 1e5,
                    volume_curve=curve,
                    can_overflow=self.choice("overflow", "Non") == "Oui")

    def bottom_pressure_bar(self, fluid, h_kjkg, level=None):
        """p = P_ciel + rho.g.h, rho du fluide arrivant."""
        p_top = self.num("ptop", 1.01325) * 1e5
        rho = ThermoPropsSI("D", "P", p_top, "H", h_kjkg * 1000.0, fluid)
        h = self.num("level", 0.0) if level is None else level
        return (p_top + rho * G * h) / 1e5

    def evalOperation(self, input1, input2):
        # Moteur historique : la bache transmet le fluide a la pression de son
        # fond. Le bilan de niveau n'a de sens qu'en simulation temporelle ou
        # pilotee par une serie chronologique.
        a = make_fluid_port(input1)
        imposed = self.choice("draw", self._DRAW_INLET) == self._DRAW_IMPOSED
        if not imposed and not self._sim_driven:
            # comportement historique, bit pour bit
            p_bar = self.bottom_pressure_bar(a.fluid, a.h / 1000.0)
            self.show_result("p", "%.5f" % p_bar)
            self._model = None
            self.value = [input1[0], a.F, p_bar, a.h / 1000.0]
            return self.value

        params = SimpleNamespace(F_out_kgs=self.num("fout", 0.0))
        if imposed:
            from PyqtSimulator.nodes.signal_bus import inject_incoming
            inject_incoming(self, params)          # série reliée -> F_out_kgs
        F_out = float(params.F_out_kgs) if imposed else float(a.F)
        if F_out < 0.0:
            raise ValueError("Bâche « %s » : débit soutiré négatif (%g kg/s)." % (self.title, F_out))
        p_top = self.num("ptop", 1.01325) * 1e5
        rho = ThermoPropsSI("D", "P", p_top, "H", a.h, a.fluid)
        q_net = (float(a.F) - F_out) / rho                       # m3/s
        tank = self.tank_model()
        level, spill = tank.level, 0.0
        if self._sim_driven and self._sim_dt is not None:
            if self._sim_pending:
                self._sim_level_start = self._sim_level_now
                self._sim_spill_start = self._sim_spill_now
            level = tank.advance(self._sim_level_start, q_net, self._sim_dt)
            if tank.can_overflow and level > tank.level_max:
                # plein : le niveau reste au maximum, l'exces est deverse
                spill = tank.volume(level) - tank.volume(tank.level_max)
                level = tank.level_max
            if level < tank.level_min - 1e-12:
                raise TankLevelError("Bâche « %s » VIDE : niveau %.4f m < minimum %.4f m."
                                     % (self.title, level, tank.level_min))
            if level > tank.level_max + 1e-12:
                raise TankLevelError("Bâche « %s » DÉBORDE : niveau %.4f m > maximum %.4f m."
                                     % (self.title, level, tank.level_max))
            if self._sim_pending:
                self._sim_level_now = level
                self._sim_spill_now = self._sim_spill_start + spill
                self._sim_pending = False
            spill_total = self._sim_spill_start + spill
        else:
            spill_total = 0.0
        # temps avant alarme au debit net courant (None : aucune alarme atteinte)
        autonomy_h = None
        if q_net < 0.0:
            autonomy_h = (tank.volume(level) - tank.volume(tank.level_min)) / -q_net / 3600.0
        elif q_net > 0.0 and not tank.can_overflow and tank.level_max != float("inf"):
            autonomy_h = (tank.volume(tank.level_max) - tank.volume(level)) / q_net / 3600.0
        p_bar = (p_top + rho * G * level) / 1e5
        self._model = SimpleNamespace(
            level_m=level, volume_m3=tank.volume(level), q_net_m3h=q_net * 3600.0,
            P_bottom_bar=p_bar, F_in_kgs=float(a.F), F_out_kgs=F_out,
            spill_m3=spill_total, autonomy_h=autonomy_h)
        self.show_result("p", "%.5f" % p_bar)
        self.show_result("qnet", "%.4f" % (q_net * 3600.0))
        self.show_result("level_end", "%.4f" % level)
        self.show_result("autonomie", "-" if autonomy_h is None else "%.2f" % autonomy_h)
        self.show_result("spill", "%.4f" % spill_total)
        self.value = [input1[0], F_out, p_bar, a.h / 1000.0]
        return self.value
