# -*- coding: utf-8 -*-
"""Vocabulaire des schémas -> nœuds de PyqtSimulator.

``variantes`` : (code du nœud, nombre d'entrées, nombre de sorties) ; la plus petite qui
accepte les raccords dessinés est retenue. ``motifs`` : expressions cherchées dans le
texte SANS accent et en minuscules ; la plus longue correspondance l'emporte (« pompe a
chaleur » avant « pompe »). ``valeurs`` : grandeur lue -> {champ ou choix du nœud:
valeur}, « {} » étant remplacé par la valeur lue.

Aucune valeur physique n'est ajoutée ici : un paramètre non lu garde le défaut du nœud,
et la construction le signale.
"""
import re
import unicodedata
from dataclasses import dataclass, field

from PyqtSimulator.schema_import.modele import Valeur


@dataclass(frozen=True)
class Type:
    cle: str
    libelle: str
    variantes: tuple
    motifs: tuple
    valeurs: dict = field(default_factory=dict)
    #: « fluide » ; « air » : port d'air humide (nœuds CTA) ; « gaine » : équipement
    #: aéraulique à port de fluide, sans équivalent sur une ligne d'air humide
    domaine: str = "fluide"
    #: réglages posés d'office quand le défaut du nœud contredirait le dessin
    reglages: dict = field(default_factory=dict)


