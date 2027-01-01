# -*- coding: utf-8 -*-
"""Nœud Output : puits terminal thermodynamique (affiche l'état du fluide :
titre vapeur, débits massique/volumique, T, P, h)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_OUTPUT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, PAS_UN_COURANT, make_fluid_port

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from types import SimpleNamespace


def _format_humid_gas_label(fluid_payload):
    composition = dict(fluid_payload.get("composition") or {})
    if not composition:
        return ""

    parts = []
    for species, fraction in composition.items():
        try:
            parts.append(f"{species}={float(fraction) * 100:.1f}%")
        except (TypeError, ValueError):
            parts.append(f"{species}={fraction}")

    return "Composition: " + ", ".join(parts)


def _est_melange(fluide):
    return isinstance(fluide, str) and "&" in fluide


@register_node(OP_NODE_OUTPUT)
class CalcNode_Output(CalcNode):
    icon = "icons/iso_puits_fluide.svg"
    op_code = OP_NODE_OUTPUT
    op_title = "Sortie"
    content_label_objname = "calc_node_output"
    # Sockets references are computed from the SVG draw rect: this places
    # the inlet at the left side of the icon and the signal at icon center.
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)

    INPUTS = [1]
    OUTPUTS = []
    HEIGHT = 290
    # Pression imposée par la sortie (condition limite réseau). Vide/0 = la sortie
    # suit la pression amont. Si > 0, elle IMPOSE la pression de refoulement : en
    # simulation hydraulique, cela permet de propager la pression à contre-courant
    # (via ThermodynamicCycles.Connect) pour qu'une pompe en amont voie sa vraie
    # pression de refoulement au lieu de l'imposer elle-même.
    FIELDS = [
        ("pimp", "Pression imposée (bar, 0 = libre)", 0.0),
    ]
    RESULTS = [
        ("fluid", "Fluide / état"),
        ("comp", "Composition"),
        ("fkg", "Débit (kg/h)"),
        ("nvflow", "Débit normal (Nm3/h)"),
        ("vflow", "Débit volumique (m3/h)"),
        ("p", "Pression (bar)"),
        ("h", "Enthalpie (kJ/kg-K)"),
        ("t", "Température (°C)"),
    ]

    def imposed_pressure_bar(self):
        """Pression imposée par cette sortie (condition limite réseau), en bar, ou None.

        Lue par les nœuds amont (ex. pompe) via
        `esm_node_helpers.downstream_imposed_pressure_bar` pour propager la
        pression à contre-courant."""
        try:
            p = self.num("pimp")
        except Exception:
            return None
        return p if p and p > 0 else None

    def evalImplementation(self):
        input_node, out_idx = self.getInputWithSocketIndex(0)
        if not input_node:
            self.grNode.setToolTip("Input is not connected")
            self.markInvalid()
            return

        val = input_node.eval(out_idx)
        if val is None:
            self.grNode.setToolTip("Input is NaN")
            self.markInvalid()
            return
        if not isinstance(val, (list, tuple)) or len(val) < 4:
            self.grNode.setToolTip(PAS_UN_COURANT)
            self.markInvalid()
            return

        # Pression imposée (condition limite réseau) : si > 0, on remplace la
        # pression amont par la consigne. En scripting, la propagation à
        # contre-courant vers la pompe se fait via Connect (voir Sink.Po_bar) ;
        # ici, la sortie affiche et publie l'état à la pression imposée.
        p_imp = self.num("pimp")
        if p_imp and p_imp > 0:
            val = [val[0], val[1], p_imp, val[3]]

        fluid_payload = val[0]
        if isinstance(fluid_payload, dict) and fluid_payload.get("backend") == "composition":
            return self._afficher_composition(val)
        fluid_name = fluid_payload.get("fluid", "humid_gas_mixture") if isinstance(fluid_payload, dict) else str(fluid_payload)
        is_humid_gas = isinstance(fluid_payload, dict) and fluid_payload.get("backend") == "humid_gas_mixture"

        try:
            self.T = ThermoPropsSI("T", "P", 100000 * val[2], "H", val[3] * 1000, fluid_payload) - 273.15
        except Exception:
            self.T = 0 - 273.15

        if is_humid_gas:
            self.show_result("fluid", fluid_name)
            self.show_result("comp", _format_humid_gas_label(fluid_payload))
            V_flow = val[1] / ThermoPropsSI("D", "P", 100000 * val[2], "T", (self.T + 273.15), fluid_payload)
            NV_flow = val[1] / ThermoPropsSI("D", "P", 100000 * 1.01325, "T", (15 + 273.15), fluid_payload)
        else:
            self.show_result("comp", "")
            # Mélange de gaz (air humide « HEOS::Nitrogen[...]&Oxygen[...] ») :
            # CoolProp ne donne pas sa pression critique. Pas d'état diphasique
            # affiché, densité à (P, T) (10/12/2026 : le nœud tombait en erreur).
            # Même règle pour un liquide INCOMP:: (eau de mer, eau glycolée ; VB128).
            sans_p_crit = _est_melange(fluid_payload) or 'INCOMP::' in str(fluid_payload).upper()
            p_crit = None if sans_p_crit else ThermoPropsSI(
                "Pcrit", None, None, None, None, fluid_payload)
            if p_crit is None:
                self.show_result("fluid", fluid_name)
            elif (100000 * val[2]) < p_crit:  # comparer à la pression critique
                Hv = ThermoPropsSI("H", "P", 100000 * val[2], "Q", 1, fluid_payload)
                Hl = ThermoPropsSI("H", "P", 100000 * val[2], "Q", 0, fluid_payload)
                self.Q = 1 - ((Hv - val[3] * 1000) / (Hv - Hl))

                if self.Q >= 1:
                    self.show_result("fluid", fluid_name + " vapeur" + "%.2f" % self.Q)
                elif (self.Q < 1 and self.Q > 0):
                    self.show_result("fluid", fluid_name + " diphasique" + "%.2f" % self.Q)
                else:
                    self.show_result("fluid", fluid_name + " liquide" + "%.2f" % self.Q)
            else:
                self.show_result("fluid", fluid_name + " supercritique")

            if p_crit is not None and (100000 * val[2]) < p_crit:
                if self.Q > 1:
                    V_flow = val[1] / ThermoPropsSI("D", "P", 100000 * val[2], "T", (self.T + 273.15), fluid_payload)
                elif (self.Q <= 1 and self.Q >= 0):
                    V_flow = self.Q * val[1] / ThermoPropsSI("D", "P", 100000 * val[2], "Q", 1, fluid_payload) + (1 - self.Q) * val[1] / ThermoPropsSI("D", "P", 100000 * val[2], "Q", 0, fluid_payload)
                else:
                    V_flow = val[1] / ThermoPropsSI("D", "P", 100000 * val[2], "T", (self.T + 273.15), fluid_payload)
            else:
                V_flow = val[1] / ThermoPropsSI("D", "P", 100000 * val[2], "T", (self.T + 273.15), fluid_payload)

            NV_flow = val[1] / ThermoPropsSI("D", "P", 100000 * 1.01325, "T", (15 + 273.15), fluid_payload)

        self.show_result("nvflow", "%.3f Nm3/h" % (NV_flow * 3600))
        self.show_result("vflow", "%.3f m3/h" % (V_flow * 3600))
        self.show_result("fkg", "%.3f kg/h" % (val[1] * 3600))
        self.show_result("p", "%.3f bar" % val[2])
        self.show_result("h", "%.3f kJ/kg-K" % val[3])
        self.show_result("t", "%.1f °C" % self.T)

        # Expose explicitement le port d'entree pour l'onglet Resultats
        # (affichage des donnees FluidPort des nœuds terminaux).
        inlet_port = FluidPort()
        inlet_port.fluid = fluid_payload
        inlet_port.F = val[1]
        inlet_port.P = val[2] * 1e5
        inlet_port.h = val[3] * 1000.0
        try:
            inlet_port.calculate_properties()
        except Exception:
            pass
        self._model = SimpleNamespace(Inlet=inlet_port)

        self.markInvalid(False)
        self.grNode.setToolTip("")
        self.value = val

        # Propagation ARRIÈRE de pression via le VRAI callback backend (ordonnanceur
        # de propagation + Connect) : la sortie impose sa pression au port de sortie
        # RÉEL du modèle amont, qui la voit et se recale (débit/enthalpie).
        p_imp = self.num("pimp")
        if p_imp and p_imp > 0 and not getattr(self, "_propagating", False):
            self._propagate_pressure_upstream(p_imp)

        # IMPORTANT: la propagation amont peut réévaluer des parents qui
        # re-marquent leurs descendants (dont cette Sortie) en dirty.
        # On nettoie explicitement en toute fin d'évaluation.
        self.markDirty(False)
        self.markInvalid(False)
        return val

    def _afficher_composition(self, val):
        """Courant à constituants : débit, composition, P et T. Ni volume ni enthalpie, le courant ne
        porte aucun modèle de propriétés."""
        port = make_fluid_port(val)
        base = "molaire" if port.composition_basis == "mole" else "massique"
        self.show_result("fluid", "courant à constituants")
        self.show_result("comp", "Fraction %s : %s" % (base, ", ".join(
            "%s=%.4g" % (e, x) for e, x in (port.composition or {}).items()) or "aucun débit"))
        for cle in ("nvflow", "vflow", "h"):
            self.show_result(cle, "-")
        self.show_result("fkg", "%.3f kg/h" % (port.F * 3600))
        self.show_result("p", "-" if port.P is None else "%.3f bar" % (port.P / 1e5))
        self.show_result("t", "-" if port.T is None else "%.1f °C" % (port.T - 273.15))
        self._model = SimpleNamespace(Inlet=port)
        self.grNode.setToolTip("")
        self.value = val
        self.markDirty(False)
        self.markInvalid(False)
        return val

    def _propagate_pressure_upstream(self, p_bar):
        """Impose `p_bar` DIRECTEMENT sur le port de sortie réel du modèle amont,
        dans un `propagation_context` : le BACKEND draine et recale (callback,
        Kirchhoff, h à T constante). Pur câblage — on ne fait que POSER une pression
        et LIRE le résultat, aucun calcul thermo ici. Pas de port fictif -> pas
        d'accumulation dans le graphe hydraulique."""
        up_node, _ = self.getInputWithSocketIndex(0)
        model = getattr(up_node, "_model", None)
        up_port = getattr(model, "Outlet", None)
        if up_port is None:
            return
        try:
            from ThermodynamicCycles.FluidPort.propagation import propagation_context
        except Exception:
            propagation_context = None
        self._propagating = True
        try:
            if propagation_context is not None:
                with propagation_context():
                    up_port.P = p_bar * 1e5     # -> callback backend (drain différé)
            else:
                up_port.P = p_bar * 1e5         # repli synchrone (rétro-compat)
            self._refresh_upstream(up_node, up_port)
            # CHAÎNAGE aval->amont : une fois les ΔP des éléments hydrauliques connues
            # (débit propagé en avant), on ré-évalue les Sources amont pour qu'elles
            # TIRENT la pression réseau COMPOSÉE (P_sortie + Σ ΔP) via
            # downstream_imposed_pressure_bar(). La garde _propagating empêche toute
            # re-propagation en boucle depuis cette sortie.
            self._reeval_upstream_sources(up_node)
        finally:
            self._propagating = False

    def _reeval_upstream_sources(self, start_node):
        """Collecte les nœuds RACINES (sans entrée = Sources) en amont de `start_node`
        et les ré-évalue. La cascade avant qui s'ensuit met à jour toute la branche
        avec la pression réseau composée ; l'éval de CETTE sortie revient en cache
        (non 'dirty'), donc pas de récursion."""
        seen = set()
        stack = [start_node]
        sources = []
        while stack:
            n = stack.pop()
            if id(n) in seen:
                continue
            seen.add(id(n))
            ups = []
            for i in range(len(getattr(n, "inputs", []) or [])):
                try:
                    up, _ = n.getInputWithSocketIndex(i)
                except Exception:
                    up = None
                if up is not None:
                    ups.append(up)
            if ups:
                stack.extend(ups)
            else:
                sources.append(n)
        for s in sources:
            try:
                s._suppress_descendant_dirty = True
                s.markDirty(True)
                s.eval()
            except Exception:
                pass
            finally:
                if hasattr(s, "_suppress_descendant_dirty"):
                    delattr(s, "_suppress_descendant_dirty")

    def _refresh_upstream(self, node, port):
        """Recopie l'état RÉSOLU PAR LE MODÈLE amont (P, h — calculés par le backend
        après propagation) dans la valeur publiée du nœud amont, puis ré-évalue ses
        AUTRES enfants fluides (capteurs) qui relisent la valeur en cache. Aucun
        calcul thermo ici : on ne fait que LIRE le port du modèle backend."""
        if port.P is None:
            return
        v = getattr(node, "value", None)
        if isinstance(v, (list, tuple)) and len(v) >= 4:
            node.value = [v[0], v[1], port.P / 1e5,
                          (port.h / 1000.0) if port.h is not None else v[3]]
        for child in node.getChildrenNodes():
            if child is self:
                continue
            try:
                child.markDirty(True)
                child.eval()
            except Exception:
                pass


