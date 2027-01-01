# -*- coding: utf-8 -*-
"""Nœud « Prix spot France (prévision) » (op 717) : un SIGNAL de prix, deux horizons.

Frontend de ``Facture.SpotPriceFR``. Il publie par le bus de signaux :

* ``spot_horaire_EUR_MWh`` : la série horaire prévue (8 760 valeurs ou 24) ;
* ``spot_EUR_MWh`` : le prix de l'heure courante, à relier à n'importe quel nœud.
  Heure courante = champ « heure » + horloge de la scène quand un nœud « Séries
  chronologiques » ou un régulateur la fait avancer ;
* ``spot_moyen_EUR_MWh``, ``spot_min_EUR_MWh``, ``spot_max_EUR_MWh``,
  ``heures_prix_negatif``.

Deux horizons :

1. **Année heure par heure** (``AnnualHourlyPrice``), hors ligne : une année météo
   passée (2021 à 2025) est rejouée, parcs et consommation multipliés par les
   facteurs saisis ; le niveau vient des **prix moyens** saisis (douze, ou un seul
   pour l'année). Les douze valeurs par défaut sont les moyennes RÉELLES de 2025 :
   une donnée de scénario à remplacer par le marché à terme ou le budget ;
2. **Demain** (``DayAheadPrice``, modèle LEAR), avec internet : données récentes
   téléchargées puis calcul, en tâche de fond (2 à 3 minutes) ; recalculer la scène
   une fois l'état « prêt » affiché. Une panne est dite, jamais remplacée.

Relié par une arête de signal au nœud « Appoint électrique : dispatch » (986), il
remplace la colonne de prix spot du fichier.

Choix « Distribution des prix » (année) : la médiane, défaut, resserre les prix et
sous-estime le gain d'un équipement flexible ; « Quantiles » restitue la monotone
(mesures dans la docstring de ``Facture.SpotPriceFR``).

Précision mesurée et limites : docstring de ``Facture.SpotPriceFR``. Le prix d'une
heure précise n'est pas prévisible un an à l'avance ; la forme l'est.
"""
import threading
from types import SimpleNamespace

from PyqtSimulator.calc_conf import register_node, OP_NODE_SPOT_PRICE_FR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.signal_bus import scene_time, scene_time_hold

from Facture import SpotPriceFR as _SP

#: moyennes mensuelles réelles de 2025 (jeu livré), EUR/MWh
MOYENNES_2025 = "102.3; 122.7; 76.9; 42.2; 19.4; 40.7; 58.0; 54.4; 34.8; 57.5; 59.1; 68.7"


def _niveau(texte):
    """« 70 » -> niveau de l'année ; douze nombres séparés par « ; » -> un par mois."""
    try:
        valeurs = [float(v.strip().replace(",", ".")) for v in str(texte).split(";") if v.strip()]
    except ValueError:
        raise ValueError("Prix moyens illisibles : un nombre, ou douze séparés par « ; ».")
    if len(valeurs) == 1:
        return valeurs[0]
    if len(valeurs) != 12:
        raise ValueError("Prix moyens : %d valeur(s) lue(s), 1 ou 12 attendues." % len(valeurs))
    return dict(enumerate(valeurs, start=1))


def prevoir_demain(jour):
    """Télécharge 380 jours de données et prévoit ``jour`` (réseau, 2 à 3 min)."""
    import pandas as pd
    jour = pd.Timestamp(jour)
    d = _SP.download_public_data(jour - pd.Timedelta(days=380), jour)
    if "spot_EUR_MWh" not in d or any(c not in d for c in _SP.FORECASTS):
        raise _SP.SpotPriceError("données publiques incomplètes pour le %s" % jour.date())
    m = _SP.DayAheadPrice()
    # jamais le prix du jour prévu, même déjà publié par l'enchère
    m.spot_EUR_MWh = d["spot_EUR_MWh"][d.index < jour.tz_localize(_SP.TZ)]
    m.load_forecast_MW = d["load_forecast_MW"]
    m.renewable_forecast_MW = d["renewable_forecast_MW"]
    m.day = jour
    return m.calculate().price_EUR_MWh


