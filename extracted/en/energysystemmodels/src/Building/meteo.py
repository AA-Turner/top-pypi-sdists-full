# -*- coding: utf-8 -*-
"""Température extérieure horaire synthétique d'une région.

Pourquoi ce module
------------------
Une simulation thermique dynamique du volume de bâtiment demande une **année
horaire** de température extérieure. Les fichiers météo réels (TMY) ne sont pas
distribuables et ne couvrent pas toutes les régions. Ce module construit une
année horaire **synthétique mais calée sur des grandeurs mesurées** : la
température minimale et maximale d'hiver et d'été de la région, et, si on les
fournit, les **degrés-jours unifiés** (DJU) de chauffage et de froid par
rapport à une référence. Les DJU servent de **contrainte de calage** : la
série produite doit les retrouver.

Le modèle, et ce qu'il suppose
------------------------------
La température d'un jour ``j`` et d'une heure ``h`` s'écrit :

.. code-block:: text

    T(j, h) = Tmoy(j) + A(j) * f(h)

* ``Tmoy(j)`` : température moyenne du jour, qui suit une **sinusoïde annuelle**
  entre le creux d'hiver et le pic d'été, déphasée pour que le minimum tombe
  vers la mi-janvier dans l'hémisphère nord ;
* ``A(j)`` : demi-amplitude diurne, plus grande en été (ciel clair, jours longs)
  qu'en hiver (couverture nuageuse) ;
* ``f(h)`` : forme diurne normalisée, minimum vers 5 h et maximum vers 15 h,
  selon une **sinusoïde décalée** --- la forme retenue par les méthodes de
  profil simplifié de la RT ;

et une **variabilité jour à jour** déterministe (suite pseudo-aléatoire à
graine fixe) pour que deux jours consécutifs ne soient pas identiques : sans
elle, la série est une sinusoïde pure et les besoins de pointe sont lissés.

Ce que le modèle ne fait PAS
----------------------------
**Ce n'est pas une année météo réelle.** Il ne reproduit ni les vagues de froid,
ni les séquences pluvieuses, ni la corrélation avec le rayonnement. Il donne une
année **statistiquement représentative** pour dimensionner et comparer des
scénarios, pas pour vérifier un engagement contractuel.

**Le calage sur les DJU est un ajustement, pas une prévision.** Les DJU d'une
région sont des moyennes de longues séries ; une année synthétique qui les
retrouve n'a pas pour autant la même distribution de pointes.

Méthode de calage
-----------------
Les DJU sont recalculés sur la série produite avec la **même convention** que
celle annoncée par l'appelant, puis l'amplitude annuelle est corrigée
proportionnellement à l'écart. Deux itérations suffisent sur les cas courants ;
le module **signale** l'écart résiduel au lieu de le taire.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

#: Jours par mois (année non bissextile), pour dater chaque heure.
JOURS_PAR_MOIS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

#: Nombre d'heures d'une année non bissextile.
HEURES_AN = 8760

#: Base de calcul des DJU de chauffage, en °C (convention française usuelle).
BASE_CHAUFFAGE = 18.0

#: Base de calcul des DJU de froid, en °C (convention française usuelle).
BASE_FROID = 18.0


def _jour_depuis_debut(mois, jour):
    """Rang du jour dans l'année (0 = 1er janvier)."""
    if not 1 <= mois <= 12:
        raise ValueError("mois hors de 1-12 : %r" % (mois,))
    if not 1 <= jour <= JOURS_PAR_MOIS[mois - 1]:
        raise ValueError("jour %r invalide pour le mois %r" % (jour, mois))
    return sum(JOURS_PAR_MOIS[:mois - 1]) + jour - 1


