# -*- coding: utf-8 -*-
"""Nœud « Appoint électrique : dispatch (France) » (op 986, autonome).

**France uniquement** : TURPE (CRE), accise française, prix spot France et
réserves aFRR de RTE. Le nœud ne s'applique pas à un autre pays.

Frontend de ``Facture.HybridHeatDispatch.Object`` : une chaudière électrique (ou
une PAC) en appoint d'une chaufferie gaz, pilotée par le prix spot et les
réserves de RTE, avec le choix de la puissance souscrite par plage TURPE.

Le nœud **réutilise** les nœuds de la scène, reliés par une arête de signal (ou,
à défaut, le seul nœud de ce type présent dans la scène) :

* « Séries chronologiques » (980) : la courbe de charge thermique utile, le prix
  spot et, facultatif, les prix de capacité aFRR hausse / baisse (colonnes
  désignées par leur nom dans les champs) ;
* « Prix spot France (prévision) » (717), facultatif et seulement s'il est RELIÉ :
  son prix horaire remplace la colonne de prix spot du fichier, aux mêmes dates ;
* « Chaudière électrique » (511) : P_max, rendement, P_min, temps de réponse ;
* « Chaudière GN » (510), facultatif : son rendement PCS calculé ; sinon le champ ;
* « Facture d'énergie » (982) en **ATRD/ATRT (gaz, France)**, facultatif : son coût
  marginal HTVA (molécule + terme proportionnel ATRD + accise de la période
  facturée) remplace le champ « Gaz marginal ».

Les plages TURPE de chaque pas viennent des heures du **contrat** (champs
« mois d'hiver », « heures creuses », « pointe ») : elles sont fixées par le
gestionnaire de réseau pour le point de livraison. En HTA, seul le dimanche est
entièrement en heures creuses et la pointe va du lundi au samedi (CRE 2025-78,
p. 117 et 152) : c'est le défaut. « Oui » applique la règle HTB (samedi et
dimanche), défaut du nœud avant décembre 2026 ; une scène enregistrée garde son choix.
Les autres valeurs par défaut viennent du **cas du handbook** (§2.4.2 : HTA LU_pf,
gaz 63,37 €/MWh PCS, η 82,43 %, 250 kW souscrits) : données de scénario à
remplacer. Accise : tarif normal du 01/08/2026 au 31/01/2027
(``Facture.TURPE.ACCISE_TARIFS_NORMAUX``), avec la grille TURPE de la même période.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_HYBRID_HEAT_DISPATCH, OP_NODE_TIME_SERIES, OP_NODE_ELECTRIC_BOILER,
    OP_NODE_NG_BOILER, OP_NODE_ENERGY_BILL, OP_NODE_SPOT_PRICE_FR)
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from Facture.HybridHeatDispatch import Object as HybridHeatDispatch, PERIODS, classify_periods

WEEKEND_DIMANCHE = "Dimanche seul (HTA)"


def _ints(text):
    return [int(float(x)) for x in str(text).replace(";", ",").split(",") if x.strip()]


@register_node(OP_NODE_HYBRID_HEAT_DISPATCH)
class CalcNode_HybridHeatDispatch(CalcNode):
    MODEL_DEPENDENCIES = ['Facture/HybridHeatDispatch.py', 'Facture/TURPE.py',
                          'Facture/EnergyBill.py']
    icon = "icons/hybrid_heat_dispatch.svg"
    op_code = OP_NODE_HYBRID_HEAT_DISPATCH
    op_title = "Appoint électrique : dispatch (France)"
    content_label_objname = "calc_node_hybrid_heat_dispatch"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 700
    WIDTH = 300
    CHOICES = [
        ("weekend", "Week-end en heures creuses (contrat)",
         ["Oui", "Non", WEEKEND_DIMANCHE], WEEKEND_DIMANCHE),
    ]
    FIELDS = [
        ("col_load", "Série : charge thermique utile (kW)", "Charge thermique (kW)"),
        ("col_spot", "Série : prix spot (€/MWh)", "Spot (€/MWh)"),
        ("col_up", "Série : capacité aFRR RTE hausse (€/MW/h ; vide = sans)", ""),
        ("col_down", "Série : capacité aFRR RTE baisse (€/MW/h ; vide = sans)", ""),
        ("treserve", "Temps de réponse exigé par la réserve RTE (s)", 300.0),
        ("gas", "Gaz marginal (€/MWh PCS : molécule + ATRD var. + accise)", 63.37),
        ("eta_gas", "Rendement PCS chaudière gaz (-, si pas de nœud 510)", 0.8243),
        ("co2price", "Prix du CO2 payé (€/t ; 0 = hors EU ETS)", 0.0),
        ("co2gas", "Facteur CO2 du gaz (t/MWh PCS ; 0 = non calculé)", 0.0),
        ("co2elec", "Facteur CO2 de l'électricité (t/MWh ; 0 = non calculé)", 0.0),
        ("excise", "Accise électricité (€/MWh)", 26.35),
        ("domaine", "Domaine de tension TURPE", "HTA"),
        ("version", "Version d'utilisation TURPE", "LU_pf"),
        ("tdate", "Date de la grille TURPE (AAAA-MM-JJ)", "2026-08-01"),
        ("ps_P", "PS actuelle pointe (kW)", 250.0),
        ("ps_HPH", "PS actuelle HPH (kW)", 250.0),
        ("ps_HCH", "PS actuelle HCH (kW)", 250.0),
        ("ps_HPE", "PS actuelle HPE (kW)", 250.0),
        ("ps_HCE", "PS actuelle HCE (kW)", 250.0),
        ("winter", "Mois d'hiver (contrat)", "11,12,1,2,3"),
        ("hc", "Heures creuses (contrat, 0-23)", "22,23,0,1,2,3,4,5"),
        ("hc_ete", "Heures creuses d'été (contrat ; vide = comme l'hiver)", ""),
        ("pmonths", "Mois de pointe (contrat ; vide = sans)", "12,1,2"),
        ("phours", "Heures de pointe (contrat)", "9,10,18,19"),
        ("connect", "Coût de raccordement + poste (€ ; 0 = sans)", 0.0),
    ]
    RESULTS = [
        ("gasmarg", "Gaz marginal retenu (€/MWh PCS)"),
        ("spotsrc", "Prix spot retenu"),
        ("option", "PS souscrite pour l'appoint"),
        ("breakeven", "Spot d'équilibre moyen (€/MWh)"),
        ("share", "Part électrique (%)"),
        ("mwh", "MWh basculés"),
        ("savings", "Économie d'énergie (€)"),
        ("afrr", "Revenus aFRR RTE, France (€)"),
        ("ps", "Surcoût de PS (€)"),
        ("net", "Gain net (€/an)"),
        ("co2", "CO2 évité (t)"),
        ("payback", "Temps de retour (ans)"),
    ]
    SIGNAL_LABELS = {
        "spot_breakeven_EUR_MWh": "Spot d'équilibre moyen (€/MWh)",
        "elec_share_pct": "Part électrique (%)",
        "MWh_switched": "MWh utiles basculés",
        "savings_EUR": "Économie d'énergie (€)",
        "CO2_avoided_t": "CO2 évité (t)",
        "afrr_up_MW_mean": "aFRR RTE hausse offerte, moyenne (MW, France)",
        "afrr_down_MW_mean": "aFRR RTE baisse offerte, moyenne (MW, France)",
        "afrr_revenue_EUR": "Revenus de capacité aFRR RTE (€, France)",
        "subscribed_power_cost_EUR": "Surcoût de part puissance (€)",
        "net_gain_EUR": "Gain net sur la période (€)",
        "net_gain_EUR_per_year": "Gain net (€/an)",
        "payback_years": "Temps de retour (ans)",
        "hours_running": "Heures de marche de l'appoint (h)",
        "gas_useful_EUR_MWh": "Coût du MWh utile au gaz (€/MWh)",
        "gas_marginal_EUR_MWh_PCS": "Gaz marginal retenu (€/MWh PCS)",
    }

    # -- nœuds de la scène ----------------------------------------------------
    def _linked(self, op_code):
        """Nœuds d'un type reliés par une arête de signal ; à défaut, ceux de la scène."""
        scene = getattr(self, "scene", None)
        linked = []
        for e in getattr(scene, "edges", []) or []:
            ss, es = getattr(e, "start_socket", None), getattr(e, "end_socket", None)
            if ss is None or es is None:
                continue
            ends = {ss.node, es.node}
            if self in ends:
                other = (ends - {self}) or {self}
                n = other.pop()
                if getattr(n, "op_code", None) == op_code and n not in linked:
                    linked.append(n)
        if linked:
            return linked
        return [n for n in getattr(scene, "nodes", []) or [] if getattr(n, "op_code", None) == op_code]

    def _one(self, op_code, what, required=True):
        nodes = self._linked(op_code)
        if len(nodes) > 1:
            raise ValueError("Plusieurs nœuds « %s » : relier le bon à ce nœud par une arête "
                             "de signal." % what)
        if not nodes:
            if required:
                raise ValueError("Aucun nœud « %s » dans la scène." % what)
            return None
        return nodes[0]

    @staticmethod
    def _column(frame, name, what):
        if name in frame.columns:
            return frame[name]
        cand = [c for c in frame.columns if str(c).split("|")[0] == name]
        if len(cand) == 1:
            return frame[cand[0]]
        raise ValueError("Série « %s » (%s) absente du nœud Séries chronologiques ; "
                         "disponibles : %s." % (name, what, ", ".join(map(str, frame.columns))))

    def _gas_bill_model(self):
        """Facture gaz France (nœud 982, famille ATRD/ATRT) qui fixe le gaz marginal.

        Retenue si elle est reliée à ce nœud par une arête de signal ou, à
        défaut, si c'est la seule facture **gaz France** de la scène (une
        facture d'électricité voisine est ignorée). Une facture reliée d'une
        autre famille, ou pas encore calculée, est refusée : le champ « Gaz
        marginal » n'est pas repris en silence à sa place. Sans facture gaz,
        le champ s'applique.
        """
        from PyqtSimulator.nodes.signal_bus import node_model
        from PyqtSimulator.nodes.energy_bill import FAMILLE_ATR
        scene = getattr(self, "scene", None)
        linked = []
        for e in getattr(scene, "edges", []) or []:
            ss, es = getattr(e, "start_socket", None), getattr(e, "end_socket", None)
            if ss is None or es is None or self not in (ss.node, es.node):
                continue
            n = es.node if ss.node is self else ss.node
            if getattr(n, "op_code", None) == OP_NODE_ENERGY_BILL and n not in linked:
                linked.append(n)
        if linked:
            autres = [n for n in linked if n.choice("family", "") != FAMILLE_ATR]
            if autres:
                raise ValueError("Facture reliée qui n'est pas une facture gaz France "
                                 "(ATRD/ATRT) : le gaz marginal ne peut pas en être tiré.")
            nodes = linked
        else:
            nodes = [n for n in getattr(scene, "nodes", []) or []
                     if getattr(n, "op_code", None) == OP_NODE_ENERGY_BILL
                     and n.choice("family", "") == FAMILLE_ATR]
        if not nodes:
            return None
        if len(nodes) > 1:
            raise ValueError("Plusieurs factures gaz France : relier la bonne à ce nœud "
                             "par une arête de signal.")
        m = node_model(nodes[0])
        if m is None or getattr(m, "marginal_price_excl_vat_EUR_MWh", None) is None:
            raise ValueError("Facture gaz France présente mais pas encore calculée : "
                             "coût marginal du gaz indisponible.")
        return m

    def _spot_node(self):
        """Nœud de prévision du prix spot relié à celui-ci (arête ou lien de signal)."""
        from PyqtSimulator.nodes.signal_bus import _links, _resolve_node_ref
        scene = getattr(self, "scene", None)
        paires = [(e.start_socket.node, e.end_socket.node)
                  for e in getattr(scene, "edges", []) or []
                  if getattr(e, "start_socket", None) and getattr(e, "end_socket", None)]
        paires += [(_resolve_node_ref(scene, l.get("src")), _resolve_node_ref(scene, l.get("tgt")))
                   for l in _links(scene)]
        relies = []
        for a, b in paires:
            if self in (a, b):
                n = b if a is self else a
                if getattr(n, "op_code", None) == OP_NODE_SPOT_PRICE_FR and n not in relies:
                    relies.append(n)
        if len(relies) > 1:
            raise ValueError("Plusieurs nœuds « Prix spot France » reliés : en garder un.")
        if relies and (relies[0].prix is None or relies[0].isDirty()):
            relies[0].eval()
        return relies[0] if relies else None

    # -- calcul -----------------------------------------------------------------
    def evalImplementation(self):
        self._model = None
        self.gas_marginal_source = None
        self.spot_source = None
        ts = self._one(OP_NODE_TIME_SERIES, "Séries chronologiques")
        frame = ts.player().frame
        eb = self._one(OP_NODE_ELECTRIC_BOILER, "Chaudière électrique")
        boiler = eb._configured()
        boiler.check_data()

        D = HybridHeatDispatch()
        D.load_kW = self._column(frame, self.get_param_text("col_load", ""), "charge")
        spot = self._spot_node()
        if spot is not None:
            D.spot_EUR_MWh = spot.prix_aligne(frame.index)
            self.spot_source = "prévision France (nœud 717)"
        else:
            D.spot_EUR_MWh = self._column(frame, self.get_param_text("col_spot", ""), "spot")
            self.spot_source = "colonne du fichier"
        for key, attr in (("col_up", "afrr_up_EUR_MW_h"), ("col_down", "afrr_down_EUR_MW_h")):
            name = str(self.get_param_text(key, "") or "").strip()
            if name:
                setattr(D, attr, self._column(frame, name, "aFRR"))
        weekend = self.choice("weekend", WEEKEND_DIMANCHE)
        hc_ete = str(self.get_param_text("hc_ete", "") or "").strip()
        D.periods = classify_periods(
            frame.index, winter_months=_ints(self.get_param_text("winter", "")),
            off_peak_hours=_ints(self.get_param_text("hc", "")),
            peak_months=_ints(self.get_param_text("pmonths", "")),
            peak_hours=_ints(self.get_param_text("phours", "")),
            weekend_off_peak="dimanche" if weekend == WEEKEND_DIMANCHE else weekend == "Oui",
            summer_off_peak_hours=_ints(hc_ete) if hc_ete else None)
        D.P_max_kW, D.efficiency = boiler.P_max_kW, boiler.efficiency
        D.P_min_kW, D.response_time_s = boiler.P_min_kW, boiler.response_time_s
        D.reserve_max_response_time_s = self.num("treserve", 300.0)

        gas_node = self._one(OP_NODE_NG_BOILER, "Chaudière GN", required=False)
        eta = None
        if gas_node is not None:
            from PyqtSimulator.nodes.signal_bus import node_model
            m = node_model(gas_node)
            eta = getattr(m, "efficiency_HHV", None) if m is not None else None
            if eta is None:
                raise ValueError("Chaudière GN reliée mais pas encore calculée : "
                                 "rendement PCS indisponible.")
        D.gas_efficiency_PCS = float(eta) if eta is not None else self.num("eta_gas", 0.8243)
        bill = self._gas_bill_model()
        if bill is not None:
            D.gas_marginal_EUR_MWh_PCS = float(bill.marginal_price_excl_vat_EUR_MWh)
            self.gas_marginal_source = "facture gaz (nœud 982)"
        else:
            D.gas_marginal_EUR_MWh_PCS = self.num("gas", 63.37)
            self.gas_marginal_source = "champ saisi"
        D.co2_price_EUR_t = self.num("co2price", 0.0)
        co2g, co2e = self.num("co2gas", 0.0), self.num("co2elec", 0.0)
        D.co2_gas_t_per_MWh_PCS = co2g if co2g > 0 else None
        D.co2_elec_t_per_MWh = co2e if co2e > 0 else None
        D.excise_EUR_MWh = self.num("excise", 26.35)
        D.domaine_tension = str(self.get_param_text("domaine", "HTA")).strip()
        D.version_utilisation = str(self.get_param_text("version", "LU_pf")).strip()
        D.tariff_date = str(self.get_param_text("tdate", "")).strip()
        D.base_subscribed_kW = {p: self.num("ps_" + p, 0.0) for p in PERIODS}
        connect = self.num("connect", 0.0)
        D.connection_cost_EUR = connect if connect > 0 else None
        D.calculate()

        self._model = D            # lu par l'afficheur multi-signaux
        self.show_result("gasmarg", "%s (%s)" % (fmt(D.gas_marginal_EUR_MWh_PCS, "%.2f"),
                                                 self.gas_marginal_source))
        self.show_result("spotsrc", self.spot_source)
        self.show_result("option", D.best_option)
        self.show_result("breakeven", fmt(D.spot_breakeven_EUR_MWh, "%.2f"))
        self.show_result("share", fmt(D.elec_share_pct, "%.1f"))
        self.show_result("mwh", fmt(D.MWh_switched, "%.1f"))
        self.show_result("savings", fmt(D.savings_EUR, "%.0f"))
        self.show_result("afrr", fmt(D.afrr_revenue_EUR, "%.0f"))
        self.show_result("ps", fmt(D.subscribed_power_cost_EUR, "%.0f"))
        self.show_result("net", fmt(D.net_gain_EUR_per_year, "%.0f"))
        self.show_result("co2", fmt(D.CO2_avoided_t, "%.1f"))
        self.show_result("payback", fmt(D.payback_years, "%.1f"))
        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None
