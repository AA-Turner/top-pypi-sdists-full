# -*- coding: utf-8 -*-
"""Nœud « Émetteur de chauffage » : terminal qui chauffe le nœud d'air.

Le modèle de bâtiment (nœud 995, ``Building.BuildingRC``) ne contient ni CTA
ni émetteur. L'air neuf lui arrive par son port fluide ; le **chauffage par
terminaux** lui arrive par ce nœud, PAR SIGNAL :

    nœud 995 ──besoin_chauffage_W, t_zone_C──▶ ce nœud
    ce nœud ──puissance_chauffage_W──────────▶ nœud 995 (puissance_chauffage_W)

Deux terminaux (``Building.emetteur``) :

* **Résistance électrique** — convecteur, panneau, résistance de gaine :
  chaleur = électricité absorbée, au plus la puissance nominale ;
* **Radiateur à eau chaude** — Q = Q_nom (ΔT_ln / ΔT_ln,nom)^n ; point
  nominal et exposant n **de la fiche constructeur** (pas de valeur par
  défaut pour n) ; eau donnée par départ + retour, ou départ + débit.

Entrée d'eau FACULTATIVE (24/12/2026) : le courant relié donne la température de départ et le
débit du radiateur, le retour est calculé et part sur la sortie.

Avec une demande reçue (``besoin_W``), le terminal rend la plus petite de la
demande et de sa capacité (thermostat ou robinet thermostatique idéal).

Débit commandé par l'aval (26/12/2026) : le radiateur publie ``debit_requis_kg_s``, le débit
d'eau auquel il émettrait exactement la demande au départ reçu. Relié par signal au champ
« débit » d'une Source ou d'un Bouclage, il fait du débit de la boucle un résultat de la
demande ; le débit saisi dans le Bouclage reste le débit maximal.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_HEATING_TERMINAL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, port_relie
from PyqtSimulator.nodes.signal_bus import inject_incoming

from Building.emetteur import RadiateurEauChaude, ResistanceElectrique


@register_node(OP_NODE_HEATING_TERMINAL)
class CalcNode_HeatingTerminal(CalcNode):
    icon = "icons/emetteur_chauffage.svg"
    op_code = OP_NODE_HEATING_TERMINAL
    op_title = "Émetteur de chauffage (terminal)"
    content_label_objname = "calc_node_heating_terminal"

    SOCKET_POS_INPUTS = [('center', 50, -37, -13)]
    SOCKET_POS_OUTPUTS = [('center', 50, 37, 13)]
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0,)

    ELECTRIQUE = "Résistance électrique (convecteur, panneau)"
    RADIATEUR = "Radiateur à eau chaude"
    CHOICES = [
        ("type", "Terminal", [ELECTRIQUE, RADIATEUR], ELECTRIQUE),
    ]

    FIELDS = [
        ("pnom", "Puissance nominale (W)", 2000.0),
        ("suivre", "Suivre la demande reçue (1 = oui, 0 = pleine capacité)", 1.0),
        # radiateur : point nominal de la fiche constructeur
        ("tdn", "Radiateur : départ nominal (°C, fiche)", 75.0),
        ("trn", "Radiateur : retour nominal (°C, fiche)", 65.0),
        ("tan", "Radiateur : ambiance nominale (°C, fiche)", 20.0),
        ("n", "Radiateur : exposant n (fiche constructeur, à saisir)", 0.0),
        ("td", "Radiateur : température de départ (°C)", 70.0),
        ("tr", "Radiateur : température de retour (°C ; 0 = calculée)", 60.0),
        ("qeau", "Radiateur : débit d'eau (m³/h ; si retour = 0)", 0.0),
        ("tamb", "Température ambiante (°C ; repli sans signal t_zone)", 20.0),
    ]
    FIELD_VISIBILITY = {
        "tdn": ("type", RADIATEUR), "trn": ("type", RADIATEUR),
        "tan": ("type", RADIATEUR), "n": ("type", RADIATEUR),
        "td": ("type", RADIATEUR), "tr": ("type", RADIATEUR),
        "qeau": ("type", RADIATEUR),
    }

    RESULTS = [
        ("q", "Puissance de chauffage transmise (W)"),
        ("cap", "Capacité du terminal (W)"),
        ("charge", "Taux de charge (%)"),
        ("pel", "Puissance électrique (W)"),
        ("tret", "Retour d'eau (°C)"),
        ("qreq", "Radiateur : débit requis pour couvrir la demande (m³/h)"),
        ("treq", "Radiateur : retour au débit requis (°C)"),
        ("etat", "État"),
    ]

    SIGNAL_LABELS = {
        "puissance_chauffage_W": "Puissance de chauffage transmise (W)",
        "puissance_electrique_W": "Puissance électrique absorbée (W)",
        "capacite_W": "Capacité du terminal (W)",
        "taux_charge": "Taux de charge (-)",
        "t_retour_calcule_C": "Température de retour (°C)",
        "debit_requis_kg_s": "Débit requis pour couvrir la demande (kg/s) → débit de la source ou du Bouclage",
        "debit_requis_m3h": "Débit requis pour couvrir la demande (m³/h)",
        "t_retour_requis_C": "Température de retour au débit requis (°C)",
        # entrees par signal
        "besoin_W": "Demande de la zone (W) ← besoin_chauffage_W",
        "t_ambiante_C": "Température de la zone (°C) ← t_zone_C",
    }
    SIGNAL_OUTPUT_KEYS = ("puissance_chauffage_W", "puissance_electrique_W",
                          "capacite_W", "taux_charge", "t_retour_calcule_C",
                          "debit_requis_kg_s", "debit_requis_m3h", "t_retour_requis_C")

    #: modèle neuf à chaque calcul ; l'eau reliée et les signaux reçus sont dans la clé (CalcNode.MEMO_EVAL)
    MEMO_EVAL = True

    def evalImplementation(self):
        type_ = self.choice("type", self.ELECTRIQUE)
        etat = "ok"
        eau = port_relie(self, 0)
        # à lectures identiques (eau, champs, signaux), le calcul est épargné : même modèle, mêmes résultats
        cle = self._memo_eval_cle(None if eau is None else (
            eau.fluid, eau.F, eau.P, eau.h, eau.T, eau.composition, eau.composition_basis, eau.thermo_backend))
        memo = self._memo_eval_lue(cle)
        if memo is not None:
            import copy
            self.value = copy.deepcopy(memo[3])
            return self.value
        self._memo_eval = None
        try:
            if eau is not None and type_ != self.RADIATEUR:
                raise ValueError("une eau est reliée : choisir « %s »" % self.RADIATEUR)
            if type_ == self.RADIATEUR:
                tr = self.num("tr", 60.0) if eau is None else 1.0
                modele = _Radiateur(
                    puissance_nominale_W=self.num("pnom", 2000.0),
                    t_depart_nom_C=self.num("tdn", 75.0),
                    t_retour_nom_C=self.num("trn", 65.0),
                    t_ambiante_nom_C=self.num("tan", 20.0),
                    exposant_n=self.num("n", 0.0),
                    t_depart_C=self.num("td", 70.0),
                    t_retour_C=tr if tr > 0 else None,
                    debit_m3h=None if tr > 0 else self.num("qeau", 0.0),
                    t_ambiante_C=self.num("tamb", 20.0))
            else:
                modele = _Electrique(puissance_nominale_W=self.num("pnom", 2000.0))
        except ValueError as exc:
            # donnee manquante (exposant n de la fiche...) : refus explicite,
            # et rien n'est transmis au batiment
            modele = _Refus()
            etat = "refus : %s" % str(exc)[:80]
        self._model = modele
        if not isinstance(modele, _Refus):
            if eau is not None:
                modele.alimenter(eau)
            # signaux : demande et temperature de la zone (ecrits dans le modele)
            inject_incoming(self, modele)
            if self.num("suivre", 1.0) < 0.5:
                modele.besoin_W = None
            try:
                modele.calculer()
            except Exception as exc:
                modele.puissance_chauffage_W = None
                etat = "refus : %s" % str(exc)[:80]

        cap = getattr(modele, "capacite_W", None)
        if (cap is None and modele.puissance_chauffage_W is not None
                and not isinstance(modele, _Refus)):
            cap = modele.puissance_nominale_W
            modele.capacite_W = cap
        self.show_result("q", fmt(modele.puissance_chauffage_W, "%.1f"))
        self.show_result("cap", fmt(cap, "%.1f"))
        self.show_result("charge", fmt(modele.taux_charge, "%.1f", 100.0))
        self.show_result("pel", fmt(modele.puissance_electrique_W, "%.1f"))
        self.show_result("tret", fmt(modele.t_retour_calcule_C, "%.2f"))
        self.show_result("qreq", fmt(modele.debit_requis_m3h, "%.4f"))
        self.show_result("treq", fmt(modele.t_retour_requis_C, "%.2f"))
        self.show_result("etat", etat)
        self.value = []
        if eau is not None and modele.puissance_chauffage_W is not None:
            retour = modele.retour()
            self.show_result("tret", fmt(retour.T - 273.15, "%.2f"))
            self.value = fluid_out(retour)
        if etat == "ok":
            invalide = self.isInvalid()              # l'état « invalide » du nœud ne vient pas de ce calcul
            self.markInvalid(False)
            self._memo_eval_ecrite(cle, self.value)
            if invalide:
                self.markInvalid()
        return self.value


class _Electrique(ResistanceElectrique):
    """Expose les memes grandeurs que le radiateur au bus de signaux."""

    def __post_init__(self):
        super().__post_init__()
        self.t_ambiante_C = None
        self.capacite_W = self.puissance_nominale_W
        self.t_retour_calcule_C = None
        self.debit_requis_kg_s = self.debit_requis_m3h = self.t_retour_requis_C = None


class _Radiateur(RadiateurEauChaude):
    """Le radiateur n'absorbe pas d'electricite : grandeur exposee a 0."""

    def __post_init__(self):
        super().__post_init__()
        self.puissance_electrique_W = 0.0


class _Refus:
    """Terminal mal renseigne : expose des grandeurs vides, ne chauffe pas."""

    def __init__(self):
        self.puissance_chauffage_W = None
        self.puissance_electrique_W = None
        self.capacite_W = None
        self.taux_charge = None
        self.t_retour_calcule_C = None
        self.debit_requis_kg_s = self.debit_requis_m3h = self.t_retour_requis_C = None
        self.besoin_W = None
        self.t_ambiante_C = None