_P = "{}"
TYPES = [
    Type("source", "Source (alimentation)", ((10, 0, 1),),
         (r"^source", r"^alimentation", r"^arrivee", r"^entree", r"^appoint", r"^eau de ville",
          r"^inlet", r"^feed\b", r"^supply")),
    Type("sortie", "Sortie (rejet)", ((30, 1, 0),),
         (r"^sortie", r"^rejet", r"^puits", r"^depart\b", r"^evacuation", r"^egout", r"^vers\b",
          r"^outlet", r"^sink\b", r"^drain\b")),
    # --- machines
    Type("compresseur", "Compresseur", ((90, 1, 1),), (r"compresseur", r"compressor", r"^k-?\d+"),
         {"pression": {"hp": _P}, "rendement": {"eta": _P}}),
    Type("compresseur_vis", "Compresseur volumétrique (vis, scroll)", ((290, 1, 1),),
         (r"compresseur (a )?(vis|volumetrique|scroll)", r"(screw|scroll) compressor"),
         {"pression": {"hp": _P}, "rendement": {"es": _P}}),
    Type("compresseur_pistons", "Compresseur à pistons", ((100, 1, 1),),
         (r"compresseur a pistons?", r"reciprocating compressor"), {"pression": {"hp": _P}}),
    Type("turbine", "Turbine", ((150, 1, 1),),
         (r"turbine", r"turbine (a )?vapeur", r"steam turbine", r"\bexpander"),
         {"pression": {"lp": _P}, "rendement": {"eta": _P}}),
    Type("turbine_gaz", "Turbine à gaz (ensemble)", ((440, 1, 1),),
         (r"turbine a gaz", r"gas turbine", r"\btag\b")),
    Type("pompe", "Pompe", ((260, 1, 1),),
         (r"pompe", r"circulateur", r"\bpump\b", r"^p-?\d+"),
         {"pression": {"pdis": _P}, "rendement": {"etais": _P}},
         # le mode « Courbe » du nœud remplacerait le débit lu à la source par celui de sa
         # courbe d'exemple, que le dessin ne donne pas
         reglages={"mode": "Débit imposé", "flow": 0}),       # 0 = débit amont
    Type("ventilateur", "Ventilateur", ((703, 1, 1),),
         (r"ventilateur", r"extracteur", r"\bfan\b"), domaine="gaine"),
    # --- changement d'état, détente
    Type("evaporateur", "Évaporateur", ((110, 1, 1), (704, 2, 2)), (r"evaporateur", r"evaporator"),
         {"temperature": {"bp": "T d'évaporation", "tevset": _P},
          "pression": {"bp": "Pression saisie", "lp": _P}}),
    Type("condenseur", "Condenseur", ((130, 1, 1), (705, 2, 2)), (r"condenseur", r"condenser")),
    Type("desurchauffeur", "Désurchauffeur", ((120, 1, 1),), (r"desurchauffeur", r"desuperheater")),
    Type("detendeur", "Détendeur", ((140, 1, 1),),
         (r"detendeur", r"vanne de detente", r"expansion valve", r"throttl\w+ valve", r"capillaire"),
         {"pression": {"lp": _P}}),
    # --- échangeurs, chaudières
    Type("echangeur", "Échangeur", ((160, 1, 1), (390, 2, 2)),
         (r"echangeur", r"\b(pre|re)?chauffeur", r"refroidisseur", r"surchauffeur", r"recuperateur",
          r"regenerateur", r"economiseur", r"heat exchanger", r"\b(pre|re|super)?heater", r"cooler",
          r"\bhx\b", r"^e-?\d+"),
         {"temperature": {"mode": "Température cible", "ttarget": _P},
          "puissance": {"mode": "Puissance imposée", "qtarget": _P}}),
    Type("calandre", "Échangeur à calandre", ((505, 2, 2),),
         (r"(echangeur )?(a )?(tubes et )?calandre", r"shell and tube")),
    Type("chaudiere", "Chaudière gaz", ((510, 1, 2),), (r"chaudiere", r"\bboiler"),
         {"temperature": {"to": _P}}),
    Type("chaudiere_vapeur", "Générateur de vapeur (chauffage jusqu'à saturation)", ((110, 1, 1),),
         (r"chaudiere (a )?vapeur", r"generateur de vapeur", r"steam (generator|boiler)")),
    Type("chaudiere_electrique", "Chaudière électrique", ((511, 1, 1),),
         (r"chaudiere electrique", r"electric boiler", r"thermoplongeur"),
         {"temperature": {"mode": "Température cible", "ttarget": _P},
          "puissance": {"mode": "Puissance imposée", "qtarget": _P}}),
    Type("combustion", "Chambre de combustion", ((610, 2, 1),),
         (r"chambre de combustion", r"combusteur", r"combustor", r"combustion chamber")),
    Type("groupe_froid", "Groupe froid / pompe à chaleur raccordés", ((999, 2, 2),),
         (r"groupe (froid|frigorifique|d.eau glacee)", r"pompe a chaleur", r"\bpac\b", r"chiller",
          r"heat pump"), {"temperature": {"tcold": _P}}),
    Type("tour", "Tour de refroidissement", ((730, 1, 1),),
         (r"tour (de refroidissement|aerorefrigerante|ouverte|fermee)", r"aerorefrigerant", r"cooling tower"),
         {"temperature": {"to": _P}}),
    Type("capteur_solaire", "Capteur solaire thermique", ((770, 1, 1),),
         (r"(capteurs?|panneaux?) solaires?( thermiques?)?", r"solar collector")),
    Type("sonde", "Sonde géothermique", ((720, 1, 1),),
         (r"sondes? geothermiques?", r"borehole")),
    # --- capacités, séparation
    Type("ballon", "Ballon de stockage", ((490, 1, 1), (630, 2, 2)),
         (r"ballon", r"stockage", r"storage tank", r"accumulateur")),
    Type("bache", "Bâche (niveau)", ((963, 1, 1),),
         (r"\bbache", r"reservoir", r"\bcuve", r"\btank\b")),
    Type("flash", "Ballon de flash", ((380, 1, 2),), (r"ballon (de )?flash", r"flash (tank|drum)"),
         {"pression": {"pflash": _P}}),
    Type("separateur", "Séparateur liquide-vapeur", ((370, 1, 2),),
         (r"separateur", r"separator", r"ballon separateur")),
    Type("degazeur", "Dégazeur thermique", ((743, 3, 2),), (r"degazeur", r"deaerator"),
         {"pression": {"P_bar": _P}}),
    Type("bouteille", "Bouteille de découplage", ((744, 2, 2),),
         (r"bouteille (de )?(decouplage|melange|casse.pression)", r"hydraulic separator")),
    # --- jonctions
    Type("melangeur", "Mélangeur", ((330, 2, 1),), (r"melangeur", r"\bmixer", r"te de melange")),
    Type("diviseur", "Diviseur", ((360, 1, 2),), (r"diviseur", r"repartiteur", r"splitter")),
    # --- robinetterie, tuyauterie, comptage
    Type("vanne", "Vanne (Kv)", ((933, 1, 1),), (r"vanne", r"robinet", r"\bvalve\b", r"^v-?\d+")),
    Type("vanne_equilibrage", "Vanne d'équilibrage", ((520, 1, 1),),
         (r"vanne d.equilibrage", r"vanne ta\b", r"\bstad\b", r"balancing valve")),
    Type("vanne_3_voies", "Vanne 3 voies", ((430, 2, 1),),
         (r"vanne (a )?(3|trois) voies", r"\bv3v\b", r"(3|three).way valve")),
    Type("clapet", "Clapet anti-retour", ((934, 1, 1),), (r"clapet", r"check valve")),
    Type("reducteur_pression", "Réducteur de pression", ((966, 1, 1),),
         (r"reducteur de pression", r"\bprv\b", r"pressure reducing valve"),
         {"pression": {"setpoint": _P}}),
    Type("purgeur", "Purgeur de vapeur", ((709, 1, 2),), (r"purgeur", r"steam trap")),
    Type("tuyau", "Tuyau droit", ((530, 1, 1),), (r"tuyau", r"conduite", r"\bpipe\b", r"canalisation")),
    # --- air humide (CTA)
    Type("source_air", "Entrée d'air (humide)", ((170, 0, 1),),
         (r"^air (neuf|exterieur|repris|extrait)", r"^prise d.air", r"^(outdoor|fresh|return) air"), domaine="air"),
    Type("sortie_air", "Sortie d'air (humide)", ((190, 1, 0),),
         (r"^air (souffle|soufflage|rejete|vicie)", r"^soufflage", r"^local\b", r"^(supply|exhaust) air"),
         domaine="air"),
    Type("batterie_chaude", "Batterie chaude", ((200, 1, 1), (500, 2, 2)),
         (r"batterie (de )?(chaude|chauffage|prechauffage)", r"heating coil"),
         {"temperature": {"ttarget": _P}}, "air"),
    Type("batterie_froide", "Batterie froide", ((210, 1, 1),),
         (r"batterie (de )?(froide|froid|refroidissement)", r"cooling coil"), {}, "air"),
    Type("humidificateur", "Humidificateur", ((220, 1, 1),), (r"humidificateur", r"humidifier"), {}, "air"),
    Type("recuperateur_air", "Récupérateur à plaques (air)", ((470, 2, 2),),
         (r"recuperateur a plaques", r"double flux"), {}, "air"),
    Type("roue", "Roue de récupération", ((480, 2, 2),),
         (r"roue( \w+)?", r"echangeur rotatif", r"(thermal|enthalpy) wheel"), {}, "air"),
    Type("melangeur_air", "Mélangeur d'air", ((230, 2, 1),),
         (r"(caisson de melange|melangeur d.air)", r"mixing box"), {}, "air"),
    Type("filtre_air", "Filtre à air", ((949, 1, 1),), (r"filtre", r"\bfilter\b"), domaine="gaine"),
    Type("registre", "Registre", ((948, 1, 1),), (r"registre", r"damper"), domaine="gaine"),
]
PAR_CLE = {t.cle: t for t in TYPES}

