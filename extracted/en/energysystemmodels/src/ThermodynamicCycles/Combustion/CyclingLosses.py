"""Pertes de cycle d'une chaudiere : refroidissement a l'arret et balayages.

Les pertes en regime etabli (EN 12952-15 / EN 12953-11) sont calculees par les
classes `*_Boiler_Efficiency`. Ce module ajoute les pertes qui apparaissent des
que la chaudiere s'arrete et redemarre : les balayages de securite (pre-purge et
post-purge) et le refroidissement pendant l'arret.

Il ne modifie AUCUNE des classes de chaudiere : il consomme leurs grandeurs.

REFERENCES PUBLIEES (toutes detenues)
-------------------------------------
1. B. M. Gibbs, *Boiler fuel savings by heat recovery and reduced standby
   losses*, Heat Recovery Systems 7(2) (1987) 151-157.
   LE MODELE DE REFROIDISSEMENT EST LE SIEN :
       q(t)  = q1 exp(-t/tau) + qs                          (eq. 2)
       Q1(t) = q1 tau (1 - exp(-t/tau)) + qs t              (eq. 3)
   ou q est un debit de pertes (kW), q1 l'amplitude transitoire et qs la perte
   de tirage permanente. Cas publie p. 156 : rendement 80 %, tau = 1 min,
   purge 0,5 min, retard volet 0,5 min, q1 = 4,5 % et qs = 1,5 % de la
   puissance nominale, sans volet.

2. National Renewable Energy Laboratory, *Minimize Boiler Short Cycling
   Losses*, Steam Tip Sheet #16, DOE/GO-102006-2261 (2006), DOI 10.2172/875599.
   STRUCTURE DU CYCLE : allumage, post-purge, arret, pre-purge, retour au
   fonctionnement. Confirme que l'air de balayage emporte la chaleur de la
   chaudiere et que les pertes fixes sont majorees a charge partielle.

3. A. Fabricius, D. Moelling, M. Taylor, *Impact of Startup Purge Credit on
   Combined Cycle Plant Operation*, ASME Power 2015, DOI 10.1115/power2015-49101.
   REGLE NORMATIVE (NFPA 85, ed. 2011) : le balayage vaut au moins CINQ
   RENOUVELLEMENTS de volume et DUREE >= 5 min ; en pratique 5 a 18 min.
   Cas publie : purge de 16 min faisant chuter l'entree de 450 a 250 degF.

4. M. Tognoli, B. Najafi, F. Rinaldi, *Dynamic modelling and optimal sizing of
   industrial fire-tube boilers for various demand profiles*, Applied Thermal
   Engineering 132 (2018) 341-351. MOTIF : les chaudieres industrielles sont
   souvent surdimensionnees et pilotees en tout-ou-rien (p. 342).
   MODE SIMULATION (`simuler_profil`) : plutot que de deduire la frequence d'une
   charge MOYENNE, on deroule un PROFIL de demande avec une regulation PID (ou
   un tout-ou-rien pur) et on compte les demarrages REELS.
   ⚠️ L'article ne simule que des chaudieres sous PID : il ne compare PAS le PID
   au tout-ou-rien. « Le PID reduit le temps d'arret », ecrit ici jusqu'au
   23/12/2026, venait d'un artefact du modele (VB64), pas de la source.

5. K. J. Astrom, R. D. Bell, *Drum-boiler dynamics*, Automatica 36 (2000)
   363-378, DOI 10.1016/S0005-1098(99)00171-5, tableau 1 : capacite thermique
   du metal (320 J par W nominal sur la P16-G16 de 160 MW), d'ou tau.

6. K. E. Heselton, *Boiler Operator's Handbook*, Fairmont Press (2005).
   CYCLAGE SOUS LA PREMIERE ALLURE, p. 104 : « Whenever the load on a boiler is
   less than that boiler's output at low fire the boiler has to cycle to serve
   the load » ; le pressostat ferme, la chaudiere demarre et sert la charge
   jusqu'a son ouverture. P. 309 : pression d'arret moins differentiel =
   pression de demarrage ; plus le differentiel est large, moins elle demarre.
   P. 310 : en cyclage la chaudiere reste en petite allure. C'est le cycle de
   `energie_differentiel_kWh`. Aucun cas chiffre : le compte de cycles est
   verifie sur le bilan d'energie, pas sur une mesure publiee.

CE QUE LE MODULE NE FAIT PAS : il ne resout pas la dynamique de pression ni le
bilan thermique du corps de chaudiere ; la simulation du profil applique le
modele de pertes de Gibbs a des durees d'arret REELLES, sans calculer la
temperature instantanee de l'eau. Les constantes du PID sont des valeurs de
depart a ajuster sur une installation.
"""
import math
import warnings

import numpy as np
import pandas as pd

from ThermodynamicCycles.results_frame import with_timestamp


#: Regle NFPA 85 telle que citee par Fabricius (2015).
RENOUVELLEMENTS_MIN = 5.0
DUREE_MIN_S = 300.0


#: Nombre maximal de sous-pas par point de profil en regulation PID.
SOUS_PAS_MAX = 200

#: Module au-dela duquel un mode alterne de la boucle PID est juge oscillant.
#: Choix numerique, sans source : au reglage de reference (Kp = 1,5, pas = 60 s
#: = inertie) il vaut 0,61 et la simulation ne bat pas ; a 1 elle diverge.
MODE_ALTERNE_MAX = 0.7


