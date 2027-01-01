# -*- coding: utf-8 -*-
"""Nœud Vanne générique avec coefficient Kv."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GENERAL_VALVE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt
from PyqtSimulator.nodes.signal_bus import inject_incoming

from ThermodynamicCycles.Hydraulic import GeneralValve
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_GENERAL_VALVE)
class CalcNode_GeneralValve(CalcNode):
    icon = "icons/iso_vanne.svg"
    op_code = OP_NODE_GENERAL_VALVE
    op_title = "Vanne générique (Kv)"
    content_label_objname = "calc_node_general_valve"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 520

    FIELDS = [
        ("kvs", "Coefficient Kv max (m³/h)", 20.0),
        ("d_mm", "Diamètre nominal (mm)", 50),
        ("ouverture", "Ouverture (%)", 100.0),
        ("fl", "F_L recuperation de pression (IEC)", 0.9),
        ("flp", "F_LP avec raccords (IEC, 0 = sans raccords)", 0.0),
        ("fp", "F_P geometrie de tuyauterie (IEC)", 1.0),
    ]
    # Un regulateur (PID) peut piloter l'ouverture par sa socket de signal :
    # attribut `ouverture` du modele, fraction 0..1 (sortie d'un PID borne 0..1).
    # Le champ « Ouverture (%) » se grise alors dans l'IHM.
    FIELD_SIGNAL_ATTR = {"ouverture": "ouverture"}
    CHOICES = [
        ("curve", "Courbe d'ouverture",
         ["Logarithmique (% égal)", "Linéaire"], "Logarithmique (% égal)"),
        # Story 80-13. « historique » reste le défaut (règle D1) mais publie un ζ
        # qui ne suit ni le Kv ni l'ouverture ; « IEC (Kv = 0,865 Cv) » le corrige.
        ("zeta_model", "Modèle du ζ exporté",
         ["historique", "IEC (Kv = 0,865 Cv)"], "historique"),
        # 2026-12-02 : debit bloque / cavitation (IEC 60534-2-1, Fisher CVH
        # 2001 ch. 5) ; p_v et p_c lus dans CoolProp pour le fluide du port.
        ("iec", "Controle d'engorgement IEC 60534-2-1", ["Non", "Oui"], "Non"),
        # 08/12/2026 : densite relative rho1/rho0 (ANSI/ISA-75.01.01-2002 eq. 1
        # p. 14) ; « Oui » par defaut depuis le 09/12/2026 (VB6), « Non » =
        # ancien calcul, inchange.
        ("densrel", "Densité relative ρ/ρ0 dans ΔP (ISA eq. 1)", ["Oui", "Non (historique)"], "Oui"),
    ]
    RESULTS = [
        ("q", "Débit (m³/h)"),
        ("kv_eff", "Kv effectif (m³/h)"),
        ("zeta", "ζ (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("dpmax", "ΔP max admissible (Pa)"),
        ("qmax", "Débit max admissible (m³/h)"),
        ("cav", "Etat (aucune / cavitation / flashing)"),
    ]

    def _configured_model(self, a):
        """Modele configure par les champs du noeud, entree reliee a ``a``."""
        m = GeneralValve.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None

        m.Kvs = self.num("kvs")
        m.D_mm = self.num("d_mm")
        ouverture_pct = self.num("ouverture")
        curve_choice = self.choice("curve", "Logarithmique (% égal)")
        if "Linéaire" in curve_choice:
            m.cv_curve = m._linear_curve
        else:
            m.cv_curve = m._equal_percentage_curve
        zeta_choice = self.choice("zeta_model", "historique")
        m.zeta_model = 'iec' if "IEC" in zeta_choice else 'legacy'
        m.densite_relative = self.choice("densrel", "Oui") != "Non (historique)"
        if self.choice("iec", "Non") == "Oui":
            from CoolProp.CoolProp import PropsSI
            T_in = PropsSI('T', 'P', a.P, 'H', a.h, a.fluid)
            m.F_L = self.num("fl")
            m.p_v = PropsSI('P', 'T', T_in, 'Q', 0, a.fluid)     # pression de vapeur
            m.p_c = PropsSI('Pcrit', a.fluid)                     # pression critique
            flp = self.num("flp", 0.0)
            m.F_LP = flp if flp > 0 else None
            m.F_P = self.num("fp", 1.0)
        m.set_opening(ouverture_pct)
        # signal entrant (PID) : ecrase l'ouverture saisie, avant le calcul
        inject_incoming(self, m)
        return m

    def complete_backend_display(self, inlet, values):
        """Solveur nodal (VB86) : debit, Kv, limite d'engorgement et etat, que
        le nodal ne publie pas, recalcules par le meme modele sur l'entree
        resolue. La perte de charge et la pression aval restent celles du
        solveur."""
        m = self._configured_model(make_fluid_port(inlet))
        m.calculate()
        q = (m.Inlet.F * 3600) / m.rho if m.rho > 0 else 0.0
        return {"q": "%.3f" % q,
                "kv_eff": "%.2f" % (m.Kv_effective or 0.0),
                "zeta": "%.5f" % (m.zeta or 0.0),
                "dpmax": fmt(m.dp_max, "%.1f"),
                "qmax": fmt(m.q_max, "%.3f"),
                "cav": m.cavitation_state or "-"}

    #: calcul sans mémoire ; le signal d'ouverture reçu est dans la clé (CalcNode.MEMO_EVAL)
    MEMO_EVAL = True

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = self._configured_model(a)
        self._model = m

        try:
            m.calculate()
        except Exception:
            self.markInvalid()
            self.grNode.setToolTip("Erreur calcul vanne générique")
            self.show_result("q", "-")
            self.show_result("kv_eff", "-")
            self.show_result("zeta", "-")
            self.show_result("dp", "erreur")
            self.show_result("pout", "-")
            self.value = fluid_out(a)
            return self.value

        Q_m3_h = (m.Inlet.F * 3600) / m.rho if m.rho > 0 else 0
        self.show_result("q", "%.3f" % Q_m3_h)
        self.show_result("kv_eff", "%.2f" % (m.Kv_effective if m.Kv_effective else 0.0))
        self.show_result("zeta", "%.5f" % (m.zeta if m.zeta else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))
        self.show_result("dpmax", fmt(m.dp_max, "%.1f"))
        self.show_result("qmax", fmt(m.q_max, "%.3f"))
        self.show_result("cav", m.cavitation_state or "-")

        self.value = fluid_out(m.Outlet)
        return self.value