#: Bouclage : ajouté par la construction, jamais lu sur un dessin.
BOUCLAGE = Type("bouclage", "Bouclage (recyclage)", ((965, 1, 1),), ())


def type_de(cle):
    """``Type`` d'une clé du catalogue, ou d'un nœud quelconque de la palette (« op:933 »)."""
    if cle == BOUCLAGE.cle:
        return BOUCLAGE
    if cle in PAR_CLE:
        return PAR_CLE[cle]
    if str(cle).startswith("op:"):
        from PyqtSimulator.calc_conf import get_class_from_opcode
        op = int(cle[3:])
        classe = get_class_from_opcode(op)
        ni, no = len(getattr(classe, "INPUTS", [])), len(getattr(classe, "OUTPUTS", []))
        return Type(cle, classe.op_title, ((op, ni, no),), ())
    raise KeyError("type d'équipement inconnu : %r" % cle)


def autres_noeuds():
    """[(« op:NNN », libellé)] : nœuds raccordables de la palette hors catalogue."""
    from PyqtSimulator.calc_conf import CALC_NODES, OPCODES_HORS_PALETTE
    connus = {v[0] for t in TYPES for v in t.variantes} | {965} | set(OPCODES_HORS_PALETTE)
    return sorted((("op:%d" % op, c.op_title) for op, c in CALC_NODES.items()
                   if op not in connus and (getattr(c, "INPUTS", None) or getattr(c, "OUTPUTS", None))),
                  key=lambda x: x[1].lower())


