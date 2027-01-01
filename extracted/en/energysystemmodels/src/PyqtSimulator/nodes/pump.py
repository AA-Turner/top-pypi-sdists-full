# -*- coding: utf-8 -*-
"""Nœud Pompe — modèle UNIQUE (ThermodynamicCycles.Pump.Pump).

Deux modes, sélectionnés par la CHOICE « Mode » :
  - « Courbe (3 points) » : pompe définie empiriquement par sa courbe
    caractéristique (débits X_F, HMT Y_hmt, rendements Y_eta) interpolée
    (régression polynomiale). Le point de fonctionnement est trouvé pour la
    pression de refoulement imposée.
  - « Débit imposé » : la pompe délivre un débit constant sans se fier à la
    courbe (test / pompe supposée sélectionnée pour ce débit). Une courbe de
    pompe IDÉALE passant par ce point est proposée -> même modèle en
    dimensionnement et en simulation.

NPSH : le NPSH requis est une donnée constructeur, saisie soit comme valeur
unique, soit comme COURBE en fonction du débit (deux listes, comme la HMT) —
la marge suit alors le point de fonctionnement. La courbe est relue entre ses
points, jamais extrapolée ; valeur unique et courbe ensemble sont refusées.

L'onglet Configuration affiche un aperçu (texte + courbe HMT/rendement live),
y compris la courbe proposée en mode « Débit imposé ».

Remarque : Pump.calculate() importe scikit-learn / scipy pour l'ajustement ; si
ces dépendances manquent, le nœud se marque invalide (erreur capturée par eval).
"""

import numpy as np
import logging

from PyqtSimulator.calc_conf import register_node, OP_NODE_PUMP
from PyqtSimulator.calc_node_base import (
    SaisieIllisible, lire_liste, lire_nombre, verifier_courbe)
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Pump import Pump
from ThermodynamicCycles.Connect import Fluid_connect


logger = logging.getLogger("energysystemmodels.pyqtsimulator")



#: Choix « Le rendement de la courbe est celui » (libellés de l'adaptateur nodal).
ETA_PUMP = "de la pompe seule (puissance à l'arbre)"
ETA_GROUP = "du groupe moto-pompe (puissance électrique absorbée)"

#: Choix « Variation de vitesse » (mêmes libellés que l'adaptateur nodal).
VSD_OFF, VSD_ON = "Sans", "Avec (fréquence réglable)"

#: modes de courbe d'EPANET, calcules par le solveur nodal seulement (2026-11-09)
NODAL_ONLY_PUMP_MODES = ("Loi de puissance (1 ou 3 points)", "Courbe multipoint",
                         "Puissance constante")