@dataclass
class TemperatureExterieure:
    """Année horaire de température extérieure, calée sur Tmin/Tmax et des DJU.

    Paramètres
    ----------
    t_min_hiver_C, t_max_hiver_C : extrêmes de la région en hiver. Le creux
        annuel vaut ``t_min_hiver_C``, et ``t_max_hiver_C`` fixe la douceur des
        journées d'hiver.
    t_min_ete_C, t_max_ete_C : extrêmes de la région en été. Le pic annuel vaut
        ``t_max_ete_C``, et ``t_min_ete_C`` fixe la fraîcheur des nuits d'été.
    dju_chauffage, dju_froid : degrés-jours annuels mesurés de la région, en
        option. Fournis, ils **calent** la série ; absents, la série est
        produite sans contrainte et les DJU sont seulement **calculés**.
    base_chauffage_C, base_froid_C : bases de calcul des DJU (18 °C par défaut).
    graine : graine de la variabilité jour à jour, pour la reproductibilité.

    VALIDATION (partielle)
    ----------------------
    Contre une année météo publiée, DRYCOLD (Denver) du BESTEST (Judkoff &
    Neymark 1995, NREL/TP-472-6231) : entrées tirées du fichier (moyennes des
    minima / maxima journaliers DJF et JJA, DJU base 18 °C 3544 et 517) ->
    DJU retrouvés à 0,3 % et 0,9 %, moyenne annuelle à 0,01 K, moyennes
    mensuelles à 4 K au pire (sans calage : 2,1 K, mais DJU de chauffage
    -12 %). Les facteurs de forme (0,25 / 0,45 de l'amplitude, minimum à
    5 h) restent des hypothèses déclarées : aucune méthode publiée de
    génération n'est reproduite. Test :
    test/Building/test_meteo_synthetique_drycold.py (ignoré sans DRYCOLD.mos).
    """

    t_min_hiver_C: float
    t_max_hiver_C: float
    t_min_ete_C: float
    t_max_ete_C: float
    dju_chauffage: float = None
    dju_froid: float = None
    base_chauffage_C: float = BASE_CHAUFFAGE
    base_froid_C: float = BASE_FROID
    graine: int = 20261128

    t_horaire_C: list = field(default=None, repr=False)
    dju_chauffage_calcule: float = None
    dju_froid_calcule: float = None
    avertissements: list = None
    _iterations: int = 0

    def __post_init__(self):
        self.avertissements = []
        self._verifier()
        self._construire()

    # ------------------------------------------------------------------ #
    def _verifier(self):
        if self.t_min_hiver_C > self.t_max_hiver_C:
            raise ValueError(
                "en hiver, Tmin (%r) doit etre inferieur a Tmax (%r)"
                % (self.t_min_hiver_C, self.t_max_hiver_C))
        if self.t_min_ete_C > self.t_max_ete_C:
            raise ValueError(
                "en ete, Tmin (%r) doit etre inferieur a Tmax (%r)"
                % (self.t_min_ete_C, self.t_max_ete_C))
        if self.t_max_hiver_C > self.t_min_ete_C:
            self.avertissements.append(
                "Tmax d'hiver (%.1f) superieur a Tmin d'ete (%.1f) : la region "
                "n'a pas de saison marquee, la sinusoiide annuelle est plate"
                % (self.t_max_hiver_C, self.t_min_ete_C))
        for nom, valeur in (("dju_chauffage", self.dju_chauffage),
                            ("dju_froid", self.dju_froid)):
            if valeur is not None and valeur < 0:
                raise ValueError("%s negatif (%r)" % (nom, valeur))
        if self.base_chauffage_C <= -50 or self.base_froid_C <= -50:
            raise ValueError("base de DJU invraisemblable")

    # ------------------------------------------------------------------ #
    def _sinus_annuelle(self, jour, amplitude):
        """Composante annuelle au jour donné : creux en janvier, pic en juillet."""
        # le minimum tombe au 15 janvier (jour 14), le maximum 182 jours plus tard
        phase = 2.0 * math.pi * (jour - 14) / 365.0
        return -amplitude * math.cos(phase)

    def _forme_diurne(self, heure):
        """Forme diurne normalisée : -1 a 5 h, +1 vers 15 h.

        Sinusoïde décalée : le minimum thermique précède le lever du soleil
        d'environ une heure, le maximum suit le midi solaire de trois heures.
        """
        return math.sin(2.0 * math.pi * (heure - 9.0) / 24.0)

    def _bruit_journalier(self, jour, amplitude):
        """Variabilité jour à jour, déterministe et reproductible.

        Somme de deux sinusoïdes incommensurables plus un tirage congruentiel :
        c'est un bruit **reproductible** (même graine, même série), pas une
        réalisation aléatoire. Il casse la régularité de la sinusoïde sans
        introduire de saisonnalité parasite.
        """
        x = (jour * 1103515245 + self.graine * 12345) & 0x7FFFFFFF
        u = (x / float(0x7FFFFFFF)) - 0.5              # [-0,5 ; 0,5]
        v = 0.3 * math.sin(2.0 * math.pi * jour / 3.7)
        return amplitude * (0.6 * u + 0.4 * v)

    # ------------------------------------------------------------------ #
    def _construire(self):
        """Construit l'année horaire, puis cale l'amplitude sur les DJU."""
        # Températures moyennes de chaque saison. Tmin/Tmax de l'appelant sont
        # les EXTREMES ANNUELS de la region (le creux de janvier, le pic de
        # juillet) : ils ne donnent pas l'amplitude DIURNE, qui est plus faible.
        tmoy_hiver = 0.5 * (self.t_min_hiver_C + self.t_max_hiver_C)
        tmoy_ete = 0.5 * (self.t_min_ete_C + self.t_max_ete_C)
        self._tmoy = 0.5 * (tmoy_hiver + tmoy_ete)
        self._amplitude_annuelle = 0.5 * (tmoy_ete - tmoy_hiver)

        # Amplitude diurne : une fraction de l'amplitude annuelle, plus faible
        # en hiver (couverture nuageuse) qu'en ete (ciel clair). Le facteur 0,35
        # est une HYPOTHESE DE FORME, nommee et non cachee : elle est ajustable
        # par l'appelant et ne pretend pas sortir d'un ouvrage.
        self._amplitude_diurne_hiver = 0.25 * self._amplitude_annuelle
        self._amplitude_diurne_ete = 0.45 * self._amplitude_annuelle

        # le calage agit sur l'amplitude annuelle ET sur la moyenne
        amplitude = self._amplitude_annuelle
        moyenne = self._tmoy
        for iteration in range(6):
            self._iterations = iteration + 1
            self._serie = self._generer(amplitude, moyenne)
            # le recalage sur les extremes fait partie du modele : il doit
            # s'appliquer AVANT de mesurer les DJU, sinon le calage ajuste une
            # serie que l'on deforme ensuite
            self._post_traiter_extremes()
            self.dju_chauffage_calcule, self.dju_froid_calcule = self._dju()
            if self.dju_chauffage is None and self.dju_froid is None:
                break
            if not self._ecart_significatif():
                break
            amplitude, moyenne = self._corriger(amplitude, moyenne)

        if self._ecart_significatif() and (
                self.dju_chauffage is not None or self.dju_froid is not None):
            self.avertissements.append(
                "calage sur les DJU non converge : chauffage %s, froid %s"
                % (self._ecart_texte(self.dju_chauffage, self.dju_chauffage_calcule),
                   self._ecart_texte(self.dju_froid, self.dju_froid_calcule)))

        self.t_horaire_C = [round(t, 2) for t in self._serie]
        self._controles_finaux()


    # ------------------------------------------------------------------ #
    def _generer(self, amplitude_annuelle, moyenne):
        """Parcourt les 8 760 heures et rend la série correspondante."""
        serie = []
        for mois in range(1, 13):
            for jour in range(1, JOURS_PAR_MOIS[mois - 1] + 1):
                rang = _jour_depuis_debut(mois, jour)
                # ponderation ete/hiver : 0 en hiver (jour 14), 1 en ete (jour 196)
                poids_ete = 0.5 * (1.0 - math.cos(
                    2.0 * math.pi * (rang - 14) / 365.0))
                amplitude_diurne = (self._amplitude_diurne_hiver
                                    + poids_ete * (self._amplitude_diurne_ete
                                                   - self._amplitude_diurne_hiver))
                tmoy = (moyenne
                        + self._sinus_annuelle(rang, amplitude_annuelle)
                        + self._bruit_journalier(rang, 0.30 * amplitude_annuelle))
                for heure in range(24):
                    serie.append(tmoy + amplitude_diurne * self._forme_diurne(heure))
        if len(serie) != HEURES_AN:
            raise AssertionError("serie de %d heures au lieu de %d"
                                 % (len(serie), HEURES_AN))
        return serie


    def _dju(self):
        """DJU de chauffage et de froid de la série, par degré-heure sur 24.

        Convention : pour chaque heure, l'écart à la base est compté s'il est
        positif, puis divisé par 24. C'est la définition des DJU horaires, qui
        redonne les DJU journaliers classiques quand la température est
        constante sur la journée.
        """
        dju_c = sum(max(0.0, self.base_chauffage_C - t) for t in self._serie) / 24.0
        dju_f = sum(max(0.0, t - self.base_froid_C) for t in self._serie) / 24.0
        return dju_c, dju_f

    @staticmethod
    def _ecart_texte(attendu, calcule):
        if attendu is None:
            return "non demande"
        if not calcule:
            return "demande %.0f, calcule 0" % attendu
        return "demande %.0f, calcule %.0f (%+.1f %%)" % (
            attendu, calcule, 100.0 * (calcule / attendu - 1.0))

    def _ecart_significatif(self, tolerance=0.01):
        """Vrai si un DJU demandé s'écarte de plus de 1 % du calculé."""
        for attendu, calcule in ((self.dju_chauffage, self.dju_chauffage_calcule),
                                 (self.dju_froid, self.dju_froid_calcule)):
            if attendu is None:
                continue
            if attendu == 0:
                continue
            if abs(calcule / attendu - 1.0) > tolerance:
                return True
        return False

    def _corriger(self, amplitude, moyenne):
        """Corrige moyenne et amplitude annuelles pour rapprocher les DJU.

        Les deux DJU dépendent des deux leviers, et en sens opposés :

        * **baisser la moyenne** augmente les DJU de chauffage et diminue ceux
          de froid ;
        * **augmenter l'amplitude** augmente les deux.

        On estime donc la sensibilité de chaque DJU à chaque levier par
        **différences finies** autour du point courant, puis on résout le
        système linéaire 2x2. C'est plus coûteux (deux séries de plus par
        itération) mais cela converge là où une correction découplée oscille.
        """
        ecart_c = ecart_f = None
        if self.dju_chauffage and self.dju_chauffage_calcule:
            ecart_c = self.dju_chauffage - self.dju_chauffage_calcule
        if self.dju_froid and self.dju_froid_calcule:
            ecart_f = self.dju_froid - self.dju_froid_calcule

        if ecart_c is None and ecart_f is None:
            return amplitude, moyenne

        # sensibilites par differences finies
        da = max(0.5, 0.05 * amplitude)
        dm = 0.5
        c_a, f_a = self._dju_de(self._generer(amplitude + da, moyenne))
        c_m, f_m = self._dju_de(self._generer(amplitude, moyenne + dm))
        dc, df = self.dju_chauffage_calcule, self.dju_froid_calcule
        j11, j21 = (c_a - dc) / da, (f_a - df) / da
        j12, j22 = (c_m - dc) / dm, (f_m - df) / dm

        # second membre : on ne corrige qu'a 70 % par iteration
        b1 = 0.7 * (ecart_c if ecart_c is not None else 0.0)
        b2 = 0.7 * (ecart_f if ecart_f is not None else 0.0)

        det = j11 * j22 - j12 * j21
        if abs(det) < 1e-9:
            return amplitude, moyenne
        d_amplitude = (b1 * j22 - b2 * j12) / det
        d_moyenne = (j11 * b2 - j21 * b1) / det

        # bornes : une iteration ne doit pas doubler la saisonnalite
        d_amplitude = max(-0.4 * amplitude, min(0.4 * amplitude, d_amplitude))
        d_moyenne = max(-4.0, min(4.0, d_moyenne))
        return (max(0.5, amplitude + d_amplitude),
                moyenne + d_moyenne)

    def _dju_de(self, serie):
        """DJU de chauffage et de froid d'une série donnée."""
        dju_c = sum(max(0.0, self.base_chauffage_C - t) for t in serie) / 24.0
        dju_f = sum(max(0.0, t - self.base_froid_C) for t in serie) / 24.0
        return dju_c, dju_f



    # ------------------------------------------------------------------ #
    def _post_traiter_extremes(self):
        """Ne fait RIEN : la série est représentative, pas extrême.

        **Décision mesurée, et le pourquoi.** J'ai tenté deux recalages pour
        forcer la série à toucher exactement ``t_min_hiver_C`` et
        ``t_max_ete_C`` :

        * un **étirement linéaire** par moitié (facteurs 1,37 en bas et 1,23 en
          haut) : il écrase la saisonnalité — janvier sortait à −1,2 °C de
          maximum et juillet à 22,6 °C de minimum ;
        * un **décalage additif** progressif : il fait descendre janvier à
          −12,4 °C, SOUS le minimum annoncé, parce qu'il déplace toutes les
          heures froides, pas seulement l'heure extrême.

        Les deux déforment le profil diurne et rendent le calage sur les DJU
        impossible (mesuré : 3 963 DJU demandés 2 300). Ils sont donc **retirés**.

        ``t_min_hiver_C`` et ``t_max_ete_C`` sont des extrêmes de **longues
        séries** ; une année synthétique qui reproduit leur statistique n'a
        aucune raison de les toucher. Ce que la classe garantit, c'est la
        **moyenne saisonnière** et les **DJU**, pas la pointe absolue. Un
        dimensionnement de puissance sur la pointe demande le Tmin de la
        station, pas cette série.
        """
        self._recalage = None



    def _controles_finaux(self):
        """Vérifie la cohérence de la série produite."""
        mini, maxi = min(self._serie), max(self._serie)
        if mini > self.t_min_hiver_C + 3.0 or maxi < self.t_max_ete_C - 3.0:
            self.avertissements.append(
                "la serie ne touche pas les extremes annonces (min %.1f pour "
                "Tmin %.1f, max %.1f pour Tmax %.1f) : c'est attendu pour une "
                "annee synthetique, qui reproduit la statistique et non la "
                "pointe. Pour dimensionner sur la pointe, utiliser le Tmin de "
                "la station." % (mini, self.t_min_hiver_C, maxi, self.t_max_ete_C))




    @property
    def demi_amplitude_annuelle(self):
        """Amplitude annuelle effectivement retenue après calage, en K."""
        return self._amplitude_annuelle if self._iterations <= 1 else None

    def temperature(self, heure_de_l_annee):
        """Température à une heure donnée de l'année (0 = 1er janvier, 0 h)."""
        if not 0 <= heure_de_l_annee < HEURES_AN:
            raise ValueError(
                "heure hors de [0 ; %d[ : %r" % (HEURES_AN, heure_de_l_annee))
        return self.t_horaire_C[heure_de_l_annee]

    def jour(self, rang_jour):
        """Les 24 températures horaires d'un jour (0 = 1er janvier)."""
        if not 0 <= rang_jour < 365:
            raise ValueError("jour hors de [0 ; 365[ : %r" % (rang_jour,))
        debut = rang_jour * 24
        return self.t_horaire_C[debut:debut + 24]

    def resume(self):
        """Minima, maxima et DJU de la série, en dict (pour un afficheur)."""
        return {
            'T_min_C': min(self.t_horaire_C),
            'T_max_C': max(self.t_horaire_C),
            'T_moy_C': sum(self.t_horaire_C) / HEURES_AN,
            'DJU_chauffage': self.dju_chauffage_calcule,
            'DJU_froid': self.dju_froid_calcule,
            'iterations_calage': self._iterations,
            'avertissements': list(self.avertissements),
        }