class DemandeNonFournieWarning(RuntimeWarning):
    """Une partie de la demande tombe pendant un arret et n'est pas fournie.

    Sous la premiere allure la chaudiere cycle ; sans `energie_differentiel_kWh`
    le modele ne peut pas compter ces cycles : il la laisse a l'arret, retire
    la chaleur manquante de `utile_kWh` et la publie (`non_fournie_kWh`).
    """


class CreditThermiqueHorsNormeWarning(RuntimeWarning):
    """Credit thermique en tubes de fumee : EN 12953-11 demande de l'ignorer.

    § 8.4.3, lu sur le texte le 2026-12-05 : « Les credits thermiques, c'est-a-
    dire les quantites d'energie autres que l'energie chimique (voir 8.4.2),
    doivent etre negliges. » Or EN 12952-15 (tubes d'eau) les ADMET
    explicitement (§ 8.3.2.3, eq. 8.3-17) : c'est donc le TYPE de chaudiere
    qui decide, et seule la voie tubes de fumee est hors norme.

    On avertit sans refuser : un utilisateur peut avoir une raison (recyclage
    de vapeur de pulverisation, par exemple) et le chiffre reste utile. Mais
    il doit savoir que le rendement publie n'est alors pas au sens de
    EN 12953-11.
    """


class RendementPCSImpossibleError(ValueError):
    """Rendement au PCS superieur a 100 %, donc impossible.

    Le rendement au PCI peut legitimement depasser 100 % pour une chaudiere a
    condensation : le PCI ignore la chaleur latente des fumees, que le
    condenseur recupere, et c'est ainsi que les constructeurs annoncent des
    chaudieres « 109 % PCI ». Il ne signale donc AUCUNE anomalie.

    Le rendement au PCS, lui, ne peut pas depasser 100 % : le PCS contient
    deja toute la chaleur recuperable du combustible, y compris la latente. Un
    PCS > 100 % veut dire que la chaleur utile excede ce que le combustible
    contient -- une erreur d'entree, pas un modele.

    Leve par les trois classes de chaudiere (invariant n°2 du depot : refuser,
    pas publier en silence une valeur impossible).
    """


