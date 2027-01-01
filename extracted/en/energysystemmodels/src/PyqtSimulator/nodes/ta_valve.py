# -*- coding: utf-8 -*-
"""Nœud Vanne TA (équilibrage hydraulique) : perte de charge en fonction Kv."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_TA_VALVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import TA_Valve
from ThermodynamicCycles.Connect import Fluid_connect


DEFAULT_TA_VALVE_TYPE = "STAD-DN20"


def ta_valve_types():
    """Types/DN proposés dans la palette = ceux que le modèle sait calculer.

    Source unique de vérité: `TA_Valve.Object().kv_values`. Figer la liste ici
    la laissait dériver (12 types exposés sur 119 : seule la famille STAD était
    complète, et STAV/STAG/STAP/STAM/STAZ/TBV/MDFO/STA étaient invisibles).
    Toute vanne ajoutée au modèle apparaît désormais sans retoucher ce fichier.
    """
    try:
        types = list(TA_Valve.Object().kv_values)
    except Exception:
        # Un nœud non importable casserait toute la palette: on dégrade.
        return [DEFAULT_TA_VALVE_TYPE]
    if DEFAULT_TA_VALVE_TYPE not in types:
        types.insert(0, DEFAULT_TA_VALVE_TYPE)
    return types


@register_node(OP_NODE_TA_VALVE)
class CalcNode_TAValve(CalcNode):
    icon = "icons/iso_vanne_equilibrage.svg"
    op_code = OP_NODE_TA_VALVE
    op_title = "Vanne TA"
    content_label_objname = "calc_node_ta_valve"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -35, 10)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 10)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 340

    CHOICES = [
        ("dn", "Type / DN", ta_valve_types(), DEFAULT_TA_VALVE_TYPE),
        # Lu par TAValveOptim seulement. La vanne principale (« Partner
        # valve » de Petitjean 2000) est commune aux circuits : elle reprend
        # l'excès de pression et révèle le surdimensionnement de la pompe.
        ("optrole", "Rôle dans TAValveOptim",
         ["Vanne de circuit", "Vanne principale (reprend l'excès)"], "Vanne de circuit"),
        # 08/12/2026 : densite relative rho1/rho0 (ANSI/ISA-75.01.01-2002 eq. 1
        # p. 14) ; « Oui » par defaut depuis le 09/12/2026 (VB6), « Non » =
        # ancien calcul, inchange.
        ("densrel", "Densité relative ρ/ρ0 dans ΔP (ISA eq. 1)", ["Oui", "Non (historique)"], "Oui"),
    ]
    FIELDS = [
        ("turns", "Ouverture (tours)", 2.0),
        # Lu par l'optimiseur TAValveOptim seulement (menu Simulation) ; sans
        # effet sur le calcul de la vanne. 0 = vanne laissée hors optimisation.
        ("qtarget", "Débit visé pour TAValveOptim (m³/h ; 0 = vitesse par défaut)", 0.0),
        # Option thermique de TAValveOptim : ΔT voulu sur l'usage du circuit.
        ("dttarget", "ΔT visé sur l'usage du circuit, pour TAValveOptim (K ; 0 = aucun)", 0.0),
    ]
    #: Le volant d'une vanne TA se lit au DIXIEME de tour : le dialogue refuse
    #: un deuxieme chiffre apres la virgule (6,5 et non 6,54).
    FIELD_DECIMALS = {"turns": 1}

    def set_param_text(self, key, value):
        if key == "turns":
            # virgule decimale acceptee a la saisie ; « 6,5 » rendait la valeur
            # par defaut (float("6,5") leve, `num` se repliait en silence)
            value = str(value).strip().replace(",", ".")
        super().set_param_text(key, value)

    RESULTS = [
        ("kv", "Kv (-)"),
        ("q", "Débit volumique (m3/h)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("plage", "Ouvertures admises"),
        # Remplis par TAValveOptim : un CONSEIL, le champ « Ouverture » n'est
        # jamais modifié par l'optimiseur.
        ("topt", "Réglage conseillé par TAValveOptim (tours)"),
        ("ecart", "Écart au débit visé : actuel → conseillé (%)"),
    ]

    def expose_backend_model(self, values, outlet_state):
        """Solveur nodal : construit le modele `TA_Valve.Object` a l'etat
        resolu (debit massique, pression d'entree, enthalpie) pour que le
        dialogue propose la courbe de reseau de la vanne A SON REGLAGE, comme
        avec le moteur historique. Sans etat complet, pas de modele (et donc
        pas de case a cocher) plutot qu'une courbe inventee.

        Ecart declare : le modele convertit le debit a la masse volumique
        LOCALE du fluide, le solveur nodal a celle du reseau ; sur un retour a
        63 °C d'un reseau a 90 °C, la perte au point de fonctionnement de la
        courbe differe de ~3 % de celle affichee par le noeud."""
        self._network_curve_model = None
        try:
            m_flow = float(values["mass_flow"])
            P_in = float(values["pressure_in"])
            h = float(outlet_state["enthalpy"])
            fluid = outlet_state["fluid"]
        except (KeyError, TypeError, ValueError):
            return None
        if not (m_flow > 0.0 and P_in > 0.0 and h == h):
            return None
        m = TA_Valve.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        m.Inlet.fluid = fluid
        m.Inlet.F, m.Inlet.P, m.Inlet.h = m_flow, P_in, h
        m.Outlet.P = None
        m.dn = self.choice("dn", DEFAULT_TA_VALVE_TYPE)
        m.nb_tours = self.num("turns")
        m.densite_relative = self.choice("densrel", "Oui") != "Non (historique)"
        try:
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                m.calculate()
        except Exception:
            return None
        # PAS dans `_model` : la table des courants le lit, et elle doit garder
        # les pressions du solveur nodal (ecart de masse volumique ci-dessus).
        self._network_curve_model = m
        return m

    def imposed_pressure_bar(self):
        """Pression (bar) imposée à l'amont = pression aval imposée + ΔP vanne.

        Permet à la pompe amont (mode courbe) de voir la contre-pression réseau
        complète quand une Sortie impose une pression en aval de la vanne.
        """
        down = self.downstream_imposed_pressure_bar()
        if down is None:
            return None
        model = getattr(self, "_model", None)
        dp_bar = 0.0
        try:
            dp_bar = float(getattr(model, "delta_P", 0.0) or 0.0) / 1e5
        except Exception:
            dp_bar = 0.0
        return float(down) + dp_bar

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = TA_Valve.Object()
        # Callbacks de pression desactives (cf. straight_pipe) : eval FORWARD, poser
        # Inlet.P ne doit pas declencher un calculate() premature / mode inverse.
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None                 # force le MODE DIRECT : Outlet = Inlet - dP

        dn = self.choice("dn", DEFAULT_TA_VALVE_TYPE)
        m.dn = dn
        m.nb_tours = self.num("turns")
        m.densite_relative = self.choice("densrel", "Oui") != "Non (historique)"

        # L'ouverture ne se lit pas pareil selon la famille (STAD/STAF: tours;
        # TBV-LF/NF: positions 1..10; MDFO: orifice fixe, seul 0 existe) et le
        # modèle lève hors plage. On affiche la plage pour rendre l'erreur
        # actionnable au lieu d'un simple tooltip rouge.
        self.show_result("plage", self._opening_range_text(m, dn))

        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)
        try:
            m.calculate()
        except Exception:
            # SUR-CONTRAINTE : perte de charge > pression disponible -> sortie
            # negative (infaisable). On signale sans casser la scene.
            self.markInvalid()
            self.grNode.setToolTip(
                "Perte de charge > pression disponible :\n"
                "vanne trop fermée / débit trop élevé pour la pression amont.")
            self.show_result("dp", "sur-contrainte")
            self.show_result("pout", "< 0 (infaisable)")
            self.value = fluid_out(a)
            return self.value

        kv = m.get_kv_value()
        self.show_result("kv", "%.4f" % kv)
        self.show_result("q", "%.3f" % (m.q if m.q is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value

    @staticmethod
    def _opening_range_text(model, dn):
        """Plage d'ouverture tabulée pour ce type, ex. "0.5 à 4"."""
        points = model.kv_values.get(dn) or []
        if not points:
            return "-"
        openings = sorted(p[0] for p in points)
        if openings[0] == openings[-1]:
            return "%g (fixe)" % openings[0]
        return "%g à %g" % (openings[0], openings[-1])