@register_node(OP_NODE_SPOT_PRICE_FR)
class CalcNode_SpotPriceFR(CalcNode):
    MODEL_DEPENDENCIES = ['Facture/SpotPriceFR.py']
    icon = "icons/prix_spot_france.svg"
    op_code = OP_NODE_SPOT_PRICE_FR
    op_title = "Prix spot France (prévision)"
    content_label_objname = "calc_node_spot_price_fr"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []

    HORIZON_ANNEE = "Année heure par heure (hors ligne)"
    HORIZON_DEMAIN = "Demain, enchère de la veille (internet)"
    DISTRIBUTIONS = {"Médiane (historique)": "median",
                     "Quantiles (monotone restituée)": "quantiles"}
    CHOICES = [
        ("horizon", "Horizon", [HORIZON_ANNEE, HORIZON_DEMAIN], HORIZON_ANNEE),
        ("distribution", "Année : distribution des prix", list(DISTRIBUTIONS),
         "Médiane (historique)"),
    ]
    FIELDS = [
        ("heure", "Heure publiée en spot_EUR_MWh (0 = première heure)", 0.0),
        ("annee", "Année : année à prévoir", 2027.0),
        ("meteo", "Année : année météo rejouée (2021 à 2025)", 2025.0),
        ("niveau", "Année : prix moyens (€/MWh ; 12 mois séparés par « ; », ou 1)",
         MOYENNES_2025),
        ("fconso", "Année : facteur sur la consommation (-)", 1.0),
        ("feolien", "Année : facteur sur le parc éolien (-)", 1.0),
        ("fsolaire", "Année : facteur sur le parc solaire (-)", 1.0),
        ("fnuc", "Année : facteur sur le nucléaire disponible (-)", 1.0),
        ("jour", "Demain : jour à prévoir (AAAA-MM-JJ ; vide = demain)", ""),
    ]
    RESULTS = [
        ("spot", "Prix spot publié (€/MWh)"),
        ("instant", "Heure publiée"),
        ("moyen", "Prix moyen (€/MWh)"),
        ("mini", "Prix minimal (€/MWh)"),
        ("maxi", "Prix maximal (€/MWh)"),
        ("negatif", "Heures à prix négatif"),
        ("hors", "Heures hors domaine appris (%)"),
        ("etat", "État"),
    ]
    SIGNAL_LABELS = {
        "spot_horaire_EUR_MWh": "Série horaire du prix spot prévu (€/MWh)",
        "spot_EUR_MWh": "Prix spot prévu à l'heure courante (€/MWh)",
        "spot_moyen_EUR_MWh": "Prix spot moyen prévu (€/MWh)",
        "spot_min_EUR_MWh": "Prix spot minimal prévu (€/MWh)",
        "spot_max_EUR_MWh": "Prix spot maximal prévu (€/MWh)",
        "heures_prix_negatif": "Heures à prix négatif prévues (h)",
    }
    SIGNAL_OUTPUT_KEYS = tuple(SIGNAL_LABELS)

    #: prévisions de la session : {réglages: (série, part hors domaine)} et {jour: série}
    _annees = {}
    _jours = {}
    _pannes = {}
    _en_cours = set()

    def __init__(self, scene):
        #: série horaire prévue (pandas, heure légale française), ou None
        self.prix = None
        self._stats = {}
        super().__init__(scene)

    # -- signal --------------------------------------------------------------
    def _indice(self):
        i = int(self.num("heure", 0.0))
        scene = getattr(self, "scene", None)
        t = scene_time(scene)
        if t is not None:
            # « backward » : l'horloge publiée est la FIN du pas en cours
            arriere = scene_time_hold(scene) == "backward" and t > 0
            i += int((t - 1e-6 if arriere else t) // 3600)
        return i

    @property
    def _signal_model(self):
        """Relu à chaque lecture : le prix suit l'horloge de la scène."""
        if self.prix is None:
            return None
        i = self._indice()
        dedans = 0 <= i < len(self.prix)
        return SimpleNamespace(
            spot_EUR_MWh=float(self.prix.iloc[i]) if dedans else None, **self._stats)

    # -- calcul --------------------------------------------------------------
    def _prevoir_annee(self):
        annee, meteo = int(self.num("annee", 2027.0)), int(self.num("meteo", 2025.0))
        texte = self.get_param_text("niveau", MOYENNES_2025)
        facteurs = tuple(self.num(k, 1.0) for k in ("fconso", "feolien", "fsolaire", "fnuc"))
        if min(facteurs) < 0:
            raise ValueError("Facteurs négatifs refusés.")
        distribution = self.DISTRIBUTIONS[self.choice("distribution", "Médiane (historique)")]
        cle = (annee, meteo, texte, facteurs, distribution)
        if cle not in self._annees:
            m = _SP.AnnualHourlyPrice()
            m.price_level_EUR_MWh = _niveau(texte)
            m.distribution = distribution
            donnees = _SP.load_public_data()
            m.history = donnees
            m.scenario = _SP.weather_year_scenario(donnees, meteo, annee, *facteurs)
            m.calculate()
            self._annees[cle] = (m.price_EUR_MWh, m.out_of_range_share)
        serie, hors = self._annees[cle]
        return serie, hors, "prêt : %d, météo %d rejouée" % (annee, meteo)

    def _prevoir_demain(self):
        import pandas as pd
        texte = str(self.get_param_text("jour", "") or "").strip()
        try:
            jour = pd.Timestamp(texte) if texte else (
                pd.Timestamp.now(tz=_SP.TZ).tz_localize(None).normalize() + pd.Timedelta(days=1))
        except ValueError:
            raise ValueError("Jour à prévoir illisible : %r (AAAA-MM-JJ)." % texte)
        cle = jour.strftime("%Y-%m-%d")
        if cle in self._jours:
            return self._jours[cle], None, "prêt : %s" % cle
        if cle in self._pannes:      # dite une fois, puis nouvel essai au calcul suivant
            raise ValueError("Prévision du %s impossible : %s" % (cle, self._pannes.pop(cle)))
        if cle not in self._en_cours:
            self._en_cours.add(cle)
            threading.Thread(target=self._tache, args=(cle,), daemon=True).start()
        return None, None, "téléchargement et calcul du %s en cours (2 à 3 min)…" % cle

    @classmethod
    def _tache(cls, cle):
        try:
            cls._jours[cle] = prevoir_demain(cle)
        except Exception as exc:
            cls._pannes[cle] = str(exc)[:200]
        finally:
            cls._en_cours.discard(cle)

    def evalImplementation(self):
        self.prix, self._stats = None, {}
        for cle, _ in self.RESULTS:
            self.show_result(cle, "-")
        if self.choice("horizon", self.HORIZON_ANNEE) == self.HORIZON_DEMAIN:
            serie, hors, etat = self._prevoir_demain()
        else:
            serie, hors, etat = self._prevoir_annee()
        self.show_result("etat", etat)
        if serie is not None:
            i = self._indice()
            if not 0 <= i < len(serie):
                raise ValueError("Heure %d hors de la prévision (0 à %d)." % (i, len(serie) - 1))
            self._stats = {
                "spot_horaire_EUR_MWh": [float(v) for v in serie],
                "spot_moyen_EUR_MWh": float(serie.mean()),
                "spot_min_EUR_MWh": float(serie.min()),
                "spot_max_EUR_MWh": float(serie.max()),
                "heures_prix_negatif": float((serie < 0).sum())}
            self.prix = serie
            self.show_result("spot", fmt(float(serie.iloc[i]), "%.2f"))
            self.show_result("instant", serie.index[i].strftime("%d/%m/%Y %H:%M"))
            self.show_result("moyen", fmt(self._stats["spot_moyen_EUR_MWh"], "%.2f"))
            self.show_result("mini", fmt(self._stats["spot_min_EUR_MWh"], "%.2f"))
            self.show_result("maxi", fmt(self._stats["spot_max_EUR_MWh"], "%.2f"))
            self.show_result("negatif", "%d" % self._stats["heures_prix_negatif"])
            if hors is not None:
                self.show_result("hors", fmt(100 * hors, "%.2f"))
        self.value = []
        self.markDirty(False)
        self.markInvalid(False)
        return self.value

    def prix_aligne(self, index):
        """Prix prévus aux dates d'un fichier (heure légale, pas quelconque)."""
        if self.prix is None:
            raise ValueError("Prix spot France relié mais pas encore disponible : %s."
                             % self.get_result_text("etat", "non calculé"))
        s = self.prix
        if index.tz is None:
            s = s.tz_localize(None)
            s = s[~s.index.duplicated()]           # heure double d'octobre : la première
        heures = index.floor("h")
        # 2 h du matin n'existe pas le jour du passage à l'heure d'été : heure précédente
        out = s.reindex(heures, method="ffill", tolerance="1h")
        if out.isna().any():
            raise ValueError(
                "Prix spot prévu du %s au %s, série du fichier du %s au %s : faire coïncider "
                "les périodes (champ « année à prévoir »)." % (
                    s.index[0].date(), s.index[-1].date(), index[0].date(), index[-1].date()))
        out.index = index
        return out