class Object:
    """Pertes de cycle : balayage, refroidissement, rendement corrige.

    VALIDATION (test/Combustion/test_cycling_losses.py ; état au 25/12/2026, VB177)
    * B. M. Gibbs, Heat Recovery Systems 7(2), 1987 (``gibbs_1987``), éq. 3 p. 155 et jeu de données de
      la p. 156 (rendement 80 %, constante de temps 1 min, purge 0,5 min, q1 = 4,5 % et qs = 1,5 % de la
      puissance nominale) : la chaleur emportée par un balayage est celle de l'éq. 3, à la précision de
      la machine ; sur une heure d'arrêt, 56 700 kJ, dont 5 % de terme transitoire (éq. 4).
      C'est une vérification de la RELATION, pas d'un résultat publié.
    * NREL, Steam Tip Sheet #16, 2006 (``nrel_2006_steam_tip_16``), p. 1 : une perte fixe de 1 % à pleine
      charge devient 2 % à mi-charge et 4 % au quart ; retrouvé à 1e-6 avec ``NG_Boiler_Efficiency``.
    AUCUN RÉSULTAT CHIFFRÉ PUBLIÉ N'EST REJOUÉ, et aucun ne peut l'être avec cette classe :
    * les économies publiées par Gibbs p. 156-157 (5,5 % pour 12 h de marche, 1,7 % pour 24 h, 5,9 %
      lus sur ses figures 5 et 6, 11,04 % dans son exemple) sont celles d'un VOLET de fumées (éq. 5 à
      10, pertes avec volet 0,5 % et retard 0,5 min), que la classe ne modélise pas ;
    * l'exemple du NREL (chaudière de 1 500 hp à 72,7 % remplacée par 600 hp à 78,8 % : 7,7 % de
      combustible) part de deux rendements de cycle DONNÉS ; il vérifie 1 − E1/E2, pas un modèle de pertes.
    Une validation chiffrée demande un essai publié donnant fréquence de cycles, durées de balayage et
    rendement saisonnier mesuré.
    """

    CONFIGURABLE_INPUTS = (
        'puissance_nominale_kW', 'charge_moyenne_kW', 'type_bruteur',
        'p_min_fraction', 'p_max_fraction', 't_purge_s', 'volume_foyer_m3',
        'debit_air_balayage_m3s', 'tau_refroidissement_s', 'q1_fraction',
        'qs_fraction', 'heures_service_par_jour', 'rendement_etabli',
        'duree_cycle_s', 'temporisation_min_s',
        'profil_demande', 'pas_profil_s', 'regulation_pid', 'Kp_pid',
        'Ki_pid', 'Kd_pid', 'inertie_s', 'arret_automatique',
        'energie_differentiel_kWh', 'methode_profil',
    )

    INTERFACE = {'titre': "Pertes de cycle d'une chaudière (balayage, refroidissement à l'arrêt)", 'entrees': [], 'sorties': [], 'parametres': [{'k': 'puissance_nominale_kW', 'l': 'Puissance nominale', 'u': 'kW', 'defaut': 1000.0}, {'k': 'charge_moyenne_kW', 'l': 'Charge moyenne demandée', 'u': 'kW', 'defaut': 300.0}, {'k': 'rendement_etabli', 'l': 'Rendement établi (EN 12952-15)', 'u': '', 'defaut': 0.8}, {'k': 'type_bruteur', 'l': 'Type de brûleur (2_allures, modulant, micromodulant)', 'u': '', 'defaut': '2_allures'}, {'k': 'p_min_fraction', 'l': 'Puissance minimale du brûleur (fraction du nominal)', 'u': '', 'defaut': 0.6}, {'k': 'cycles_par_heure', 'l': 'Cycles par heure mesurés', 'u': '1/h', 'defaut': 4.0}, {'k': 't_purge_s', 'l': 'Durée de pré-balayage', 'u': 's', 'defaut': 300.0}, {'k': 'heures_service_par_jour', 'l': 'Heures de service par jour', 'u': 'h/j', 'defaut': 24.0}], 'choix': [{'k': 'appliquer_regle_nfpa', 'l': 'Appliquer la règle NFPA 85 (≥ 5 min)', 'options': [True, False], 'defaut': True}, {'k': 'regulation_pid', 'l': 'Régulation PID (sinon tout-ou-rien)', 'options': [True, False], 'defaut': True}], 'resultats': [{'k': 'df', 'l': 'Bilan des pertes de cycle (cycles/h, pertes kWh/j, rendement corrigé)', 'u': ''}, {'k': 'cycles_par_heure_simule', 'l': 'Cycles par heure simulés', 'u': '1/h'}, {'k': 'simulation_resume', 'l': 'Résumé de la simulation de profil', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        # ---- Chaudiere ----
        self.puissance_nominale_kW = 1000.0
        self.charge_moyenne_kW = 300.0      # charge reellement demandee
        self.rendement_etabli = 0.80        # EN 12952-15, sans pertes de cycle

        # ---- Bruteur ----
        # '2_allures', 'modulant', 'micromodulant'
        self.type_bruteur = '2_allures'
        self.p_min_fraction = 0.60          # 1re allure (2 allures)
        self.p_max_fraction = 1.00
        # modulant : 0.20 / micromodulant : 0.05
        self.temporisation_min_s = 0.0      # anti-court-cycle constructeur

        # Frequence d'arret/demarrage. None (defaut) : on la DEDUIT de la
        # charge et du type de bruteur. Une valeur, meme 0.0, fait foi : c'est
        # la mesure de terrain, qui prime sur toute deduction.
        self.cycles_par_heure = None
        #: frequence mesuree sur `profil_demande` par le dernier calculate()
        #: (sortie, jamais une entree).
        self.cycles_par_heure_simule = None

        # ---- Balayage (pre-purge / post-purge) ----
        self.volume_foyer_m3 = None         # si connu : regle des 5 volumes
        self.debit_air_balayage_m3s = None  # m3/s a l'air ambiant
        self.t_purge_s = 300.0              # defaut NFPA 85 : 5 min
        # Appliquer la regle NFPA 85 (>= 5 min). False = duree saisie brute,
        # pour reproduire un cas publie anterieur a la regle (Gibbs 1987).
        self.appliquer_regle_nfpa = True

        # ---- Refroidissement a l'arret (Gibbs eq. 2 et 3) ----
        self.tau_refroidissement_s = 60.0   # cas publie Gibbs : 1 min
        self.q1_fraction = 0.045            # perte initiale, 4,5 % du nominal
        self.qs_fraction = 0.015            # perte de tirage, 1,5 %

        # ---- Exploitation ----
        self.heures_service_par_jour = 24.0
        self.duree_cycle_s = 7200.0         # 2 h d'observation (pour cycles/h)

        # ---- Mode simulation (Tognoli 2018) ----
        # Profil de demande en fraction du nominal, a pas constant.
        self.profil_demande = None          # list[float] | None
        self.pas_profil_s = 60.0            # duree d'un point du profil
        # Regulation : True = PID sur la demande, False = tout-ou-rien pur.
        self.regulation_pid = True
        self.Kp_pid = 1.5                   # sortie en fraction nominale
        self.Ki_pid = 2.0e-3                # par seconde : ~0,12 par minute
        self.Kd_pid = 0.0
        # Reglage de reference, conserve a part : une classe appelante qui ne
        # regle rien (None) doit heriter de CECI et non d'un float(None).
        self.Kp_pid_reference = self.Kp_pid
        self.Ki_pid_reference = self.Ki_pid
        self.Kd_pid_reference = self.Kd_pid
        self.inertie_s = 120.0              # constante de temps de la reponse
        self.arret_automatique = True       # autoriser la coupure sous p_min
        # Chaleur emmagasinee entre la pression (ou temperature) de demarrage
        # et celle d'arret : capacite thermique x differentiel. DONNEE
        # d'installation, sans defaut : None = cycles sous p_min non comptes.
        self.energie_differentiel_kWh = None
        # 'corrigee' (defaut) ou 'historique' : calcul d'avant le 23/12/2026,
        # au bit pres (VB64 ; ses defauts sont decrits dans simuler_profil).
        self.methode_profil = 'corrigee'
        # Bilan du profil ramene a la journee, pose par calculate().
        self._profil_jour = None

        # Resultat de la simulation
        self.simulation_resume = None

        self.df = None

    # ------------------------------------------------------------------
    # 1. Balayage : duree et perte
    # ------------------------------------------------------------------
    def duree_balayage_s(self):
        """Duree du pre-purge, regle NFPA 85 (Fabricius 2015, p. 1).

        Le balayage vaut au moins cinq renouvellements du volume du foyer ET
        une duree minimale de 5 min. Si le volume et le debit d'air sont
        connus, la regle des renouvellements s'applique ; sinon seule la duree
        minimale est retenue.

        `appliquer_regle_nfpa = False` rend la duree saisie telle quelle : c'est
        indispensable pour reproduire un cas publie anterieur (Gibbs 1987
        purgeait 0,5 min), sans quoi on ne comparerait pas au meme cas.
        """
        duree = (max(self.t_purge_s, DUREE_MIN_S) if self.appliquer_regle_nfpa
                 else max(self.t_purge_s, 1.0))
        if self.volume_foyer_m3 and self.debit_air_balayage_m3s:
            par_volume = (RENOUVELLEMENTS_MIN * self.volume_foyer_m3
                          / self.debit_air_balayage_m3s)
            duree = max(duree, par_volume)
        return duree

    def chaleur_emportee_balayage_kJ(self):
        """Chaleur retiree par un balayage, en kJ (Gibbs eq. 3, t = purge).

        L'air entre a la temperature ambiante et ressort chauffe par le corps
        de chaudiere : c'est la perte de veille de Gibbs (eq. 2) integree sur
        la duree du balayage, q1 exp(-t/tau) + qs.
        """
        t = self.duree_balayage_s()
        q1 = self.q1_fraction * self.puissance_nominale_kW   # kW
        qs = self.qs_fraction * self.puissance_nominale_kW   # kW
        tau = max(self.tau_refroidissement_s, 1e-6)
        energie_kW_s = q1 * tau * (1.0 - math.exp(-t / tau)) + qs * t
        return energie_kW_s                            # kW.s = kJ

    def nombre_balayages_par_demarrage(self):
        """Un pre-purge et un post-purge par cycle (NREL Steam Tip #16)."""
        return 2.0

    # ------------------------------------------------------------------
    # 2. Cycles : combien de fois la chaudiere s'arrete et redemarre
    # ------------------------------------------------------------------
    def fraction_utile(self):
        """Fraction de la puissance nominale reellement demandee."""
        if self.puissance_nominale_kW <= 0.0:
            raise ValueError("puissance_nominale_kW doit etre > 0")
        if self._bilan_profil_actif():
            return self._profil_jour['charge_fraction']
        return max(0.0, min(1.0, self.charge_moyenne_kW
                            / self.puissance_nominale_kW))

    def _bilan_profil_actif(self):
        """Vrai quand calculate() a deroule un profil : ses pertes et sa charge
        font foi, sauf frequence imposee depuis."""
        return self._profil_jour is not None and self.cycles_par_heure is None

    def puissance_minimale_fraction(self):
        """Plus basse puissance tenable sans arret, selon le bruteur.

        '2_allures' : la 1re allure (ex. 60 %) ; 'modulant' : 20 % ;
        'micromodulant' : 5 %. Un bruteur tout-ou-rien ne tient rien en
        dessous de sa 1re allure : il cycle.
        """
        type_ = str(self.type_bruteur).strip().lower()
        if type_ in ('2_allures', '2-allures', 'tout_ou_rien', 'on_off'):
            if self.p_min_fraction is None:
                raise ValueError(
                    "p_min_fraction est None : bruteur a 2 allures sans seuil de "
                    "1re allure. Renseigner la fraction de puissance minimale "
                    "tenable (mesuree, ex. 0,6) ou choisir un type modulant, "
                    "dont le seuil suit la source.")
            return max(0.01, min(1.0, float(self.p_min_fraction)))
        if type_ == 'modulant':
            return 0.20
        if type_ == 'micromodulant':
            return 0.05
        raise ValueError(
            "type_bruteur = %r ; attendu '2_allures', 'modulant' ou "
            "'micromodulant'" % (self.type_bruteur,))

    def nombre_cycles_par_heure(self):
        """Cycles marche/arret par heure.

        Si une frequence est imposee (`cycles_par_heure` non None), c'est elle
        qui fait foi : c'est la mesure de terrain, et elle prime sur toute
        deduction, y compris quand elle vaut zero. Sinon, on la deduit de la
        charge quand elle passe sous la puissance minimale tenable par le
        bruteur.
        """
        if self.cycles_par_heure is not None:
            return float(self.cycles_par_heure)
        # Frequence MESUREE sur le profil par le calcul en cours (calculate()
        # la pose, puis l'efface au calcul suivant) : l'entree
        # `cycles_par_heure` n'est jamais reecrite.
        simulee = getattr(self, 'cycles_par_heure_simule', None)
        if simulee is not None:
            return float(simulee)
        x = self.fraction_utile()
        p_min = self.puissance_minimale_fraction()
        if x <= 0.0 or x >= 1.0:
            return 0.0
        if x >= p_min:
            return 0.0                      # la modulation suffit
        # Ici la charge est SOUS la puissance minimale tenable : la chaudiere
        # cycle forcement. Et ici, `cycles_par_heure` etant None, aucune
        # frequence n'est connue : la deduire de `duree_cycle_s` (reglage par
        # defaut, sans profondeur de modulation) serait une INVENTION. Le
        # nombre d'arrets depend du profil de demande (Tognoli 2018) et de la
        # premiere allure reelle : c'est a l'appelant de le fournir, par une
        # mesure de terrain (`cycles_par_heure`) ou par une simulation
        # (`profil_demande`, qui remplit `cycles_par_heure` avant l'appel).
        raise ValueError(
            "aucune frequence connue : la charge vaut %.1f %% du nominal, sous "
            "la puissance minimale tenable (%.1f %%), donc la chaudiere cycle. "
            "Fournir `cycles_par_heure` (mesure de terrain) ou "
            "`profil_demande` (simulation) : le nombre d'arrets se deduit du "
            "profil, pas de la charge moyenne."
            % (x * 100.0, p_min * 100.0))

    # ------------------------------------------------------------------
    # 3. Bilan : pertes de cycle et rendement corrige
    # ------------------------------------------------------------------
    def perte_balayages_kWh_par_jour(self):
        """Energie emportee par les balayages d'une journee de service."""
        if self._bilan_profil_actif():
            return self._profil_jour['balayages']
        cycles_par_heure = self.nombre_cycles_par_heure()
        n_cycles = cycles_par_heure * self.heures_service_par_jour
        energie_kJ = (n_cycles * self.nombre_balayages_par_demarrage()
                      * self.chaleur_emportee_balayage_kJ())
        return energie_kJ / 3600.0

    def perte_refroidissement_kWh_par_jour(self):
        """Chaleur perdue par la chaudiere entre les cycles (Gibbs eq. 3).

        Pendant l'arret, la chaudiere continue de perdre q1 exp(-t/tau) + qs.
        La duree d'arret par cycle se deduit de la fraction de marche.
        """
        if self._bilan_profil_actif():
            return self._profil_jour['refroidissement']
        cycles_par_heure = self.nombre_cycles_par_heure()
        if cycles_par_heure <= 0.0:
            return 0.0
        n_cycles = cycles_par_heure * self.heures_service_par_jour
        x = self.fraction_utile()
        p_min = self.puissance_minimale_fraction()
        duree_cycle = 3600.0 / cycles_par_heure
        # Le bruteur tourne assez pour delivrer la charge : a la 1re allure
        # tenable au minimum, il couvre x/p_min du cycle. Le reste est arret.
        fraction_marche = min(1.0, x / max(p_min, 1e-9))
        duree_marche = duree_cycle * fraction_marche
        t_arret = max(duree_cycle - duree_marche, 0.0)
        if t_arret <= 0.0:
            return 0.0
        q1 = self.q1_fraction * self.puissance_nominale_kW
        qs = self.qs_fraction * self.puissance_nominale_kW
        tau = max(self.tau_refroidissement_s, 1e-6)
        par_arret = (q1 * tau * (1.0 - math.exp(-t_arret / tau))
                     + qs * t_arret)                       # kJ
        return n_cycles * par_arret / 3600.0

    def rendement_corrige(self):
        """Rendement tenant compte des pertes de cycle (Gibbs eq. 10).

        Le rendement etabli porte sur la chaleur utile ; les pertes de veille
        et de balayage s'ajoutent a l'energie consommee, ce qui degrade le
        rendement global de la journee de service.
        """
        if self._bilan_profil_actif():
            return self._profil_jour['rendement']
        utile_kWh = self.charge_moyenne_kW * self.heures_service_par_jour
        if utile_kWh <= 0.0 or self.rendement_etabli <= 0.0:
            return self.rendement_etabli
        combustible_kWh = utile_kWh / self.rendement_etabli
        pertes = (self.perte_balayages_kWh_par_jour()
                  + self.perte_refroidissement_kWh_par_jour())
        return utile_kWh / (combustible_kWh + pertes)

    # ------------------------------------------------------------------
    # 4. Mode simulation (Tognoli 2018) : profil de demande + regulation
    # ------------------------------------------------------------------
    def simuler_profil(self):
        """Simule un profil de demande et compte les cycles reellement faits.

        Tognoli et al. (2018) montrent que le nombre de cycles d'une chaudiere
        ne se deduit pas de la charge moyenne : il depend du PROFIL. Une heure
        a 10 % du nominal casse une chaudiere a deux allures aussi surement que
        huit points a 30 % ne le feraient pas.

        Le modele est volontairement simple et explicite :

        - la demande est un profil a pas constant (`profil_demande`,
          `pas_profil_s`), en fraction du nominal ;
        - si `regulation_pid`, un PID (Kp, Ki, Kd) vise la demande et sa sortie
          est la consigne de puissance, bornee a [0, 1] ;
        - sans PID, la consigne est tout-ou-rien : le bruleur marche si la
          demande atteint p_min, sinon il coupe. `inertie_s` n'intervient pas :
          c'est la commande qui allume le bruleur, pas la puissance filtree ;
        - avec PID, la puissance delivree suit la consigne avec une inertie du
          premier ordre (`inertie_s`), puis est ramenee a 0 si elle tombe sous
          `p_min_fraction` : le bruleur ne tient pas en dessous, donc il coupe.
          Un pas trop long devant l'inertie fait osciller la boucle : il est
          decoupe en sous-pas (`sous_pas` du resume), et refuse au-dela de
          `SOUS_PAS_MAX` ;
        - une marche ne dure jamais moins que `temporisation_min_s` ;
        - `utile_kWh` ne compte que la demande servie bruleur en marche ; le
          reste est publie dans `non_fournie_kWh` et signale.

        DEMANDE ENTRE 0 ET P_MIN. Une chaudiere reelle alterne marche en petite
        allure et arret (Heselton 2005, p. 104). Avec
        `energie_differentiel_kWh` = E (chaleur stockee entre demarrage et
        arret), le cycle se calcule : marche E/(p_min - x)P, arret E/(xP),
        P puissance nominale, x demande (`_simuler_differentiel`, exact, commun
        aux deux regulations). Sans cette donnee, le nombre de cycles serait une
        invention : la chaudiere reste a l'arret et la chaleur est declaree non
        fournie.

        CORRIGE LE 23/12/2026 (VB64). `methode_profil = 'historique'` rend
        l'ancien calcul : en tout-ou-rien la puissance filtree tendait vers
        p_min sans l'atteindre, et la chaudiere ne redemarrait que par arrondi
        (jamais a 120 s d'inertie) ; toute la demande etait comptee utile ; le
        PID battait (101 demarrages en 280 min a 0,9 constant, inertie 1 s) ;
        calculate() gardait `charge_moyenne_kW` au lieu de la charge du profil.

        Chaque front montant compte un demarrage, avec ses deux balayages
        (pre-purge et post-purge, NREL) et le refroidissement de l'arret qui le
        precede, par Gibbs eq. 3 applique a la duree d'arret REELLE.
        """
        if not self.profil_demande:
            raise ValueError("profil_demande est vide : rien a simuler")
        if self.methode_profil not in ('corrigee', 'historique'):
            raise ValueError("methode_profil = %r ; attendu 'corrigee' ou "
                             "'historique'" % (self.methode_profil,))
        historique = self.methode_profil == 'historique'
        self.simulation_resume = None
        pas = max(float(self.pas_profil_s), 1.0)
        demande = [max(0.0, min(1.0, float(x))) for x in self.profil_demande]
        if not historique and self.energie_differentiel_kWh is not None:
            return self._simuler_differentiel(pas, demande)
        p_min = self.puissance_minimale_fraction()
        tau_in = max(float(self.inertie_s), 1e-6)
        pid, sous_pas = None, 1
        if self.regulation_pid:
            # Les gains valent None tant que l'appelant ne les impose pas : on
            # garde alors ceux du module (reglage de reference des tests), au
            # lieu de convertir None en float et de lever un TypeError obscur.
            from ThermodynamicCycles.Signals.PIDController import Object as PID
            Kp = self.Kp_pid if self.Kp_pid is not None else self.Kp_pid_reference
            Ki = self.Ki_pid if self.Ki_pid is not None else self.Ki_pid_reference
            Kd = self.Kd_pid if self.Kd_pid is not None else self.Kd_pid_reference
            if not historique:
                sous_pas = self._sous_pas_pid(pas, tau_in, float(Kp), float(Ki),
                                              float(Kd))
                if sous_pas > 1:
                    demande = [x for x in demande for _ in range(sous_pas)]
                    pas /= sous_pas
            pid = PID()
            pid.Kp, pid.Ki, pid.Kd, pid.dt = float(Kp), float(Ki), float(Kd), pas
            pid.out_min, pid.out_max = 0.0, 1.0
            pid.preset_output(demande[0])
        u = float(demande[0])
        # La chaudiere est SUPPOSEE en marche au debut du profil : c'est le
        # cas d'une journee type. On n'invente donc pas un premier demarrage
        # que le profil ne contient pas ; l'arret initial est seulement compte
        # comme arret si la chaudiere est vraiment coupee des le depart.
        en_marche = True
        livree = p_min if u >= p_min else u
        t_depuis_front, n_demarrages = 0.0, 0
        temps_arret, arrets, t_arret_en_cours = 0.0, [], pas if not en_marche else 0.0
        servie = []             # demande servie, bruleur en marche
        for consigne in demande:
            if pid is not None:
                pid.setpoint, pid.measurement = consigne, livree
                pid.calculate()
                u = float(pid.output)
            else:
                u = p_min if consigne >= p_min else 0.0
            if pid is None and not historique:
                livree = u      # tout-ou-rien : la commande, sans filtre
            else:
                livree += (u - livree) * (1.0 - math.exp(-pas / tau_in))
            # Un bruteur ne peut PAS tenir entre 0 et p_min : soit il module
            # au-dessus de p_min, soit il est a l'arret. Une livree dans cet
            # intervalle est donc ramenee a 0 : c'est ce qui cree les cycles
            # quand la regulation veut moins que la premiere allure.
            delivre = livree if livree >= p_min else 0.0
            veut_cycle = delivre <= 1e-9
            if pid is not None:
                # la mesure est la puissance REELLEMENT delivree, pas la
                # consigne : sinon l'incrementale de PID garde une memoire
                # qu'aucune chaleur ne justifie.
                pid.measurement = delivre
            if en_marche:
                t_depuis_front += pas
                # La temporisation PROTEGE le bruleur : une marche dure au
                # moins `temporisation_min_s`, meme si la demande est deja
                # retombee. Sans elle, un creneau court ferait un demarrage
                # par creneau.
                if (veut_cycle
                        and t_depuis_front >= float(self.temporisation_min_s)):
                    en_marche = False
                    arrets.append(t_arret_en_cours if t_arret_en_cours else pas)
                    t_arret_en_cours, t_depuis_front = pas, 0.0
                    temps_arret += pas
            else:
                t_arret_en_cours += pas
                temps_arret += pas
                # Le bruleur redemarre quand la DEMANDE est tenable ET que la
                # temporisation est ecoulee : comparer la puissance livree
                # (restee a 0) a p_min ne produirait jamais de redemarrage.
                if (consigne >= p_min and not veut_cycle
                        and t_arret_en_cours >= float(self.temporisation_min_s)):
                    en_marche = True
                    n_demarrages += 1
                    arrets.append(t_arret_en_cours - pas)
                    t_arret_en_cours, t_depuis_front = 0.0, pas
            servie.append(consigne if en_marche else 0.0)
        return self._bilan_simulation(
            pas, demande, n_demarrages, temps_arret, arrets, t_arret_en_cours,
            en_marche, servie=None if historique else servie, sous_pas=sous_pas)

    @staticmethod
    def _sous_pas_pid(pas, tau, Kp, Ki, Kd):
        """Plus petit decoupage du pas qui ne fait pas battre la boucle PID.

        La boucle (puissance filtree du premier ordre, PID lisant la puissance
        du pas precedent) est lineaire : ses modes sont les valeurs propres de
        sa matrice. On exige un pas au plus egal a l'inertie, des modes stables
        et des modes alternes (partie reelle negative) sous MODE_ALTERNE_MAX.
        """
        def stable(dt):
            a = 1.0 - math.exp(-dt / tau)
            d = Kd / dt
            # etat : puissance, integrale de l'erreur, erreur precedente
            m = np.array([[1.0 - a * (1.0 + Kp + Ki * dt + d), a * Ki, -a * d],
                          [-dt, 1.0, 0.0],
                          [-1.0, 0.0, 0.0]])
            if Ki == 0.0:
                m = np.delete(np.delete(m, 1, 0), 1, 1)
            modes = np.linalg.eigvals(m)
            return (max(abs(modes)) < 1.0
                    and all(abs(z) <= MODE_ALTERNE_MAX for z in modes
                            if z.real < 0.0))

        debut = max(1, math.ceil(pas / tau - 1e-9))
        for n in range(debut, SOUS_PAS_MAX + 1):
            if stable(pas / n):
                return n
        raise ValueError(
            "regulation PID : avec pas_profil_s = %g s, inertie_s = %g s, Kp = %g, "
            "Ki = %g et Kd = %g, la boucle oscille meme avec %d sous-pas ; les "
            "demarrages comptes seraient numeriques. Augmenter inertie_s, reduire "
            "pas_profil_s ou les gains, ou choisir regulation_pid = False."
            % (pas, tau, Kp, Ki, Kd, SOUS_PAS_MAX))

    def _simuler_differentiel(self, pas, demande):
        """Cycles sur le differentiel de pression (Heselton 2005, p. 104, 309).

        L'energie stockee E part de 0 (demarrage) et la chaudiere s'arrete a
        `energie_differentiel_kWh`. En marche sous p_min, la petite allure
        remplit le stock de (p_min - x) P ; a l'arret, la demande le vide de
        x P. Au-dessus de p_min la chaudiere suit la demande, stock constant.
        Resolution exacte d'evenement en evenement, sans pas de temps.
        `temporisation_min_s` retarde l'arret (le stock depasse alors le
        differentiel) et le redemarrage (stock vide : demande non fournie).
        """
        capacite = float(self.energie_differentiel_kWh)
        if not capacite > 0.0:
            raise ValueError("energie_differentiel_kWh = %r ; une energie "
                             "strictement positive est attendue"
                             % (self.energie_differentiel_kWh,))
        if self.puissance_nominale_kW <= 0.0:
            raise ValueError("puissance_nominale_kW doit etre > 0")
        capacite *= 3600.0 / self.puissance_nominale_kW    # s de nominal
        p_min = self.puissance_minimale_fraction()
        tempo = max(float(self.temporisation_min_s), 0.0)
        en_marche, stock, t_etat = True, 0.0, 0.0
        n_demarrages, temps_arret, arrets, servie = 0, 0.0, [], []
        for x in demande:
            reste, manque = pas, 0.0
            while True:
                if en_marche:
                    gain = max(p_min - x, 0.0)
                    dt = (max((capacite - stock) / gain, tempo - t_etat, 0.0)
                          if gain > 0.0 else math.inf)
                    bascule = dt <= reste
                    dt = min(dt, reste)
                    stock += gain * dt
                else:
                    dt = (max(stock / x, tempo - t_etat, 0.0) if x > 0.0
                          else math.inf)
                    bascule = dt <= reste
                    dt = min(dt, reste)
                    manque += max(x * dt - stock, 0.0)
                    stock = max(stock - x * dt, 0.0)
                    temps_arret += dt
                t_etat += dt
                reste -= dt
                if not bascule:
                    break
                if en_marche:
                    en_marche = False
                else:
                    en_marche = True
                    stock = 0.0
                    n_demarrages += 1
                    arrets.append(t_etat)
                t_etat = 0.0
            servie.append(x - manque / pas)
        return self._bilan_simulation(
            pas, demande, n_demarrages, temps_arret, arrets,
            t_etat, en_marche, servie=servie)

    def _bilan_simulation(self, pas, demande, n_demarrages, temps_arret,
                          arrets, t_arret_en_cours, en_marche, servie=None,
                          sous_pas=1):
        """Bilan energetique du profil simule : balayages + refroidissement."""
        duree_totale = pas * len(demande)
        queue = t_arret_en_cours if not en_marche else 0.0
        demande_kWh = (sum(demande) * pas * self.puissance_nominale_kW / 3600.0)
        utile_kWh = (demande_kWh if servie is None else
                     sum(servie) * pas * self.puissance_nominale_kW / 3600.0)
        non_fournie_kWh = demande_kWh - utile_kWh
        if non_fournie_kWh > 1e-9 * demande_kWh:
            warnings.warn(
                "profil de demande : %.1f kWh sur %.1f ne sont pas fournis, la "
                "chaudiere etant a l'arret (demande sous la premiere allure ou "
                "temporisation). Renseigner energie_differentiel_kWh pour "
                "compter les cycles sous la premiere allure."
                % (non_fournie_kWh, demande_kWh),
                DemandeNonFournieWarning, stacklevel=3)
        q1 = self.q1_fraction * self.puissance_nominale_kW
        qs = self.qs_fraction * self.puissance_nominale_kW
        tau = max(self.tau_refroidissement_s, 1e-6)

        def _refroidi(t):
            return (q1 * tau * (1.0 - math.exp(-t / tau)) + qs * t) / 3600.0

        balayage_kWh = (n_demarrages * self.nombre_balayages_par_demarrage()
                        * self.chaleur_emportee_balayage_kJ() / 3600.0)
        # les arrets deja vus, plus la queue d'arret incomplete en fin de
        # profil : la compter evite de sous-estimer une journee qui finit a
        # l'arret.
        refroidi_kWh = sum(_refroidi(t) for t in arrets if t > 0.0)
        if queue > 0.0:
            refroidi_kWh += _refroidi(queue)

        combustible_kWh = (utile_kWh / self.rendement_etabli
                           if self.rendement_etabli > 0 else 0.0)
        pertes = balayage_kWh + refroidi_kWh
        rendement = (utile_kWh / (combustible_kWh + pertes)
                     if (combustible_kWh + pertes) > 0 else self.rendement_etabli)
        self.simulation_resume = {
            'duree_s': duree_totale,
            'demarrages': n_demarrages,
            'demarrages_par_heure': n_demarrages * 3600.0 / max(duree_totale, 1.0),
            'temps_arret_s': temps_arret,
            'fraction_arret': temps_arret / max(duree_totale, 1.0),
            'charge_moyenne_fraction': (demande_kWh * 3600.0
                                        / max(self.puissance_nominale_kW * duree_totale, 1e-9)),
            'utile_kWh': utile_kWh,
            'non_fournie_kWh': non_fournie_kWh,
            'sous_pas': sous_pas,
            'perte_balayages_kWh': balayage_kWh,
            'perte_refroidissement_kWh': refroidi_kWh,
            'rendement_etabli': self.rendement_etabli,
            'rendement_corrige': rendement,
            'durees_arret_s': list(arrets),
        }
        return self.simulation_resume

    def calculate(self):
        """Publie le bilan des pertes de cycle."""
        # Mode simulation (Tognoli) : s'il y a un profil et qu'aucune frequence
        # n'est imposee, c'est la simulation qui donne le nombre de cycles.
        # Elle est rangee dans `cycles_par_heure_simule`, remis a None a CHAQUE
        # appel : l'ecrire dans l'entree `cycles_par_heure` (version du
        # 04/12/2026) gelait l'instance -- un second calculate() avec un autre
        # profil reprenait la frequence du premier sans rien dire (motif
        # « teste is None puis affecte », test_TwoStageHeatRecovery.py).
        self.cycles_par_heure_simule = None
        self._profil_jour = None
        utile = self.charge_moyenne_kW * self.heures_service_par_jour
        if self.profil_demande and self.cycles_par_heure is None:
            res = self.simuler_profil()
            self.cycles_par_heure_simule = res['demarrages_par_heure']
            if self.methode_profil != 'historique':
                # Charge, pertes et rendement du PROFIL, ramenes a la journee :
                # `charge_moyenne_kW` decrit un autre fonctionnement (VB64).
                par_jour = self.heures_service_par_jour * 3600.0 / res['duree_s']
                self._profil_jour = {
                    'charge_fraction': res['charge_moyenne_fraction'],
                    'balayages': res['perte_balayages_kWh'] * par_jour,
                    'refroidissement': res['perte_refroidissement_kWh'] * par_jour,
                    'rendement': res['rendement_corrige'],
                }
                utile = res['utile_kWh'] * par_jour
        # Sans profil NI frequence, `nombre_cycles_par_heure()` tranche : aucun
        # cycle au-dessus de la puissance minimale tenable, refus nomme en
        # dessous (il faut une mesure ou un profil).
        cycles_h = self.nombre_cycles_par_heure()
        balayages = self.perte_balayages_kWh_par_jour()
        refroid = self.perte_refroidissement_kWh_par_jour()
        eta = self.rendement_corrige()
        delta = (eta - self.rendement_etabli) * 100.0

        self.df = pd.DataFrame(
            {'Pertes de cycle': [
                self.fraction_utile() * 100.0,
                self.puissance_minimale_fraction() * 100.0,
                cycles_h,
                cycles_h * self.heures_service_par_jour,
                self.duree_balayage_s() / 60.0,
                balayages,
                refroid,
                balayages + refroid,
                utile,
                self.rendement_etabli * 100.0,
                eta * 100.0,
                delta,
            ]},
            index=['charge / nominal (%)',
                   'puissance mini tenable (%)',
                   'cycles / h',
                   'cycles / jour',
                   'duree balayage (min)',
                   'perte balayages (kWh/j)',
                   'perte refroidissement (kWh/j)',
                   'perte totale cycle (kWh/j)',
                   'chaleur utile (kWh/j)',
                   'rendement etabli (%)',
                   'rendement corrige (%)',
                   'ecart (points)'])
        with_timestamp(self)
        return self.df