# =========================================================================== #
# Autres sources : historique Meteociel, temps reel OpenWeatherMap
# =========================================================================== #
#
# Le noeud « Température extérieure » de PyqtSimulator propose trois sources
# au choix : le profil fictif ci-dessus, l'historique OBSERVÉ d'une station
# Meteociel (une année horaire), et la valeur temps réel d'OpenWeatherMap.
# Seules les deux premières donnent une année horaire ; le temps réel ne donne
# qu'une température instantanée.

#: Part maximale d'heures reconstituées par interpolation dans une année
#: d'observations. Au-delà, la série est refusée plutôt que fabriquée.
PART_MAX_INTERPOLEE = 0.10


def serie_annuelle_depuis_observations(observations, annee):
    """Année horaire (8 760 valeurs) depuis des observations datées.

    * ``observations`` : itérable de ``(datetime, temperature_C)``, à pas
      quelconque (Meteociel publie souvent à l'heure, parfois à la
      demi-heure, avec des trous) ;
    * chaque heure de l'année reçoit la moyenne des observations de cette
      heure ; une heure sans observation est **interpolée** linéairement
      entre ses voisines connues (ou prolongée en début / fin d'année) ;
    * le 29 février d'une année bissextile est retiré : la série a toujours
      8 760 valeurs, alignée sur le profil fictif.

    Rend ``(serie, nombre_d_heures_interpolees)``. Lève ``ValueError`` si plus
    de ``PART_MAX_INTERPOLEE`` des heures manquent : une année trouée n'est
    pas complétée en silence.
    """
    from datetime import datetime, timedelta

    debut = datetime(annee, 1, 1)
    sommes = {}
    for date, temperature in observations:
        if temperature is None:
            continue
        try:
            t = float(temperature)
        except (TypeError, ValueError):
            continue
        if math.isnan(t):
            continue
        if date.year != annee or (date.month == 2 and date.day == 29):
            continue
        rang = int((date - debut).total_seconds() // 3600)
        if date.month > 2 and annee % 4 == 0 and (
                annee % 100 != 0 or annee % 400 == 0):
            rang -= 24          # 29 fevrier retire
        if 0 <= rang < HEURES_AN:
            s, n = sommes.get(rang, (0.0, 0))
            sommes[rang] = (s + t, n + 1)
    if not sommes:
        raise ValueError("aucune observation exploitable pour %d" % annee)

    serie = [None] * HEURES_AN
    for rang, (s, n) in sommes.items():
        serie[rang] = s / n
    connus = sorted(sommes)
    manquantes = HEURES_AN - len(connus)
    if manquantes > PART_MAX_INTERPOLEE * HEURES_AN:
        raise ValueError(
            "annee %d : %d heures sans observation sur %d (%.0f %%), plus de "
            "%.0f %% : serie refusee plutot que fabriquee"
            % (annee, manquantes, HEURES_AN, 100.0 * manquantes / HEURES_AN,
               100.0 * PART_MAX_INTERPOLEE))
    # interpolation lineaire entre heures connues, prolongement aux bords
    for h in range(connus[0]):
        serie[h] = serie[connus[0]]
    for h in range(connus[-1] + 1, HEURES_AN):
        serie[h] = serie[connus[-1]]
    for a, b in zip(connus, connus[1:]):
        if b - a > 1:
            for h in range(a + 1, b):
                serie[h] = serie[a] + (serie[b] - serie[a]) * (h - a) / (b - a)
    return serie, manquantes


def dossier_cache_meteo():
    """Dossier de cache des séries téléchargées (``~/.energysystemmodels/meteo``)."""
    import os
    dossier = os.path.join(os.path.expanduser("~"), ".energysystemmodels", "meteo")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def serie_meteociel(code_station, annee, dossier_cache=None, telecharger=None):
    """Année horaire observée d'une station Meteociel (8 760 valeurs, °C).

    Le téléchargement (365 pages) est long : la série est mise en **cache**
    (``<dossier_cache>/meteociel_<station>_<annee>.csv``) et relue ensuite
    sans réseau. ``telecharger(code, annee)`` remplace la récupération
    réseau (tests) ; il rend des ``(datetime, temperature_C)``.

    Rend ``(serie, heures_interpolees)``.
    """
    import csv
    import os

    dossier = dossier_cache or dossier_cache_meteo()
    chemin = os.path.join(dossier, "meteociel_%s_%d.csv" % (code_station, annee))
    if os.path.exists(chemin):
        with open(chemin, newline="", encoding="utf-8") as f:
            lignes = list(csv.reader(f))
        serie = [float(v) for v in lignes[1][1:]] if lignes[0][0] == "serie" else None
        interpolees = int(lignes[0][1]) if serie else 0
        if serie and len(serie) == HEURES_AN:
            return serie, interpolees

    if telecharger is None:
        telecharger = _observations_meteociel
    observations = telecharger(code_station, annee)
    serie, interpolees = serie_annuelle_depuis_observations(observations, annee)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        ecrit = csv.writer(f)
        ecrit.writerow(["serie", interpolees])
        ecrit.writerow(["t_C"] + ["%.3f" % v for v in serie])
    return serie, interpolees


def _observations_meteociel(code_station, annee):
    """Observations horaires d'une année, lues sur meteociel.fr (réseau)."""
    from datetime import datetime

    from MeteoCiel.MeteoCiel_Scraping import MeteoCiel_histoScraping
    df_histo = MeteoCiel_histoScraping(
        code_station, datetime(annee, 1, 1), datetime(annee + 1, 1, 1))[0]
    colonne = next(c for c in df_histo.columns
                   if str(c).startswith("Temp"))
    return [(date.to_pydatetime() if hasattr(date, "to_pydatetime") else date,
             valeur) for date, valeur in df_histo[colonne].items()]


def temperature_temps_reel(latitude, longitude):
    """Température extérieure instantanée (°C) d'OpenWeatherMap (réseau)."""
    from OpenWeatherMap import OpenWeatherMap_call_location
    df = OpenWeatherMap_call_location.API_call_location(str(latitude), str(longitude))
    return float(df["T(°C)"].iloc[0])


# ---------------------------------------------------------------------------
# Météo horaire complète (fichier EPW) : la SEULE porte d'entrée des fichiers
# ---------------------------------------------------------------------------
# Séparation des rôles (2026-12-25) : la lecture d'un fichier météo est ici ;
# ``Building.BuildingRC`` et ``Building.avant_projet`` reçoivent la météo en
# ARGUMENT (un ``DataFrame`` et un site, ou une :class:`MeteoHoraire`) et
# n'ouvrent aucun fichier.

def lire_meteo_epw(chemin):
    """``(donnees horaires, site)`` d'un fichier EPW, par ``pvlib``.

    ``chemin`` : chemin du fichier, ou tampon texte déjà ouvert. Fonction
    déplacée telle quelle de ``Building.avant_projet`` (qui en garde le nom)."""
    import pvlib

    donnees, site = pvlib.iotools.read_epw(chemin)
    if len(donnees) not in (8760, 8784):
        raise ValueError("meteo : %d heures, une annee horaire attendue"
                         % len(donnees))
    return donnees, site


class MeteoHoraire:
    """Année météo horaire complète, telle que la transmet un nœud météo.

    Porte ce que le bâtiment lit dans une météo : ``donnees`` (``DataFrame``
    horaire à index daté et fuseau, colonnes ``pvlib`` : ``temp_air`` °C,
    ``ghi``, ``dni``, ``dhi``, ``ghi_infrared`` W/m², ``relative_humidity`` %,
    ``wind_speed`` m/s...) et ``site`` (``latitude``, ``longitude``,
    ``altitude``, ``TZ``, ``city``...). Aucune valeur n'est modifiée ni
    recalculée : c'est le résultat du lecteur, rangé dans un objet."""

    def __init__(self, donnees, site, origine=""):
        for colonne in ("temp_air", "ghi", "dni", "dhi"):
            if colonne not in donnees.columns:
                raise ValueError("meteo horaire : colonne %r absente" % colonne)
        for cle in ("latitude", "longitude", "altitude"):
            if cle not in site:
                raise ValueError("meteo horaire : %r absent du site" % cle)
        self.donnees = donnees
        self.site = site
        self.origine = origine
        self._empreinte = None

    @classmethod
    def depuis_epw(cls, chemin, origine=""):
        """La météo d'un fichier EPW (chemin ou tampon texte)."""
        donnees, site = lire_meteo_epw(chemin)
        return cls(donnees, site, origine or str(site.get("city", "")))

    def __len__(self):
        return len(self.donnees)

    latitude_deg = property(lambda self: float(self.site["latitude"]))
    longitude_deg = property(lambda self: float(self.site["longitude"]))
    altitude_m = property(lambda self: float(self.site["altitude"]))
    fuseau_h = property(lambda self: float(self.site.get("TZ", 0.0)))
    ville = property(lambda self: str(self.site.get("city", "")))

    def empreinte(self):
        """Empreinte du contenu (dates, valeurs, site) : deux météos de même
        empreinte donnent le même calcul. Calculée une fois."""
        if self._empreinte is None:
            import hashlib

            h = hashlib.sha1()
            h.update(repr(sorted((str(k), repr(v))
                                 for k, v in self.site.items())).encode())
            h.update(str(self.donnees.index.tz).encode())
            h.update(self.donnees.index.asi8.tobytes())
            for colonne in sorted(str(c) for c in self.donnees.columns):
                serie = self.donnees[colonne]
                h.update(colonne.encode())
                try:
                    h.update(serie.to_numpy(dtype=float).tobytes())
                except (TypeError, ValueError):
                    h.update(repr(serie.tolist()).encode())
            self._empreinte = h.hexdigest()
        return self._empreinte


#: Année météo d'ESSAI livrée avec la librairie : FABRIQUÉE (aucune mesure),
#: pour faire tourner un exemple sans réseau. Voir ``chemin_annee_essai``.
FICHIER_ANNEE_ESSAI = "annee_essai.epw.gz"


def chemin_annee_essai():
    """Chemin de l'année météo d'essai livrée avec la librairie.

    FICHIER FABRIQUÉ, AUCUNE MESURE : point fictif à 46° N, 2° E, 200 m ;
    température en double sinusoïde (annuelle et diurne), rayonnement global
    de ciel clair (Haurwitz) atténué par une nébulosité périodique, partagé
    en direct et diffus par la corrélation d'Erbs. Il sert à faire tourner un
    exemple hors ligne, pas à dimensionner. Fabriqué par
    ``tools/meteo_essai/fabriquer_annee_essai.py`` (sortie reproductible)."""
    import os
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "donnees_meteo", FICHIER_ANNEE_ESSAI)
