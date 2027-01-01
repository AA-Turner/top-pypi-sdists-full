# -*- coding: utf-8 -*-
"""Nœud « TAValveOptim » : réglage CONSEILLÉ des vannes d'équilibrage TA
(12/11/2026).

Frontend de ``ThermodynamicCycles.Hydraulic.TAValveOptim`` (classe backend
`TAValveOptim`). Comme l'analyse exergétique, ce nœud est AUTONOME, sans port :
il n'appartient pas au réseau, il l'observe. Posé dans une scène hydraulique,
il est évalué après chaque « Simuler » résolu par le solveur nodal.

Il agit sur les SEULES vannes TA de la scène :

* celles qui portent un « Débit visé » > 0 sont les vannes de circuit ;
* celle dont le « Rôle dans TAValveOptim » est « Vanne principale » (une au
  plus) reprend l'excès de pression.

⚠️ IL CONSEILLE, IL NE RÈGLE PAS. Le champ « Ouverture (tours) » des vannes
n'est jamais modifié : le réglage conseillé s'affiche sur chaque vanne
(« Réglage conseillé par TAValveOptim ») et dans ce nœud ; l'appliquer est la
décision de l'utilisateur. L'optimiseur fait ses simulations sur un réseau
construit pour lui, pas sur la scène.

Optimum : R. Petitjean, *Balancing of Distribution Systems*, TA Hydronics
Manual n°2, 2000, p.13 et §5.3 p.19 — voir la docstring du module backend.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_TA_VALVE_OPTIM
from PyqtSimulator.nodes.esm_node_helpers import CalcNode

from ThermodynamicCycles.Hydraulic import TAValveOptim

ACTIVE, SUSPENDED = "À chaque simulation", "Suspendu"
#: Critère quand un circuit manque de pression (voir le module backend).
PROPORTIONAL = "Même rapport de débit pour tous (réglage référencé)"
LEAST_SQUARES = "Moindres carrés (le manque reste au circuit défavorisé)"
CRITERIA = {PROPORTIONAL: "proportional", LEAST_SQUARES: "least_squares"}
#: Cible de l'optimisation : hydraulique (défaut) ou thermique (option).
TARGET_FLOW = "Débits visés (optimisation hydraulique)"
TARGET_DELTA_T = "ΔT visés des usages (optimisation thermique)"
TARGETS = {TARGET_FLOW: "flow", TARGET_DELTA_T: "delta_t"}


def _fleche(avant, apres, fmt="%.2f"):
    def f(x):
        return "-" if x is None else fmt % x
    return "%s → %s" % (f(avant), f(apres))


@register_node(OP_NODE_TA_VALVE_OPTIM)
class CalcNode_TAValveOptim(CalcNode):
    icon = "icons/hyd_ta_valve_optim.svg"
    op_code = OP_NODE_TA_VALVE_OPTIM
    op_title = "TAValveOptim (réglage des vannes TA)"
    content_label_objname = "calc_node_ta_valve_optim"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 800
    #: Évalué par la fenêtre APRÈS le calcul de la scène (il la lit) : par le
    #: moteur historique (où il dit qu'il lui faut le solveur nodal) et par le
    #: solveur nodal, une fois le résultat appliqué.
    OBSERVER_EVAL = True
    NODAL_OBSERVER_EVAL = True

    CHOICES = [
        ("actif", "Calcul", [ACTIVE, SUSPENDED], ACTIVE),
        ("cible", "Cible des vannes", [TARGET_FLOW, TARGET_DELTA_T], TARGET_FLOW),
        # Fridmann 1999 (BE 9 200, p.19) : réglage référencé, même rapport de
        # débit, colonne défavorisée grande ouverte.
        ("critere", "Si un circuit manque de pression",
         [PROPORTIONAL, LEAST_SQUARES], PROPORTIONAL),
    ]
    FIELDS = [
        ("tol", "Tolérance sur le débit visé (%)", 1.0),
        # Choix de conception de l'utilisateur, pas une valeur d'ouvrage
        # (TAValveOptim.DEFAULT_DESIGN_VELOCITY).
        ("vdef", "Vitesse visée d'une vanne sans débit visé (m/s ; 0 = vanne ignorée)",
         TAValveOptim.DEFAULT_DESIGN_VELOCITY),
        # Cible thermique : ΔT commun des vannes qui n'en portent pas. Choix
        # de conception de l'utilisateur (TAValveOptim.DEFAULT_DESIGN_DELTA_T).
        ("dtdef", "ΔT visé d'une vanne sans ΔT visé, en cible thermique "
                  "(K ; 0 = vanne ignorée)", TAValveOptim.DEFAULT_DESIGN_DELTA_T),
        ("step", "Pas de réglage du volant (tours ; 0 = sans arrondi)", 0.1),
        # 3 kPa : perte minimale pour mesurer un débit sur la vanne
        # (Petitjean 2000, §5.3 p.19 -- TAValveOptim.DP_MIN_MEASURE_PA).
        ("dpmin", "Perte minimale d'une vanne de circuit (kPa)",
         TAValveOptim.DP_MIN_MEASURE_PA / 1e3),
    ]
    RESULTS = [
        ("nb", "Vannes de circuit / vanne principale"),
        ("methode", "Méthode"),
        ("thermique", "Cible thermique : passes / ΔT max visé → obtenu (K)"),
        ("ecart", "Écart max au débit visé : actuel → conseillé (%)"),
        ("rho", "Masse volumique de conversion des m³/h (kg/m³)"),
        ("rd", "Rapport de débit moyen : actuel → conseillé"),
        ("vit", "Vitesse dans les circuits : visée → obtenue (m/s, min à max)"),
        ("disp", "Dispersion des rapports de débit : actuel → conseillé (± %)"),
        ("index", "Circuit le plus défavorisé"),
        ("exces", "Pression en trop révélée (bar)"),
        ("dpv", "Σ pertes des vannes de circuit : actuel → conseillé (bar)"),
        ("pdiss", "Puissance dissipée dans les vannes : actuel → conseillé (kW)"),
        ("freq", "Fréquence des pompes à variation de vitesse : actuelle → conseillée (Hz)"),
        ("ppompe", "Puissance des pompes : actuel → conseillé (kW)"),
        ("gain", "Gisement de pompage (kW hydrauliques)"),
        ("reglages", "Réglages conseillés (tours actuels → conseillés)"),
    ]

    # ------------------------------------------------------------------
    def report(self):
        """Rapport de `TAValveOptim` pour la scène courante (lève si la scène
        n'est pas un réseau que le solveur nodal traduit, ou si aucune vanne
        TA n'a de débit visé). Ne modifie ni la scène ni ses réglages."""
        import contextlib
        import io
        from energysystemmodels.adapters.legacy_pyqt import legacy_scene_to_model
        from energysystemmodels.adapters.nodal_network import ta_valve_optim

        step = self.num("step", 0.1)
        with contextlib.redirect_stdout(io.StringIO()):
            from PyqtSimulator.nodes.signal_bus import apply_nodal_signal_inputs
            model = legacy_scene_to_model(
                apply_nodal_signal_inputs(self.scene, self.scene.serialize())).model
            return ta_valve_optim(model, tolerance=self.num("tol", 1.0) / 100.0,
                                  turn_step=step if step > 0 else None,
                                  dp_min=self.num("dpmin", 3.0) * 1e3,
                                  criterion=CRITERIA.get(
                                      self.choice("critere", PROPORTIONAL), "proportional"),
                                  target=TARGETS.get(
                                      self.choice("cible", TARGET_FLOW), "flow"),
                                  default_velocity=max(0.0, self.num("vdef", 1.0)),
                                  default_delta_t=max(0.0, self.num("dtdef", TAValveOptim.DEFAULT_DESIGN_DELTA_T)))

    @staticmethod
    def _turns(v, step):
        return ("%.1f" if step else "%.3f") % v["turns"]

    def _show_on_valves(self, report, step):
        by_id = {str(n.id): n for n in self.scene.nodes}
        for cid, v in report["valves"].items():
            node = by_id.get(cid)
            if node is None:
                continue
            texte = self._turns(v, step)
            if v.get("limit"):
                texte += " (%s)" % v["limit"]
            elif v.get("fully_open"):
                texte += " (grande ouverte)"
            if v.get("index"):
                texte += " — circuit défavorisé"
            node.show_result("topt", texte)
            node.show_result("ecart", "%+.1f → %+.1f" % (
                100.0 * v["current_error"], 100.0 * v["error"]))
            # Le conseil se lit AUSSI au survol de la vanne, la ou l'on va
            # tourner le volant : pas besoin de recouper avec le tableau.
            node.grNode.setToolTip(
                "TAValveOptim (conseil, rien n'est modifié)\n"
                "Ouverture : %.2f → %s tours\n"
                "Débit : %.1f → %.1f m3/h (visé %.1f : %s)\n"
                "Débit massique : %.2f → %.2f kg/s  (m3/h à %.0f kg/m3, masse volumique "
                "du réseau ; un capteur convertit à la température locale)\n"
                "Écart au débit visé : %+.1f → %+.1f %%\n"
                "Circuit : %s" % (
                    v["current_turns"], texte, v["current_flow_m3h"], v["flow_m3h"],
                    v["target_m3h"], v["target_source"], v["current_flow"], v["flow"],
                    report["rho"], 100.0 * v["current_error"],
                    100.0 * v["error"], " → ".join(v.get("circuit") or [v["title"]])))
        principale = report.get("partner")
        if principale is not None and principale.get("key") in by_id:
            texte = self._turns(principale, step)
            if principale.get("limit"):
                texte += " (%s)" % principale["limit"]
            elif principale.get("fully_open"):
                texte += " (grande ouverte : pas d'excès)"
            node = by_id[principale["key"]]
            node.show_result("topt", texte)
            node.show_result("ecart", "vanne principale : %.2f bar repris" % (
                (report.get("excess_head_Pa") or 0.0) / 1e5))

    def _table(self, report, step):
        """Résultats du dialogue (onglet résultats) : la synthèse du nœud puis
        une ligne par vanne. Une colonne, l'index porte les noms -- la forme
        des `df` des modèles ESM, que le dialogue affiche « nom  valeur »."""
        import pandas as pd
        noms, valeurs = [], []
        for cle, label in self.RESULTS:
            if cle != "reglages":
                noms.append(label)
                valeurs.append(self.get_result_text(cle))
        for v in report["valves"].values():
            note = v.get("limit") or ("grande ouverte" if v.get("fully_open") else "")
            if v.get("index"):
                note = (note + " ; " if note else "") + "circuit défavorisé"
            noms.append(v["title"])
            circuit = [t for t in (v.get("circuit") or []) if t != v["title"]]
            valeurs.append(("circuit %s | " % " → ".join(circuit) if circuit else "") + 
                "tours %.2f → %s | débit %.1f → %.1f m3/h = %.2f → %.2f kg/s (visé %.1f m3/h : %s) "
                "| écart %+.1f → %+.1f %% "
                "| perte %.1f kPa%s" % (
                    v["current_turns"], self._turns(v, step), v["current_flow_m3h"],
                    v["flow_m3h"], v["current_flow"], v["flow"], v["target_m3h"],
                    v["target_source"], 100.0 * v["current_error"],
                    100.0 * v["error"], v["dp_Pa"] / 1e3, " | " + note if note else ""))
            valeurs[-1] += " | vitesse %.2f → %.2f m/s (visée %.2f, Ø %.0f mm)" % (
                v["current_velocity"], v["velocity"], v["target_velocity"],
                v["diameter_m"] * 1000.0)
            if v.get("delta_t_target") is not None:
                valeurs[-1] += " | %s : ΔT %.2f → %.2f K (visé %.2f), sortie %.2f °C" % (
                    v["load_title"], v["current_delta_t"], v["delta_t"],
                    v["delta_t_target"], v["temperature_out"] - 273.15)
        principale = report.get("partner")
        if principale is not None:
            noms.append("%s (principale)" % principale["title"])
            valeurs.append("tours %.2f → %s | débit %.1f m3/h | perte %.1f kPa%s" % (
                principale["current_turns"], self._turns(principale, step),
                principale["flow_m3h"], principale["dp_Pa"] / 1e3,
                " | " + principale["limit"] if principale.get("limit") else ""))
        return pd.DataFrame({"TAValveOptim": valeurs}, index=noms)

    def _clear(self, texte="-"):
        for cle, _label in self.RESULTS:
            self.show_result(cle, texte if cle == "methode" else "-")

    def evalImplementation(self):
        self.value = None
        # `_model` reste None : le dialogue du nœud y cherche un modèle à
        # ports (vars(model)) -- y ranger le rapport (un dict) le faisait
        # lever à l'ouverture, et aucun résultat ne s'affichait.
        self._model = None
        self.report_data = None
        self.df = None
        if self.choice("actif", ACTIVE) == SUSPENDED:
            self._clear("suspendu")
            self.markInvalid(False)
            self.markDirty(False)
            self.grNode.setToolTip("TAValveOptim suspendu (choix « Calcul »).")
            return None
        try:
            report = self.report()
        except Exception as exc:
            self._clear("non calculé")
            self.markInvalid(True)
            self.markDirty(False)
            self.grNode.setToolTip(
                "%s\nL'optimiseur demande un réseau hydraulique que le solveur nodal "
                "traduit et au moins une vanne TA." % (
                    exc if str(exc).startswith("TAValveOptim") else "TAValveOptim : %s" % exc))
            return None

        step = self.num("step", 0.1) > 0
        self.report_data = report
        self._show_on_valves(report, step)
        valves, principale = report["valves"], report.get("partner")
        e0, e1 = report["energy"]["current"], report["energy"]["recommended"]

        def kw(x):
            return None if x is None else x / 1e3

        self.show_result("nb", "%d / %s" % (
            len(valves), "aucune" if principale is None else principale["title"]))
        self.show_result("methode", {
            "direct": "calcul direct (réglage exact)",
            "least_squares": "moindres carrés bornés (débits non tous atteignables)",
            "proportional": "même rapport de débit %.3f (pression insuffisante)"
                            % (report.get("flow_ratio") or 0.0),
        }[report["method"]])
        self.show_result("disp", _fleche(100.0 * report["current_flow_ratio_spread"],
                                         100.0 * report["flow_ratio_spread"], "%.1f"))
        def plage(cle):
            x = [v[cle] for v in valves.values()]
            return ("%.2f" % x[0] if max(x) - min(x) < 0.005
                    else "%.2f à %.2f" % (min(x), max(x)))
        self.show_result("vit", "%s → %s" % (plage("target_velocity"), plage("velocity")))
        self.show_result("rho", "%.1f (celle du réseau ; un capteur convertit à la "
                                "température locale)" % report["rho"])
        self.show_result("rd", _fleche(report["current_mean_flow_ratio"],
                                       report["mean_flow_ratio"], "%.3f"))
        self.show_result("ecart", "%.1f → %.1f" % (
            100.0 * report["current_max_error"], 100.0 * report["max_error"]))
        thermique = report.get("thermal")
        if thermique is None:
            self.show_result("thermique", "-")
        else:
            pire = max(valves.values(),
                       key=lambda v: abs(v["delta_t"] - v["delta_t_target"]))
            self.show_result("thermique", "%d %s / %.2f → %.2f" % (
                thermique["iterations"],
                "passes" if thermique["converged"] else "passes, NON convergé",
                pire["delta_t_target"], pire["delta_t"]))
        index = report.get("index")
        self.show_result("index", "-" if index is None else valves[index]["title"])
        exces = report.get("excess_head_Pa")
        self.show_result("exces", "-" if exces is None else "%.3f" % (exces / 1e5))
        self.show_result("dpv", _fleche(e0["valve_dp_Pa"] / 1e5, e1["valve_dp_Pa"] / 1e5))
        self.show_result("pdiss", _fleche(kw(e0["valve_loss_W"]), kw(e1["valve_loss_W"])))
        # ce qu'on sait de mieux : électrique absorbée, sinon à l'arbre, sinon
        # hydraulique -- et le libellé le dit
        cle, nature = "pump_hydraulic_W", "hydraulique"
        for k, nom in (("pump_electrical_W", "électrique absorbée"),
                       ("pump_shaft_W", "à l'arbre")):
            if e0.get(k) is not None and e1.get(k) is not None:
                cle, nature = k, nom
                break
        arbre = cle != "pump_hydraulic_W"
        self.show_result("ppompe", "%s (%s)" % (_fleche(kw(e0[cle]), kw(e1[cle])), nature))
        vitesse = report.get("speed")
        by_id = {str(n.id): n for n in self.scene.nodes}
        if vitesse is None:
            self.show_result("freq", "- (aucune pompe en marche n'a la variation de "
                                     "vitesse activée)")
        else:
            textes = []
            for cid, p in vitesse["pumps"].items():
                textes.append("%s : %.1f → %.1f%s" % (
                    p["title"], p["current_frequency"], p["frequency"],
                    " (%s)" % p["limit"] if p.get("limit") and not vitesse["limit"] else ""))
                if cid in by_id:
                    by_id[cid].show_result("fopt", "%.1f%s" % (
                        p["frequency"], " (%s)" % p["limit"] if p.get("limit") else ""))
            note = [vitesse["limit"]] if vitesse["limit"] else []
            if arbre and e0[cle] > 0.0:
                note.append("puissance %s %+.1f %%" % (
                    nature, 100.0 * (e1[cle] / e0[cle] - 1.0)))
            self.show_result("freq", " | ".join(textes)
                             + (" (%s)" % " ; ".join(note) if note else ""))
        gain = report.get("recoverable_power_W")
        self.show_result("gain", "-" if gain is None else "%.2f" % (gain / 1e3))
        lignes = ["%s : %.2f → %s" % (v["title"], v["current_turns"], self._turns(v, step))
                  for v in valves.values()]
        if principale is not None:
            lignes.append("%s (principale) : %.2f → %s" % (
                principale["title"], principale["current_turns"],
                self._turns(principale, step)))
        self.show_result("reglages", " | ".join(lignes))
        self.df = self._table(report, step)

        self.markInvalid(False)
        self.markDirty(False)
        self.grNode.setToolTip(
            "Conseil seulement : aucun réglage n'a été modifié.\n"
            + ("Tous les circuits sont dans la tolérance avec le réglage conseillé."
               if report["balanced"] else
               "Tous les circuits ne peuvent pas être équilibrés : voir chaque vanne.")
            + ("\nRapport de débit moyen hors de 0,9 à 1,10 : c'est la pompe (ou "
               "l'organe de tête) qu'il faut ajuster."
               if report.get("pump_adjustment_advised") else "")
            + ("\nPompes à variation de vitesse : une fréquence conseillée par pompe "
               "(%s), puis vannes réglées à ces fréquences (similitude : débit ~ f, "
               "HMT ~ f², puissance ~ f³)%s%s."
               % ("moindre puissance de pompage qui tient les débits visés"
                  if report["speed"]["method"] == "per_pump" else
                  "la plus basse qui tient les débits visés",
                  "" if report["speed"].get("floor_declared") else
                  " ; fréquence minimale non saisie sur toutes les pompes",
                  " ; rendement inconnu en un point : puissance hydraulique comptée"
                  if report["speed"].get("power_objective_mixed") else "")
               + ("\nPuissance électrique : rendements moteur et variateur constants "
                  "(leur baisse à charge réduite n'est pas modélisée) — le gain "
                  "affiché est un majorant." if cle == "pump_electrical_W" else
                  "\nGain électrique non chiffré : renseigner le rendement du moteur "
                  "et du variateur sur chaque pompe (ou déclarer la courbe de "
                  "rendement comme celle du groupe).")
               if report.get("speed") is not None else "")
            + ("\nCible thermique : réglage STATIQUE, le ΔT n'est tenu qu'au "
               "fonctionnement décrit (besoin des usages, température de départ)."
               if report.get("thermal") is not None else "")
            + "\nOptimum : %s" % report["citation"]
            + ("\nCritère : %s" % report["criterion_citation"]
               if report.get("criterion_citation") else ""))
        return None