@register_node(OP_NODE_PUMP)
class CalcNode_Pump(CalcNode):
    icon = "icons/iso_pompe_liquide.svg"
    op_code = OP_NODE_PUMP
    op_title = "Pompe"
    content_label_objname = "calc_node_pump"
    SOCKET_POS_INPUTS = [("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -30)]

    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 470
    CHOICES = [
        # Les trois derniers modes (2026-11-09) sont ceux d'EPANET, calcules par
        # le solveur nodal seulement (PowerCurvePumpElement, PiecewisePumpElement,
        # ConstantPowerPumpElement). Le defaut et les scenes existantes ne
        # changent pas.
        ("mode", "Mode", ["Courbe (3 points)", "Débit imposé"] + list(NODAL_ONLY_PUMP_MODES),
         "Courbe (3 points)"),
        # 2026-09-24 -- solveur nodal : une pompe a l'ARRET ne fournit aucune
        # hauteur (pompe de secours).
        # 2026-11-12 -- « Arrêt » = pompe arretee ELECTRIQUEMENT : aucune
        # hauteur, et aucun retour d'eau a travers elle (PumpElement).
        ("etat", "État (solveur nodal)", ["Marche", "Arrêt"], "Marche"),
        # 2026-11-12 -- variateur de fréquence : la courbe saisie est celle de
        # la fréquence nominale ; à une autre fréquence elle est transposée
        # par les lois de similitude (débit ~ f, HMT ~ f², puissance ~ f³,
        # TI B 4 402 p.7). Mode « Courbe (3 points) ». TAValveOptim conseille
        # la fréquence des pompes qui l'ont activée.
        ("vsd", "Variation de vitesse", [VSD_OFF, VSD_ON], VSD_OFF),
        # 2026-11-12 -- ce que mesure la courbe de rendement : la pompe seule
        # (catalogue d'une pompe à arbre nu, puissance P2) ou le groupe
        # moto-pompe (monobloc, circulateur : puissance électrique P1).
        ("rendtype", "Le rendement de la courbe est celui", [ETA_PUMP, ETA_GROUP], ETA_PUMP),
    ]
    FIELDS = [
        ("pdis", "Pression refoulement (bar)", 5.0),
        # Mode « Puissance constante » : puissance HYDRAULIQUE rho.g.Q.H
        ("power", "Puissance hydraulique (kW)", 0.0),
        # Mode courbe : points caractéristiques (valeurs séparées par des virgules)
        ("xf", "Débits courbe (m³/h)", "2, 15, 30"),
        ("yhmt", "HMT courbe (m)", "44, 35, 20"),
        ("yeta", "Rendements courbe (-)", "0.4, 0.8, 0.6"),
        # Variation de vitesse : fréquences du réseau et du variateur, à
        # saisir (50 Hz = réseau européen, modifiable). fmin : limite du
        # moteur / variateur, donnée constructeur -- 0 = non renseignée.
        ("freq", "Fréquence de fonctionnement (Hz)", 50.0),
        ("freqnom", "Fréquence nominale, celle de la courbe (Hz)", 50.0),
        ("fmin", "Fréquence minimale admise (Hz, 0 = non renseignée)", 0.0),
        # Puissance électrique = puissance à l'arbre / (moteur x variateur),
        # Crane TP-410 éq. 5-9. Données constructeur : 0 = non renseigné,
        # aucune valeur n'est supposée.
        ("etamot", "Rendement du moteur (-, 0 = non renseigné)", 0.0),
        ("etavar", "Rendement du variateur (-, 0 = non renseigné)", 0.0),
        # Mode débit imposé
        ("flow", "Débit imposé (kg/s, 0 = débit amont)", 1.0),
        ("etais", "Rendement isentropique (-)", 0.7),
        # Story 80-16. NPSH : tous optionnels, tous neutres a 0.
        # npsh_req est une DONNEE CONSTRUCTEUR (le (NPSH)_C a 3 % de chute) :
        # elle entre ici, elle n'est jamais calculee. 0 = non renseignee.
        ("zsuc", "Hauteur aspiration z (m, + en charge)", 0.0),
        ("dhsuc", "Perte a l'aspiration (m)", 0.0),
        ("npshreq", "NPSH requis constructeur (m, 0 = inconnu)", 0.0),
        # 10/11/2026 : COURBE du NPSH requis, en alternative a la valeur
        # unique -- la marge suit alors le point de fonctionnement. Relue
        # entre ses points, jamais extrapolee. Vide = pas de courbe.
        ("xnpsh", "Débits courbe NPSH requis (m³/h, vide = aucune)", ""),
        ("ynpsh", "NPSH requis courbe (m)", ""),
        # Regulation sur niveau (simulation temporelle, 2026-09-24) : titre de
        # la bache pilote ; marche/arret par hysteresis. Niveau de marche <
        # niveau d'arret : pompe de REMPLISSAGE ; l'inverse : pompe de VIDANGE.
        ("ctrl_tank", "Bâche pilote (titre, simulation temporelle)", ""),
        ("ctrl_on", "Niveau de marche (m)", 0.0),
        ("ctrl_off", "Niveau d'arrêt (m)", 0.0),
    ]
    # N'afficher que les champs pertinents selon le mode.
    FIELD_VISIBILITY = {
        "xf": [("mode", "!Débit imposé"), ("mode", "!Puissance constante")],
        "yhmt": [("mode", "!Débit imposé"), ("mode", "!Puissance constante")],
        "yeta": [("mode", "!Débit imposé"), ("mode", "!Puissance constante")],
        "power": ("mode", "Puissance constante"),
        "freq": ("vsd", VSD_ON),
        "freqnom": ("vsd", VSD_ON),
        "fmin": ("vsd", VSD_ON),
        "etamot": ("rendtype", ETA_PUMP),
        "etavar": [("vsd", VSD_ON), ("rendtype", ETA_PUMP)],
        "flow": ("mode", "Débit imposé"),
        "etais": ("mode", "Débit imposé"),
    }
    RESULTS = [
        ("flowop", "Débit de fonctionnement (m³/h)"),
        # Puissance A L'ARBRE (debit x delta_p / rendement) : le libelle disait
        # « hydraulique », ce qui est la puissance SANS le rendement.
        ("q", "Puissance à l'arbre (kW)"),
        ("hmt", "HMT (m)"),
        ("eta", "Rendement (-)"),
        ("pref", "P refoulement (bar)"),
        ("tref", "T° refoulement (°C)"),
        # Story 80-16
        ("npsha", "NPSH disponible (m)"),
        ("npshmarg", "Marge NPSH (m) / etat"),
        ("pelec", "Puissance électrique absorbée (kW)"),
        ("vitesse", "Vitesse / vitesse nominale (%)"),
        ("fopt", "Fréquence conseillée par TAValveOptim (Hz)"),
    ]

    def _at_speed(self, xf, yh, overrides=None):
        """(débits, HMT) de la courbe à la fréquence de fonctionnement, par
        les lois de similitude ; inchangés sans variation de vitesse. Le
        rendement se conserve : ses points suivent les débits transposés."""
        v = dict(overrides or {})
        if str(v.get("vsd", self.get_choice_text("vsd", VSD_OFF))) != VSD_ON:
            return xf, yh
        f = self._num_from(v, "freq", self.get_param_text("freq", 50.0))
        f_nom = self._num_from(v, "freqnom", self.get_param_text("freqnom", 50.0))
        from ThermodynamicCycles.Pump import pump_hydraulics
        t = pump_hydraulics.transpose_speed(f_nom, f, flows=xf, heads=yh)
        return t["flows"], t["heads"]


    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _num_from(overrides, key, fallback):
        try:
            return lire_nombre(overrides.get(key, fallback), fallback, key)
        except (TypeError, ValueError):          # aperçu pendant la frappe
            return lire_nombre(fallback, 0.0, key)

    @staticmethod
    def _list_from(overrides, key, fallback):
        """Aperçu SEULEMENT (frappe en cours) : le calcul lit par `_floats`."""
        raw = overrides.get(key, fallback)
        try:
            return [float(t) for t in str(raw).replace(";", ",").split(",") if t.strip() != ""]
        except (TypeError, ValueError):
            return [float(t) for t in str(fallback).replace(";", ",").split(",") if t.strip() != ""]

    def _floats(self, key, default):
        return lire_liste(self.get_param_text(key, default), self._libelle_champ(key))

    def _curve_arrays(self, overrides=None):
        """(X_F, Y_hmt, Y_eta, x_ref) pour l'aperçu, selon le mode. En « Débit imposé »,
        propose la courbe idéale (eau, aspiration 1 bar pour l'aperçu uniquement)."""
        v = dict(overrides or {})
        mode = str(v.get("mode", self.get_choice_text("mode", "Courbe (3 points)")))
        pdis = self._num_from(v, "pdis", self.get_param_text("pdis", 5.0))
        if mode == "Débit imposé":
            flow = self._num_from(v, "flow", self.get_param_text("flow", 1.0))
            rho = 1000.0  # eau (aperçu seulement ; l'éval utilise le vrai fluide)
            q_star = max(1e-6, flow / rho * 3600.0)       # m³/h
            dp = max(0.0, (pdis - 1.0) * 1e5)             # aspiration supposée 1 bar
            hmt_star = dp / (rho * 9.81)
            eta_bep = self._num_from(v, "etais", self.get_param_text("etais", 0.7))
            H0 = 1.25 * hmt_star
            k = (H0 - hmt_star) / (q_star ** 2) if q_star else 0.0
            xf = [0.5 * q_star, q_star, 1.5 * q_star]
            yh = [H0 - k * q * q for q in xf]
            ye = [eta_bep * (1.0 - ((q - q_star) / q_star) ** 2) for q in xf]
            return xf, yh, ye, q_star
        xf = self._list_from(v, "xf", self.get_param_text("xf", "2, 15, 30"))
        yh = self._list_from(v, "yhmt", self.get_param_text("yhmt", "44, 35, 20"))
        ye = self._list_from(v, "yeta", self.get_param_text("yeta", "0.4, 0.8, 0.6"))
        try:
            xf, yh = self._at_speed(xf, yh, v)
        except Exception:
            pass                           # fréquence en cours de saisie : aperçu nominal
        x_ref = None
        model = getattr(self, "_model", None)
        if model is not None:
            try:
                flow = getattr(model, "F_m3h", None)
                if flow is not None and np.isfinite(float(flow)) and float(flow) > 0.0:
                    x_ref = float(flow)
            except (TypeError, ValueError):
                x_ref = None
        if x_ref is None:
            x_ref = getattr(self, "_backend_operating_flow_m3h", None)
        if x_ref is None:
            x_ref = xf[max(range(len(ye)), key=lambda j: ye[j])] if xf and ye else None
        return xf, yh, ye, x_ref

    def get_config_preview_text(self, overrides=None):
        v = dict(overrides or {})
        mode = str(v.get("mode", self.get_choice_text("mode", "Courbe (3 points)")))
        xf, yh, ye, x_ref = self._curve_arrays(overrides)
        lines = [f"Mode : {mode}"]
        if mode == "Débit imposé":
            lines += [
                "Débit constant imposé (courbe ignorée), pompe supposée sélectionnée.",
                f"Courbe IDÉALE proposée pour ce point (aperçu eau, aspiration 1 bar) :",
            ]
        else:
            lines += ["Courbe caractéristique interpolée (régression polynomiale) :"]
        lines.append(f"  Q (m³/h) : {[round(x, 2) for x in xf]}")
        lines.append(f"  HMT (m)  : {[round(x, 2) for x in yh]}")
        lines.append(f"  η (-)    : {[round(x, 3) for x in ye]}")
        if x_ref is not None:
            lines.append(f"  Point de fonctionnement ≈ {x_ref:.2f} m³/h")
        lines.append("")
        lines.append("Survolez la courbe pour lire les points.")
        return "\n".join(lines)

    def get_config_preview_plot_data(self, overrides=None):
        xf, yh, ye, x_ref = self._curve_arrays(overrides)
        if not xf or len(xf) < 2:
            return None
        deg = max(1, len(xf) - 1)
        xs = np.linspace(0.0, 1.1 * max(xf), 60)
        try:
            ph = np.poly1d(np.polyfit(xf, yh, deg))
            hmt_curve = [(float(x), float(ph(x))) for x in xs]
        except Exception:
            hmt_curve = [(float(a), float(b)) for a, b in zip(xf, yh)]
        try:
            pe = np.poly1d(np.polyfit(xf, ye, deg))
            eta_curve = [(float(x), float(pe(x) * 100.0)) for x in xs]  # % pour la lisibilité
        except Exception:
            eta_curve = [(float(a), float(b * 100.0)) for a, b in zip(xf, ye)]
        operating_marker = None
        if x_ref is not None:
            try:
                if mode := str((overrides or {}).get("mode", self.get_choice_text("mode", "Courbe (3 points)"))):
                    pass
            except Exception:
                pass
            try:
                # Le point de fonctionnement affiché suit la courbe HMT.
                y_ref = None
                if len(xf) >= 2:
                    y_ref = float(np.poly1d(np.polyfit(xf, yh, deg))(float(x_ref)))
                if y_ref is not None and np.isfinite(y_ref):
                    operating_marker = {
                        "x": float(x_ref),
                        "y": float(y_ref),
                        "label": "Point de fonctionnement",
                        "color": "#e74c3c",
                    }
            except Exception:
                operating_marker = None
        markers = [operating_marker] if operating_marker is not None else []
        return {
            "x_ref": x_ref,
            "markers": markers,
            "curves": [
                {"name": "HMT (m)", "color": "#FF6B35", "points": hmt_curve},
                {"name": "Rendement (%)", "color": "#1B9C85", "points": eta_curve},
            ],
            # 10/11/2026 : un graphique PAR grandeur, comme une feuille de
            # courbes constructeur -- HMT, NPSH requis, puissance, rendement --
            # tous sur la meme echelle de debit. `curves` / `markers`
            # ci-dessus restent la forme historique (un seul graphique).
            "x_label": "Q (m³/h)",
            "x_name": "Q (m³/h)",
            "panels": CalcNode_Pump._preview_panels(
                self, overrides, hmt_curve, eta_curve, x_ref, markers),
        }

    #: Masse volumique de l'APERCU de puissance (kg/m3). L'apercu n'a pas de
    #: fluide : il prend la convention des catalogues, rho = 1,0 kg/dm3 (KSB,
    #: livret 1311.45/12-FR, p.4), et le dit dans le titre du graphique. Le
    #: calcul du noeud, lui, emploie le fluide reel.
    PREVIEW_RHO = 1000.0

    def _preview_panels(self, overrides, hmt_curve, eta_curve, x_ref, markers):
        """Graphiques empiles de l'apercu : HMT, NPSH requis, puissance a
        l'arbre et rendement, sur la meme echelle de debit."""
        v = dict(overrides or {})

        def marker_on(points, label):
            """Point de fonctionnement sur une courbe en lignes brisees ;
            None hors de la courbe (jamais d'extrapolation)."""
            if x_ref is None or len(points) < 2:
                return []
            px = [p[0] for p in points]
            if not (min(px) <= float(x_ref) <= max(px)):
                return []
            y = float(np.interp(float(x_ref), px, [p[1] for p in points]))
            if not np.isfinite(y):
                return []
            return [{"x": float(x_ref), "y": y, "label": label, "color": "#e74c3c"}]

        # NPSH requis : les points saisis, relies par des segments -- c'est
        # exactement la lecture qu'en fait le modele (interpolation lineaire).
        x_npsh = CalcNode_Pump._list_from(v, "xnpsh", self.get_param_text("xnpsh", ""))
        y_npsh = CalcNode_Pump._list_from(v, "ynpsh", self.get_param_text("ynpsh", ""))
        npsh_curve = []
        if len(x_npsh) >= 2 and len(x_npsh) == len(y_npsh):
            npsh_curve = sorted(zip(x_npsh, y_npsh))

        # Puissance a l'arbre : rho.g.Q.H / rendement, la ou le rendement de
        # la courbe est exploitable (au-dessus de 5 %).
        power_curve = []
        for (q, h), (_, eta_pct) in zip(hmt_curve, eta_curve):
            if eta_pct > 5.0 and h > 0.0 and q > 0.0:
                power_curve.append((q, CalcNode_Pump.PREVIEW_RHO * 9.81 * q / 3600.0 * h
                                    / (eta_pct / 100.0) / 1000.0))

        return [
            {"title": "HMT (m)", "markers": markers,
             "curves": [{"name": "HMT (m)", "color": "#FF6B35",
                         "points": hmt_curve}]},
            {"title": "NPSH requis (m)",
             "empty_text": "courbe non renseignée",
             "markers": marker_on(npsh_curve, "NPSH requis"),
             "curves": [{"name": "NPSH requis (m)", "color": "#8e44ad",
                         "points": npsh_curve}]},
            {"title": "P à l'arbre (kW)",
             "empty_text": "rendement inexploitable",
             "markers": marker_on(power_curve, "P à l'arbre"),
             "curves": [{"name": "P à l'arbre (kW, ρ = 1000 kg/m³)",
                         "color": "#004E89", "points": power_curve}]},
            {"title": "Rendement (%)",
             "markers": marker_on(eta_curve, "Rendement"),
             "curves": [{"name": "Rendement (%)", "color": "#1B9C85",
                         "points": eta_curve}]},
        ]

    def _publish_emergent_flow_upstream(self, flow_kgs):
        """Publie le debit de fonctionnement de la pompe vers l'amont UI.

        En mode source de pression, le debit est une inconnue emergente du
        reseau. La pompe (courbe ∩ pression reseau) en est la source de verite:
        on le repousse vers le nœud amont pour que sa reevaluation reflète ce
        debit au run suivant (recalc global / callbacks aval->amont)."""
        if flow_kgs is None:
            return
        try:
            flow_kgs = float(flow_kgs)
        except (TypeError, ValueError):
            return
        if not np.isfinite(flow_kgs) or flow_kgs <= 0.0:
            return

        up_node = getattr(self, "_last_upstream_node", None)
        if up_node is None:
            return

        # Le nœud Source lit ce champ en mode "Pression imposee".
        setattr(up_node, "_emergent_flow_kgs", flow_kgs)

        # Synchronisation immediate des caches UI pour les capteurs/resultats.
        v = getattr(up_node, "value", None)
        if isinstance(v, list) and len(v) >= 4:
            up_node.value = [v[0], flow_kgs, v[2], v[3]]

        up_model = getattr(up_node, "_model", None)
        up_outlet = getattr(up_model, "Outlet", None)
        if up_model is not None:
            try:
                up_model.F = flow_kgs
            except Exception:
                pass
        if up_outlet is not None:
            try:
                up_outlet.F = flow_kgs
            except Exception:
                pass

    @property
    def NODAL_ONLY(self):
        """Vrai dans les modes que seul le solveur nodal calcule."""
        return self.choice("mode", "Courbe (3 points)") in NODAL_ONLY_PUMP_MODES

    # ------------------------------------------------------------------ eval
    def complete_backend_display(self, inlet, values):
        """Solveur nodal (VB86) : NPSH disponible et, en « Débit imposé »,
        puissance à l'arbre et rendement, que le nodal ne publie pas. Même
        relation que le moteur historique : NPSH = (p_amont - p_v)/(rho g)
        + z - dH (``pump_hydraulics.npsh_available``), puissance =
        Qv x (p_refoulement - p_amont) / rendement saisi."""
        from CoolProp.CoolProp import PropsSI
        from ThermodynamicCycles.Pump.pump_hydraulics import npsh_available, npsh_margin
        a = make_fluid_port(inlet)
        T = PropsSI('T', 'P', a.P, 'H', a.h, a.fluid)
        rho = PropsSI('D', 'P', a.P, 'H', a.h, a.fluid)
        p_v = PropsSI('P', 'T', T, 'Q', 0, a.fluid)
        out = {}
        npsha = npsh_available(a.P, p_v, rho, self.num("zsuc"), self.num("dhsuc"))
        out["npsha"] = "%.2f" % npsha
        req = self.num("npshreq")
        out["npshmarg"] = ("%.2f" % npsh_margin(npsha, req) if req > 0
                           else "NPSH requis non renseigné")
        if (self.choice("mode", "Courbe (3 points)") == "Débit imposé"
                and values.get("shaft_power") is None
                and values.get("pressure_out") is not None):
            eta = self.num("etais")
            if eta > 0:
                w = a.F / rho * (values["pressure_out"] - a.P) / eta
                out["q"] = "%.3f" % (w / 1000.0)
                out["eta"] = "%.3f" % eta
        return out

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        if self.choice("mode", "Courbe (3 points)") in NODAL_ONLY_PUMP_MODES:
            from PyqtSimulator.nodes.epanet_equipment import nodal_only_message
            raise ValueError(nodal_only_message(
                self, "Pompe, mode « %s »" % self.choice("mode", "")))
        M = Pump.Object()
        Fluid_connect(M.Inlet, a)
        self._net_pressure_used = None
        mode = self.choice("mode", "Courbe (3 points)")
        inlet_pressure_bar = None
        inlet_flow_kgs = None
        if getattr(M.Inlet, "P", None) is not None:
            inlet_pressure_bar = M.Inlet.P / 1e5
        if getattr(M.Inlet, "F", None) is not None:
            inlet_flow_kgs = M.Inlet.F
        logger.info(
            "pump_eval_start node_id=%s mode=%s inlet_pressure_bar=%s inlet_flow_kgs=%s",
            getattr(self, "id", "?"),
            mode,
            "%.5f" % inlet_pressure_bar if inlet_pressure_bar is not None else None,
            "%.6f" % inlet_flow_kgs if inlet_flow_kgs is not None else None,
        )
        if mode == "Débit imposé":
            # Débit constant, bypass courbe (+ courbe idéale proposée par le modèle).
            M.Pdischarge_bar = self.num("pdis")
            # 0 (ou moins) : la pompe prend le debit qui lui ARRIVE. Dans un
            # cycle, le debit est fixe ailleurs (Source, Bouclage, Diviseur) :
            # le ressaisir ici l'ecrasait (Moran Ex. 8.4, pompe en aval d'un
            # soutirage). `IsenEff` suffit a activer le chemin thermodynamique.
            debit = self.num("flow")
            M.F_impose = debit if debit and debit > 0 else None
            M.IsenEff = self.num("etais")
        else:
            # Courbe caractéristique empirique (3 points interpolés).
            xf, yhmt = self._floats("xf", "2, 15, 30"), self._floats("yhmt", "44, 35, 20")
            yeta = self._floats("yeta", "0.4, 0.8, 0.6")
            verifier_courbe("Pompe", débit=xf, HMT=yhmt, rendement=yeta)
            M.X_F, M.Y_hmt = self._at_speed(xf, yhmt)
            M.Y_eta = yeta
            # Propagation ARRIÈRE de pression : si un nœud aval (ex. Sortie) impose
            # une pression réseau, la pompe la VOIT et cale son débit sur sa courbe,
            # au lieu d'imposer sa propre pression de refoulement.
            net_p = self.downstream_imposed_pressure_bar()
            if net_p is not None:
                M.Pdischarge_bar = net_p
                self._net_pressure_used = net_p
            else:
                M.Pdischarge_bar = self.num("pdis")
        M.calculate()
        # 10/11/2026 : aucune intersection entre la courbe et la hauteur
        # demandee -> le debit rendu n'est PAS un point de fonctionnement. Le
        # noeud le refuse (rouge + infobulle) au lieu d'afficher un debit faux.
        if mode != "Débit imposé" and not getattr(M, "operating_point_found", True):
            raise ValueError("Pompe : " + str(M.operating_point_warning))
        # Debit emergent impose par la pompe -> publie vers la source amont UI.
        if mode != "Débit imposé":
            self._publish_emergent_flow_upstream(getattr(M.Inlet, "F", None))
        outlet_pressure_bar = (
            M.Outlet.P / 1e5 if getattr(M.Outlet, "P", None) is not None else None
        )
        outlet_flow_kgs = getattr(M.Outlet, "F", None)
        logger.info(
            "pump_eval_done node_id=%s mode=%s inlet_pressure_bar=%s discharge_target_bar=%s downstream_pressure_bar=%s outlet_pressure_bar=%s outlet_flow_kgs=%s flowop_m3h=%s hmt_m=%s eta=%s",
            getattr(self, "id", "?"),
            mode,
            "%.5f" % inlet_pressure_bar if inlet_pressure_bar is not None else None,
            "%.5f" % self.num("pdis") if self.num("pdis") is not None else None,
            "%.5f" % self._net_pressure_used if self._net_pressure_used is not None else None,
            "%.5f" % outlet_pressure_bar if outlet_pressure_bar is not None else None,
            "%.6f" % outlet_flow_kgs if outlet_flow_kgs is not None else None,
            "%.6f" % (M.F_m3h if M.F_m3h is not None else 0.0),
            "%.6f" % (M.hmt if M.hmt is not None else 0.0),
            "%.6f" % (M.eta if M.eta is not None else 0.0),
        )
        if (
            inlet_pressure_bar is not None
            and outlet_pressure_bar is not None
            and abs(outlet_pressure_bar - inlet_pressure_bar) < 1e-9
        ):
            logger.warning(
                "pump_no_pressure_gain node_id=%s mode=%s reason=%s",
                getattr(self, "id", "?"),
                mode,
                "downstream pressure missing/ignored or target pressure equals inlet pressure",
            )
        # NB : la cohérence du point de fonctionnement en couplage réseau (débit sur
        # la courbe, température de refoulement à P imposée) est du ressort du MODÈLE
        # backend `Pump`, pas du node (aucun calcul thermo ici).
        # Hors de l'intervalle des points fournis, le polynome EXTRAPOLE : le
        # debit affiche le dit (le modele le signalait, le noeud le taisait).
        hors_courbe = (mode != "Débit imposé"
                       and bool(getattr(M, "extrapolated", False)))
        self.show_result("flowop", "%.3f%s" % (
            M.F_m3h if M.F_m3h is not None else 0.0,
            " (hors courbe, extrapolé)" if hors_courbe else ""))
        self.show_result("q", "%.3f" % ((M.Q_pump or 0.0) / 1000.0))
        # Puissance électrique absorbée (même règle que le solveur nodal).
        if self.choice("rendtype", ETA_PUMP) == ETA_GROUP:
            self.show_result("q", "- (rendement du groupe : voir la puissance électrique)")
            self.show_result("pelec", "%.3f" % ((M.Q_pump or 0.0) / 1000.0))
        else:
            motor = self.num("etamot", 0.0)
            drive = self.num("etavar", 0.0) if self.choice("vsd", VSD_OFF) == VSD_ON else 1.0
            if motor and motor > 0.0 and drive and drive > 0.0:
                from ThermodynamicCycles.Pump import pump_hydraulics
                self.show_result("pelec", "%.3f" % (pump_hydraulics.electrical_power(
                    M.Q_pump or 0.0, motor, drive) / 1000.0))
            else:
                self.show_result("pelec", "- (rendement moteur ou variateur non renseigné)")
        self.show_result("hmt", "%.2f" % (M.hmt if M.hmt is not None else 0.0))
        self.show_result("eta", "%.3f" % (M.eta if M.eta is not None else 0.0))
        if getattr(M, "eta_warning", None):
            for cle in ("eta", "q", "pelec"):
                self.show_result(cle, "- (hors courbe : rendement lu impossible)")
        pref = M.Outlet.P / 1e5 if M.Outlet.P is not None else 0.0
        self.show_result("pref", "%.3f%s" % (pref, " (réseau)" if self._net_pressure_used is not None else ""))
        tref = (M.To - 273.15) if getattr(M, "To", None) else M.Ti_degC
        self.show_result("tref", "%.2f" % (tref if tref is not None else 0.0))

        # Story 80-16 : NPSH disponible et marge. Le NPSH requis est une
        # DONNEE CONSTRUCTEUR ; a 0 il est reput inconnu et seule la valeur
        # disponible est affichee. Le calcul du NPSH ne doit jamais empecher
        # le noeud de rendre son resultat hydraulique.
        try:
            M.z_suction = self.num("zsuc")
            M.dh_suction = self.num("dhsuc")
            npsh_req = self.num("npshreq")
            M.npsh_required = npsh_req if npsh_req > 0 else None
            # Courbe NPSH requis(Q) : deux listes, comme la courbe HMT.
            illisible = None
            try:
                x_npsh, y_npsh = self._floats("xnpsh", ""), self._floats("ynpsh", "")
            except SaisieIllisible as exc:
                x_npsh, y_npsh, illisible = [], [], str(exc)
            courbe = bool(x_npsh or y_npsh)
            if courbe:
                M.X_npsh, M.Y_npsh = x_npsh, y_npsh
            try:
                M.compute_npsh()
            except ValueError:
                # Courbe mal formee, ou courbe ET valeur unique renseignees :
                # le NPSH disponible, deja calcule, reste affiche.
                if not courbe or M.npsh_available is None:
                    raise
                self.show_result("npsha", "%.2f" % M.npsh_available)
                self.show_result(
                    "npshmarg",
                    "valeur unique ET courbe : n'en garder qu'une"
                    if M.npsh_required is not None
                    else "courbe NPSH requis invalide")
            else:
                self.show_result("npsha", "%.2f" % M.npsh_available)
                if M.npsh_margin is None:
                    self.show_result(
                        "npshmarg",
                        "hors courbe NPSH requis" if courbe
                        else "NPSH requis non renseigné")
                elif courbe:
                    self.show_result(
                        "npshmarg", "%.2f (%s) ; requis %.2f m" % (
                            M.npsh_margin, M.cavitation_state,
                            M.npsh_required_used))
                else:
                    self.show_result(
                        "npshmarg",
                        "%.2f (%s)" % (M.npsh_margin, M.cavitation_state))
            if illisible:
                self.show_result("npshmarg", "courbe NPSH requis invalide : " + illisible)
        except Exception:
            self.show_result("npsha", "-")
            self.show_result("npshmarg", "-")
        self.df = M.df            # expose le DataFrame complet du modèle
        self._model = M           # modèle persistant (câblage réseau : ports réels)
        self.value = fluid_out(M.Outlet)
        return self.value

    def evalImplementation(self):
        """Version specialisee pour garder la reference du nœud amont.

        Permet a la pompe de renvoyer le debit emergent vers la Source UI quand
        la pression est imposee par l'aval."""
        node0, out_idx0 = self.getInputWithSocketIndex(0)
        node1, out_idx1 = self.getInputWithSocketIndex(1)

        if node0 is None:
            self.markInvalid()
            self.markDescendantsDirty()
            self.grNode.setToolTip("Connect all inputs")
            return None

        self._last_upstream_node = node0
        try:
            if node1 is not None:
                val = self.evalOperation(node0.eval(out_idx0), node1.eval(out_idx1))
            else:
                inlet_val = node0.eval(out_idx0)
                val = self.evalOperation(inlet_val, inlet_val)

            self.value = val
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            self.markDescendantsDirty()
            self.evalChildren()
            return val
        finally:
            self._last_upstream_node = None