def normaliser(texte):
    t = unicodedata.normalize("NFKD", str(texte).replace("’", "'").replace("œ", "oe"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", t).strip()


_REPERE = re.compile(r"^(?:[a-z]{1,4}-?\d+[a-z]?|\d+)\s*[:.\-]?\s+")


def reconnaitre(texte, au_debut=False):
    """Clé du type nommé par le texte, ou None. ``au_debut`` : le nom doit OUVRIR le texte
    (étiquette posée hors d'une forme : « Eau condenseur » nomme un courant)."""
    brut = normaliser(texte)
    if not brut:
        return None
    candidats = [brut]
    sans_repere = _REPERE.sub("", brut)
    if sans_repere != brut:
        candidats.append(sans_repere)
    meilleur, score = None, (0, 0)
    for t in TYPES:
        for motif in t.motifs:
            for c in candidats:
                # espaces facultatifs : la reconnaissance optique colle les mots
                m = re.search(motif.replace(" ", " ?"), c)
                if not m or (au_debut and m.start() > 0):
                    continue
                s = (m.end() - m.start(), -m.start())
                if s > score:
                    meilleur, score = t.cle, s
    return meilleur


# ---------------------------------------------------------------------------
# Fluides et valeurs
# ---------------------------------------------------------------------------
_FLUIDES = [
    (r"\b(nh3|ammoniac|ammonia|r-?717)\b", "ammonia"),
    (r"\b(co2|r-?744|dioxyde de carbone)\b", "CarbonDioxide"),
    (r"\b(r-?290|propane)\b", "n-Propane"),
    (r"\b(r-?600a|isobutane)\b", "IsoButane"),
    (r"\b(azote|nitrogen|n2)\b", "Nitrogen"),
    (r"\bhelium\b", "Helium"),
    (r"\b(hydrogene|hydrogen|h2)\b", "Hydrogen"),
    (r"\b(methane|ch4)\b", "Methane"),
    (r"\b(eau|water|h2o|vapeur|steam|condensats?|ecs)\b", "water"),
    (r"\b(air|fumees)\b", "Air"),
]


def lire_fluide(texte):
    """Nom CoolProp du fluide écrit, ou None. L'eau glycolée n'est PAS de l'eau : sans sa
    concentration elle ne peut pas être choisie, elle est laissée à l'utilisateur."""
    t = normaliser(texte)
    if "glycol" in t or "saumure" in t or "brine" in t:
        return None
    m = re.search(r"\br-?(\d{2,4}[a-z]{0,2}(?:\([ez]\))?)(?![a-z0-9])", t)
    if m:
        from PyqtSimulator.nodes.esm_node_helpers import COOLPROP_FLUIDS
        for f in COOLPROP_FLUIDS:
            if f.lower() == "r" + m.group(1):
                return f
    for motif, nom in _FLUIDES:
        if re.search(motif, t):
            return nom
    return None


_NB = r"([-−–]?\d+(?:[.,]\d+)?(?:e[-+]?\d+)?)"
_DEBITS = {"kg/s": ("kg/s", 1.0), "kg/h": ("kg/h", 1.0), "t/h": ("kg/h", 1000.0), "m3/h": ("m3/h", 1.0),
           "m3/s": ("m3/s", 1.0), "l/s": ("m3/h", 3.6), "l/min": ("m3/h", 0.06), "l/h": ("m3/h", 0.001),
           "nm3/h": ("Nm3/h", 1.0), "sm3/h": ("Sm3/h", 1.0)}
_PRESSIONS = {"bar": 1.0, "mbar": 1e-3, "mpa": 10.0, "kpa": 0.01, "pa": 1e-5}
_VALEURS = re.compile(
    r"(?<![\w.,])" + _NB + r"\s*(?:"
    r"(?P<debit>n?s?m\^?3/[hs]|kg/[sh]|t/h|l/(?:s|min|h))|"
    r"(?P<rel>bar ?\(?g\)?|bar rel\w*|bar eff\w*)|(?P<pression>mbar|bar|[mk]?pa)|"
    r"(?P<temperature>[°º˚]\s*c|℃|deg ?c|c)|(?P<kelvin>k)|(?P<puissance>[km]w)|(?P<pct>%)"
    r")(?![a-z0-9/])")
#: « n= 0,8 » : η lu « n » par la reconnaissance optique ; admis seulement sous 1.
_ETA_LU_N = re.compile(r"\bn(?=\s*=\s*0[.,]\d)")
_RENDEMENT = re.compile(r"(?:η|\beta|rendement|\brdt|efficiency)[\w. ]{0,12}[=:]?\s*(\d+(?:[.,]\d+)?)\s*(%?)")
#: Pression atmosphérique normale (ISO 2533), pour une pression écrite en RELATIF.
P_ATM_BAR = 1.01325


def _nombre(texte):
    return float(texte.replace("−", "-").replace("–", "-").replace(",", "."))


def lire_valeurs(texte):
    """Grandeurs écrites avec leur unité ; un nombre sans unité n'est jamais interprété."""
    # NFKD transformerait « ° » isolé et « ³ » : seul l'exposant est voulu
    t = str(texte).lower().replace("³", "3").replace("é", "e")
    t = _ETA_LU_N.sub("η", t)
    trouvees = []
    for m in _RENDEMENT.finditer(t):
        v = _nombre(m.group(1))
        v = v / 100.0 if m.group(2) or v > 1.0 else v
        trouvees.append(Valeur("rendement", round(v, 6)))
    t = _RENDEMENT.sub(" ", t)
    for m in _VALEURS.finditer(t):
        v = _nombre(m.group(1))
        g = m.groupdict()
        if g["debit"]:
            unite, k = _DEBITS[g["debit"].replace("^", "")]
            trouvees.append(Valeur("debit", round(v * k, 9), unite))
        elif g["rel"]:
            trouvees.append(Valeur("pression", round(v + P_ATM_BAR, 6), "bar"))
        elif g["pression"]:
            trouvees.append(Valeur("pression", round(v * _PRESSIONS[g["pression"]], 9), "bar"))
        elif g["temperature"]:
            trouvees.append(Valeur("temperature", v, "°C"))
        elif g["kelvin"] and v > 100.0:              # en deçà : un écart de température
            trouvees.append(Valeur("temperature", round(v - 273.15, 6), "°C"))
        elif g["puissance"]:
            trouvees.append(Valeur("puissance", v * (1000.0 if g["puissance"] == "mw" else 1.0), "kW"))
        elif g["pct"] and re.search(r"\b(hr|rh)\b|humidite", t):
            trouvees.append(Valeur("humidite", v, "%"))
    return trouvees
