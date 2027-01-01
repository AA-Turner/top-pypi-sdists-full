# -*- coding: utf-8 -*-
"""Nœud « Volume de bâtiment » : bilan thermique dynamique, besoin de chauffage.

Frontend du modèle unique de thermique dynamique du bâtiment,
``Building.BuildingRC.BuildingRC`` (fusion du 2026-11-29). Il était celui de
``VolumeBatiment`` (module supprimé) ; il en garde les champs et les
résultats au bit près, et gagne ce qui faisait la force de ``BuildingRC`` :

* une **paroi massive** (surface > 0) : l'inertie du bâti, un second nœud de
  température, donc une zone qui se refroidit lentement quand on coupe le
  chauffage ;
* un **sol** à température imposée (surface > 0).

Surfaces à 0 (défaut) : pas de paroi ni de sol, le nœud calcule exactement
comme avant — une scène enregistrée se rouvre à l'identique. Les valeurs par
défaut du matériau (béton de 20 cm, h_int 7,7, h_ext 25, h_sol 5,9 W/m²K, sol
à 18 °C) sont celles du scénario historique de ``BuildingRC``, à remplacer.

Il manquait
au catalogue : aucun nœud ne représentait un volume d'air qui accumule de la
chaleur, reçoit l'air neuf d'une CTA, perd par son enveloppe et par
renouvellement d'air, et **publie son besoin de chauffage**.

Le besoin publié est la puissance à injecter dans la zone pour tenir la
consigne. Il alimente la régulation d'une vanne deux voies en amont de
l'échangeur (op 933 « Vanne générique »), sans passer par un schéma
hydraulique.

**Deux modes** : la zone est tenue à sa consigne (régime établi : le besoin est
la somme des pertes), ou l'on avance d'un pas de temps à puissance imposée
(la zone monte ou descend en température). Le second sert à vérifier qu'un
réseau de chauffage « tient » une relance, pas seulement un régime établi.

**Mode « Avant-projet orienté (météo EPW) »** (2026-11-29) : frontend de
``Building.avant_projet`` — murs et baies par orientation, toiture, plancher,
compositions de parois, soleil calculé par ``SolarSystem``, besoins de
chauffage ET de froid. Montage comparé à EnergyPlus à coefficients d'échange
identiques ; le champ « h convectif extérieur bas » donne un second calcul
pour encadrer l'effet de cette convention. Ce mode n'utilise ni le port d'air,
ni l'appoint : il les refuse au lieu de les ignorer.

**La météo vient du nœud météo** (2026-12-25) : le bâtiment n'a pas à ouvrir
de fichier météo. Quand un nœud « Température extérieure » (op 996) en source
« Fichier EPW » lui est relié par signal (``t_horaire_C`` →
``t_ext_horaire_C`` suffit), l'avant-projet prend la météo COMPLÈTE portée par
ce nœud (températures, rayonnements, site) : mêmes valeurs, au bit près,
qu'avec le même fichier saisi ici. Le champ « chemin du fichier EPW » reste lu
pour les scènes existantes, comme REPLI : il est ignoré dès qu'une météo
arrive par signal, et « État » le dit.

**Besoin heure par heure** (2026-12-25) : en calcul annuel (« Année horaire » et
« Avant-projet »), le nœud publie aussi, par signal, les séries horaires de
l'année — ``besoin_chauffage_horaire_W``, ``besoin_froid_horaire_W``,
``t_zone_horaire_C`` (8 760 valeurs, comme ``t_horaire_C`` du nœud 996) — et la
valeur de l'HEURE COURANTE : ``besoin_chauffage_heure_W``,
``besoin_froid_heure_W``, ``t_zone_heure_C``, ``heure_annee_h``. L'heure
courante suit l'horloge de la scène en simulation temporelle (heure 0, le
1er janvier 0 h, hors simulation temporelle). ``besoin_chauffage_W`` reste la
pointe annuelle. Relier ``besoin_chauffage_heure_W`` à ``besoin_W`` d'un
émetteur (nœud 997) lui donne le besoin du moment et non la pointe.

Valeurs par défaut : données de scénario (bureau de 300 m³ ; pour l'avant-projet,
parois et coefficients du cas de validation, d'après Vivian et al. 2017), à
remplacer.
"""

import os

from PyqtSimulator.calc_conf import register_node, OP_NODE_BUILDING_VOLUME
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt, air_out
from PyqtSimulator.nodes.generic_ahu_helpers import air_state
from PyqtSimulator.nodes.signal_bus import (
    _links, _resolve_node_ref, inject_incoming, node_model, scene_time,
    scene_time_hold)
from ThermodynamicCycles.Signals.Signals import is_annual_series

from Building.BuildingRC import BuildingRC, Fenetre, ParoiMassive, Sol
from Building import avant_projet
from Building.meteo import lire_meteo_epw
from AHU.air_humide.air_humide import Air_h


@register_node(OP_NODE_BUILDING_VOLUME)
class CalcNode_BuildingVolume(CalcNode):
    icon = "icons/building_volume.svg"
    op_code = OP_NODE_BUILDING_VOLUME
    op_title = "Volume de bâtiment"
    content_label_objname = "calc_node_building_volume"

    # Ports FLUIDES d'air (2026-11-28), en plus de la socket de signal :
    #   entree 0 : air NEUF souffle dans la zone (venu de la CTA)
    #   sortie 0 : air EXTRAIT de la zone (repris par la CTA)
    #   sortie 1 : socket de SIGNAL (besoin de chauffage, etc.)
    # L'ancre "center" place la socket au centre du symbole ; decalage en pixels
    # pour une boite de 72 px.
    SOCKET_POS_INPUTS = [("center", 50, -42, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 42, 0), ("center", 50, 0, 58)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 58)
    INPUTS = [2]        # air neuf (payload air humide)
    # Le port d'air est facultatif : un volume sans CTA se calcule seul. Sans ces
    # deux drapeaux, « Simuler » ne l'evaluait jamais (VB52, 10/12/2026).
    TERMINAL_EVAL = True
    FLUID_INPUTS_OPTIONAL = True
    OUTPUTS = [1]       # air extrait ; la socket de SIGNAL est ajoutee
                        # automatiquement par CalcNode (HAS_SIGNAL_SOCKET)

    MODE_ETABLI = "Régime établi (zone tenue à sa consigne)"
    MODE_PAS = "Pas de temps (puissance imposée)"
    MODE_ANNEE = "Année horaire (8 760 h, signal de température extérieure)"
    MODE_AVANT_PROJET = "Avant-projet orienté (météo EPW)"
    PLANCHERS = {
        "Sur local identique (arrière adiabatique)": "sur_local",
        "Intermédiaire (plancher = plafond, sans toiture)": "intermediaire",
        "Sur sol à température imposée": "sur_sol",
    }
    SAISONS_ANNEE = "Thermostats actifs toute l'année"
    SAISONS_FIXES = "Chauffe 15/10 - 15/04, froid 15/05 - 15/09"
    CHOICES = [
        ("mode", "Mode de calcul",
         [MODE_ETABLI, MODE_PAS, MODE_ANNEE, MODE_AVANT_PROJET], MODE_ETABLI),
        ("ap_type_plancher", "Plancher", list(PLANCHERS),
         "Sur local identique (arrière adiabatique)"),
        ("ap_saisons", "Saisons", [SAISONS_ANNEE, SAISONS_FIXES],
         SAISONS_ANNEE),
    ]
    CHOICE_VISIBILITY = {
        "ap_type_plancher": ("mode", MODE_AVANT_PROJET),
        "ap_saisons": ("mode", MODE_AVANT_PROJET),
    }

    #: Champs propres a l'avant-projet. Compositions : de l'EXTERIEUR vers
    #: l'interieur, « epaisseur_mm|lambda|rho|cp ; ... » (rho 0 : sans masse).
    CHAMPS_AVANT_PROJET = [
        ("ap_meteo", "Météo : chemin du fichier EPW (ancien réglage, masqué — "
                     "relier un nœud météo)", ""),
        ("ap_tfroid", "Consigne de froid (°C)", 26.0),
        ("ap_mur_n", "Mur opaque NORD (m²)", 22.0),
        ("ap_mur_e", "Mur opaque EST (m²)", 0.0),
        ("ap_mur_s", "Mur opaque SUD (m²)", 17.6),
        ("ap_mur_o", "Mur opaque OUEST (m²)", 0.0),
        ("ap_fen_n", "Baies NORD, vitre + cadre (m²)", 5.0),
        ("ap_fen_e", "Baies EST, vitre + cadre (m²)", 0.0),
        ("ap_fen_s", "Baies SUD, vitre + cadre (m²)", 9.4),
        ("ap_fen_o", "Baies OUEST, vitre + cadre (m²)", 0.0),
        ("ap_cmur", "Murs : couches ext.→int. (mm|λ|ρ|cp ; …)",
         "15|0.9|1800|910 ; 120|0.04|30|1300 ; 200|0.56|1300|1050 ; "
         "15|0.7|1700|1010"),
        ("ap_ufen", "Baies : U (W/m²·K)", 2.83),
        ("ap_g", "Baies : facteur solaire g du vitrage", 0.755),
        ("ap_cadre", "Baies : part de cadre (0 à 1)", 0.15),
        ("ap_toit", "Toiture (m² ; 0 = aucune)", 93.6),
        ("ap_ctoit", "Toiture : couches ext.→int.",
         "15|0.9|1800|910 ; 120|0.04|30|1300 ; 200|0.56|1300|1050 ; "
         "15|0.7|1700|1010"),
        ("ap_plancher", "Plancher (m²)", 93.6),
        ("ap_cplancher", "Plancher : couches du dessous vers la zone",
         "20|0.7|1700|1010 ; 220|0.74|1800|920 ; 40|0.047|75|840 ; "
         "60|1.4|2200|1050 ; 15|1.2|2300|1000"),
        ("ap_cloisons", "Cloisons, 2 faces dans la zone (m²)", 95.0),
        ("ap_ccloisons", "Cloisons : couches",
         "15|0.7|1700|1010 ; 80|0.36|1200|840 ; 15|0.7|1700|1010"),
        ("ap_mitoyens", "Murs mitoyens, surface vue de la zone (m²)", 62.4),
        ("ap_cmitoyens", "Mitoyens : couches (composition symétrique)",
         "15|0.7|1700|1010 ; 80|0.36|1200|840 ; 15|0.7|1700|1010"),
        ("ap_fracrad", "Apports internes : part radiative (0 à 1)", 0.5),
        ("ap_absext", "Façades et toiture : absorptance solaire", 0.6),
        ("ap_emis", "Façades et toiture : émissivité infrarouge", 0.9),
        ("ap_hext", "h convectif extérieur (W/m²·K)", 20.0),
        ("ap_hext2", "h convectif extérieur bas, 2e calcul (0 = aucun)", 5.0),
        ("ap_hint", "h convectif intérieur vertical (W/m²·K)", 2.7),
        ("ap_hhor", "h convectif intérieur horizontal (W/m²·K)", 1.7),
        ("ap_hrad", "Échange radiatif intérieur (W/m²·K)", 5.0),
        ("ap_absint", "Absorptance solaire intérieure", 0.6),
        ("ap_albedo", "Albédo du sol", 0.2),
    ]
    #: Champs des autres modes, masques en avant-projet (vol, qrenouv, tcons,
    #: apports et tsol sont communs).
    CHAMPS_HORS_AVANT_PROJET = (
        "text", "afen", "ufen", "ua", "qinf", "qapp", "aparoi", "eparoi",
        "lparoi", "rhoparoi", "cpparoi", "hint", "hext", "asol", "hsol",
        "esol", "lsol", "tsouff", "qsouff", "dt", "qinj", "tin", "tparoi")

    FIELDS = [
        ("vol", "Volume intérieur V (m³)", 300.0),
        ("text", "Température extérieure (°C)", -5.0),
        # fenetres : R_fenetre = 1/(U A_fenetre). Le champ « ua » reste pour
        # les scenes enregistrees avant (il sert quand A_fenetre vaut 0).
        ("afen", "Fenêtres : surface vitrée A_fenetre (m² ; 0 = voir UA)", 0.0),
        ("ufen", "Fenêtres : coefficient U (W/m²·K)", 0.0),
        ("ua", "UA des fenêtres si A_fenetre = 0 (W/K ; 0 = sans fenêtres)", 45.0),
        # air exterieur hors port : 0 par defaut (infiltrations negligees) ;
        # le port d'entree couvre d'abord ce besoin, le reste entre a T_ext
        ("qrenouv", "Renouvellement d'air extérieur hors port (m³/h ; 0 par défaut)", 0.0),
        ("tcons", "Consigne de chauffage (°C)", 20.0),
        ("apports", "Apports internes (W)", 500.0),
        # bilan d'air : air neuf = air extrait + infiltration (fuites)
        ("qinf", "Air d'infiltration sortant hors extraction (m³/h ; 0 = air extrait = air neuf)", 0.0),
        # appoint de chauffage : normalement recu PAR SIGNAL du noeud qui
        # fournit la chaleur (chaudiere Qth en kW -> puissance_chauffage_kW,
        # emetteur en W -> puissance_chauffage_W) ; le champ est le repli
        ("qapp", "Appoint de chauffage (W ; 0 = aucun / illimité en annuel)", 0.0),
        # paroi massive (inertie) et sol, repris de BuildingRC : 0 = absent
        ("aparoi", "Murs (paroi massive) : surface A_mur (m² ; 0 = sans inertie)", 0.0),
        ("eparoi", "Paroi : épaisseur (m)", 0.2),
        ("lparoi", "Paroi : conductivité λ (W/m·K)", 1.7),
        ("rhoparoi", "Paroi : masse volumique (kg/m³)", 2300.0),
        ("cpparoi", "Paroi : capacité thermique (J/kg·K)", 880.0),
        ("hint", "Paroi : échange intérieur h_int (W/m²·K)", 7.7),
        ("hext", "Paroi : échange extérieur h_ext (W/m²·K)", 25.0),
        ("asol", "Sol : surface (m² ; 0 = sans sol)", 0.0),
        ("hsol", "Sol : échange h_sol (W/m²·K)", 5.9),
        ("tsol", "Sol : température (°C)", 18.0),
        ("esol", "Sol : épaisseur de la dalle (m ; 0 = échange superficiel seul)", 0.0),
        ("lsol", "Sol : conductivité de la dalle λ (W/m·K ; scénario, à remplacer)", 1.75),
        # CTA : laisser le débit à 0 pour une zone sans air neuf mecanique
        ("tsouff", "Température de soufflage CTA (°C ; 0 débit = ignorée)", 22.0),
        ("qsouff", "Débit de soufflage CTA (m³/h ; 0 = pas de CTA)", 0.0),
        # mode « pas de temps » seulement
        ("dt", "Pas de temps (s)", 60.0),
        ("qinj", "Puissance injectée pendant le pas (W)", 0.0),
        ("tin", "Température initiale de la zone (°C)", 20.0),
        ("tparoi", "Température initiale de la paroi (°C)", 20.0),
    ] + CHAMPS_AVANT_PROJET

    FIELD_VISIBILITY = {}
    for _champ in CHAMPS_AVANT_PROJET:
        FIELD_VISIBILITY[_champ[0]] = ("mode", MODE_AVANT_PROJET)
    for _cle in CHAMPS_HORS_AVANT_PROJET:
        FIELD_VISIBILITY[_cle] = ("mode", "!" + MODE_AVANT_PROJET)
    del _champ, _cle
    #: La météo appartient au nœud météo : le bâtiment la reçoit par signal et n'a plus de réglage
    #: météo dans son dialogue. L'ancien chemin de fichier reste LU dans les scènes qui le portent
    #: (aucune régression), mais il n'est plus proposé à la saisie : aucune valeur du choix ne l'affiche.
    CHAMP_METEO_RETIRE = "(champ retiré : la météo vient du nœud météo)"
    FIELD_VISIBILITY["ap_meteo"] = ("mode", CHAMP_METEO_RETIRE)

    RESULTS = [
        ("besoin", "Besoin de chauffage (kW)"),
        ("terr", "Température de zone (°C)"),
        ("penv", "Pertes par l'enveloppe (kW)"),
        ("pren", "Pertes par renouvellement (kW)"),
        ("pc", "Capacité thermique de l'air (kJ/K)"),
        ("tpar", "Température de paroi (°C)"),
        ("ppar", "Pertes paroi massive + sol (kW)"),
        ("ean", "Besoin annuel de chauffage (MWh)"),
        ("pmax", "Puissance max de chauffage sur l'année (kW)"),
        ("hinc", "Heures sous consigne sur l'année (h)"),
        ("eanf", "Besoin annuel de froid (MWh)"),
        ("pmaxf", "Puissance max de froid sur l'année (kW)"),
        ("ratio", "Besoins par m² : chauffage / froid (kWh/m²)"),
        ("encadre", "Encadrement selon h extérieur (chauffage ; froid)"),
        ("heure", "Heure de l'année publiée (h ; 0 = 1er janvier 0 h)"),
        ("bheure", "Besoin de chauffage de l'heure (kW)"),
        ("fheure", "Besoin de froid de l'heure (kW)"),
        ("etat", "État"),
    ]

    SIGNAL_LABELS = {
        "besoin_chauffage_W": "Besoin de chauffage (W)",
        "t_zone_C": "Température de zone (°C)",
        "pertes_enveloppe_W": "Pertes par l'enveloppe (W)",
        "pertes_renouv_W": "Pertes par renouvellement d'air (W)",
        "capacite_J_K": "Capacité thermique de l'air (J/K)",
        "apports_internes_W": "Apports internes (W)",
        "t_paroi_C": "Température de paroi (°C)",
        "pertes_paroi_W": "Pertes par la paroi massive (W)",
        "pertes_sol_W": "Pertes par le sol (W)",
        "besoin_annuel_chauffage_kWh": "Besoin annuel de chauffage (kWh)",
        "besoin_annuel_froid_kWh": "Besoin annuel de froid (kWh)",
        "puissance_max_chauffage_W": "Puissance max de chauffage (W)",
        "puissance_max_froid_W": "Puissance max de froid (W)",
        "heures_sous_consigne_h": "Heures sous consigne (h)",
        # annee horaire du calcul annuel (8 760 valeurs) et heure courante
        "besoin_chauffage_horaire_W":
            "Année horaire du besoin de chauffage (W, 8 760 h)",
        "besoin_froid_horaire_W":
            "Année horaire du besoin de froid (W, 8 760 h)",
        "t_zone_horaire_C":
            "Année horaire de la température de zone (°C, 8 760 h)",
        "q_chauffage_horaire_W":
            "Année horaire de la puissance fournie (W ; froid négatif)",
        "besoin_chauffage_heure_W": "Besoin de chauffage de l'heure courante (W)",
        "besoin_froid_heure_W": "Besoin de froid de l'heure courante (W)",
        "t_zone_heure_C": "Température de zone de l'heure courante (°C)",
        "heure_annee_h": "Heure de l'année publiée (h ; 0 = 1er janvier 0 h)",
        # entrees par signal
        "t_ext_horaire_C": "Année horaire de température extérieure (°C)",
        "puissance_chauffage_W": "Appoint de chauffage reçu (W)",
        "puissance_chauffage_kW": "Appoint de chauffage reçu (kW)",
    }
    SIGNAL_OUTPUT_KEYS = (
        "besoin_chauffage_W", "t_zone_C", "pertes_enveloppe_W",
        "pertes_renouv_W", "capacite_J_K", "apports_internes_W",
        "t_paroi_C", "pertes_paroi_W", "pertes_sol_W",
        "besoin_annuel_chauffage_kWh", "besoin_annuel_froid_kWh",
        "puissance_max_chauffage_W", "heures_sous_consigne_h",
        "puissance_max_froid_W",
        "besoin_chauffage_horaire_W", "besoin_froid_horaire_W",
        "t_zone_horaire_C", "q_chauffage_horaire_W",
        "besoin_chauffage_heure_W", "besoin_froid_heure_W",
        "t_zone_heure_C", "heure_annee_h")

    # ------------------------------------------------------------------ #
    # Besoin heure par heure (2026-12-25)
    # ------------------------------------------------------------------ #
    def suit_l_horloge(self):
        """Vrai en calcul annuel : la valeur de l'heure courante suit alors
        l'horloge de la scène (``simulation_pas_a_pas``)."""
        return self.choice("mode", self.MODE_ETABLI) in (
            self.MODE_ANNEE, self.MODE_AVANT_PROJET)

    def _heure_publiee(self, n_heures):
        """Rang de l'heure courante dans l'année : 0 hors simulation
        temporelle, sinon l'heure que contient l'horloge de la scène."""
        scene = getattr(self, "scene", None)
        t = scene_time(scene)
        if t is None:
            return 0
        # « backward » : l'horloge publiée est la FIN du pas en cours
        arriere = scene_time_hold(scene) == "backward" and t > 0
        heure = int((t - 1e-6 if arriere else t) // 3600)
        if not 0 <= heure < n_heures:
            raise ValueError(
                "Volume de bâtiment : heure %d hors de l'année simulée "
                "(0 à %d)" % (heure, n_heures - 1))
        return heure

    def _publier_horaire(self, modele, besoin_W=None, t_zone_C=None):
        """Écrit dans le modèle les séries horaires et la valeur de l'heure.

        Calcul annuel : les séries viennent de ``q_chauffage_horaire_W``
        (chauffage positif, froid négatif) et ``t_zone_horaire_C``, déjà
        calculées par ``BuildingRC.simuler_annee`` — aucun calcul de plus.
        Autres modes : pas de série ; l'heure courante porte le besoin et la
        température du calcul (``besoin_W``, ``t_zone_C``)."""
        q = modele.q_chauffage_horaire_W
        if q is None:
            modele.besoin_chauffage_horaire_W = None
            modele.besoin_froid_horaire_W = None
            modele.heure_annee_h = None
            modele.besoin_chauffage_heure_W = besoin_W
            modele.besoin_froid_heure_W = None
            modele.t_zone_heure_C = t_zone_C
            for cle in ("heure", "bheure", "fheure"):
                self.show_result(cle, "-")
            return
        if getattr(modele, "besoin_chauffage_horaire_W", None) is None:
            modele.besoin_chauffage_horaire_W = [
                v if v > 0 else 0.0 for v in q]
            modele.besoin_froid_horaire_W = [-v if v < 0 else 0.0 for v in q]
        try:
            heure = self._heure_publiee(len(q))
        except ValueError:
            modele.heure_annee_h = None
            modele.besoin_chauffage_heure_W = None
            modele.besoin_froid_heure_W = None
            modele.t_zone_heure_C = None
            for cle in ("heure", "bheure", "fheure"):
                self.show_result(cle, "-")
            raise
        modele.heure_annee_h = heure
        modele.besoin_chauffage_heure_W = modele.besoin_chauffage_horaire_W[heure]
        modele.besoin_froid_heure_W = modele.besoin_froid_horaire_W[heure]
        modele.t_zone_heure_C = modele.t_zone_horaire_C[heure]
        self.show_result("heure", "%d" % heure)
        self.show_result("bheure", fmt(
            modele.besoin_chauffage_heure_W, "%.3f", 1e-3))
        self.show_result("fheure", fmt(
            modele.besoin_froid_heure_W, "%.3f", 1e-3))

    @staticmethod
    def _cle_annee(vol, tsouff, qsouff):
        """Tout ce dont dépend ``simuler_annee`` : l'état du modèle neuf
        (champs + signaux reçus) et le soufflage."""
        etat = []
        for nom, valeur in sorted(vars(vol).items()):
            if is_annual_series(valeur):
                valeur = tuple(float(x) for x in valeur)
            etat.append((nom, repr(valeur)))
        return tuple(etat), tsouff, qsouff

    def _en_memoire(self, cle):
        """Calcul annuel déjà fait avec les mêmes données, ou None.

        Consulté seulement quand l'horloge de la scène tourne : une
        simulation temporelle réévalue le nœud à chaque pas, sans refaire
        8 760 h de calcul si rien n'a changé. « Simuler » recalcule toujours."""
        if scene_time(getattr(self, "scene", None)) is None:
            return None
        memoire = getattr(self, "_calcul_annuel", None)
        return memoire[1] if memoire is not None and memoire[0] == cle else None

    def _volume(self):
        paroi = None
        if self.num("aparoi", 0.0) > 0:
            paroi = ParoiMassive(
                surface_m2=self.num("aparoi", 0.0),
                epaisseur_m=self.num("eparoi", 0.2),
                conductivite_W_mK=self.num("lparoi", 1.7),
                masse_volumique_kg_m3=self.num("rhoparoi", 2300.0),
                capacite_J_kgK=self.num("cpparoi", 880.0),
                h_int_W_m2K=self.num("hint", 7.7),
                h_ext_W_m2K=self.num("hext", 25.0))
        sol = None
        if self.num("asol", 0.0) > 0:
            esol = self.num("esol", 0.0)
            sol = Sol(surface_m2=self.num("asol", 0.0),
                      h_W_m2K=self.num("hsol", 5.9),
                      t_sol_C=self.num("tsol", 18.0),
                      # dalle facultative : 0 = echange superficiel seul
                      epaisseur_m=esol if esol > 0 else None,
                      conductivite_W_mK=self.num("lsol", 1.75) if esol > 0 else None)
        massif = paroi is not None or sol is not None
        afen = self.num("afen", 0.0)
        fenetre = Fenetre(afen, self.num("ufen", 0.0)) if afen > 0 else None
        return BuildingRC(
            volume_m3=self.num("vol", 300.0),
            t_ext_C=self.num("text", -5.0),
            ua_enveloppe_W_K=None if fenetre else self.num("ua", 45.0),
            fenetre=fenetre,
            debit_renouv_m3h=self.num("qrenouv", 0.0),
            t_consigne_C=self.num("tcons", 20.0),
            apports_internes_W=self.num("apports", 500.0),
            paroi=paroi,
            sol=sol,
            # sans paroi ni sol : un seul pas explicite, comme le noeud
            # historique (resultats inchanges) ; avec inertie, sous-pas auto
            sous_pas_s="auto" if massif else None,
            puissance_chauffage_W=self.num("qapp", 0.0),
            debit_infiltration_m3h=self.num("qinf", 0.0),
        )

    def _air_amont(self):
        """Valeur d'air de l'entrée 0, en TIRANT l'amont.

        Lire ``.value`` du nœud amont ne suffisait pas : une CTA qui n'est pas
        une extrémité libre de la scène n'était jamais évaluée par
        « Simuler », et le bâtiment lisait une valeur vide ou périmée.
        """
        arete = self.inputs[0].edges[0]
        amont = arete.start_socket.node
        try:
            noeud, index = self.getInputWithSocketIndex(0)
            if noeud is amont:
                valeur = noeud.eval(index)
                if valeur is not None and not noeud.isInvalid():
                    return valeur
        except Exception:
            pass
        if amont.isInvalid():            # sa valeur serait celle d'avant l'erreur
            raise ValueError("« %s » en erreur" % amont.op_title)
        return amont.value

    def _refuser(self, raison):
        """Efface les résultats, écrit la raison dans « État » et lève."""
        for cle, _ in self.RESULTS:
            self.show_result(cle, "-")
        self.show_result("etat", raison)
        self.value = [None]
        raise ValueError("Volume de bâtiment : " + raison)

    def _annee(self, vol, tsouff, qsouff):
        """Simulation annuelle : la série vient du signal ``t_ext_horaire_C``.

        Sans série, ou si le modèle refuse l'année, le nœud passe en erreur :
        l'écrire seulement dans « État » laissait la scène « converged » sans
        aucun besoin calculé (VB52, 10/12/2026)."""
        if vol.t_ext_horaire_C is None:
            self._refuser("relier le signal t_horaire_C d'un nœud "
                          "« Température extérieure » à t_ext_horaire_C")
        try:
            vol.simuler_annee(t_soufflage_C=tsouff, debit_soufflage_m3h=qsouff)
        except Exception as exc:
            self._refuser("simulation annuelle refusée : %s" % exc)
        vol.besoin_chauffage_W = vol.puissance_max_chauffage_W
        plafond = vol.appoint_chauffage_W
        etat = ("8 760 h simulées" + (", appoint plafonné à %.0f W" % plafond
                                       if plafond > 0 else ""))
        return vol.t_zone_C, vol.puissance_max_chauffage_W, etat

    def _texte(self, cle):
        defaut = next(c[2] for c in self.FIELDS if c[0] == cle)
        return str(self.get_param_text(cle, defaut)).strip()

    def _batiment_avant_projet(self):
        """``Building.avant_projet.Batiment`` d'apres les champs."""
        def n(cle):
            return self.num(cle, next(c[2] for c in self.FIELDS
                                      if c[0] == cle))

        def facades(prefixe):
            return {o: n(prefixe + o.lower()) for o in ('N', 'E', 'S', 'O')}

        type_plancher = self.PLANCHERS[self.choice(
            "ap_type_plancher", next(iter(self.PLANCHERS)))]
        return avant_projet.Batiment(
            volume_m3=n("vol"), murs_m2=facades("ap_mur_"),
            fenetres_m2=facades("ap_fen_"),
            couches_mur=self._texte("ap_cmur"),
            u_fenetre_W_m2K=n("ap_ufen"), g_fenetre=n("ap_g"),
            fraction_cadre=n("ap_cadre"),
            toiture_m2=0.0 if type_plancher == 'intermediaire'
            else n("ap_toit"),
            couches_toiture=self._texte("ap_ctoit"),
            plancher_m2=n("ap_plancher"), type_plancher=type_plancher,
            couches_plancher=self._texte("ap_cplancher"),
            t_sous_plancher_C=n("tsol"),
            cloisons_m2=n("ap_cloisons"),
            couches_cloisons=self._texte("ap_ccloisons"),
            mitoyens_m2=n("ap_mitoyens"),
            couches_mitoyens=self._texte("ap_cmitoyens"),
            absorptance_ext=n("ap_absext"), emissivite_ext=n("ap_emis"),
            h_conv_ext_W_m2K=n("ap_hext"),
            h_conv_int_mur_W_m2K=n("ap_hint"),
            h_conv_int_horizontal_W_m2K=n("ap_hhor"),
            h_rad_int_W_m2K=n("ap_hrad"),
            absorptance_solaire_int=n("ap_absint"), albedo_sol=n("ap_albedo"),
            debit_renouv_m3h=n("qrenouv"),
            apports_internes_W=n("apports"),
            fraction_radiative_apports=n("ap_fracrad"),
            t_consigne_chaud_C=n("tcons"),
            t_consigne_froid_C=n("ap_tfroid"))

    def _eval_avant_projet(self):
        if self.inputs and self.inputs[0].edges:
            raise ValueError(
                "avant-projet : le port d'air neuf n'est pas pris en compte ; "
                "le débrancher et saisir le renouvellement d'air (m³/h)")
        if self.num("qapp", 0.0) > 0:
            raise ValueError(
                "avant-projet : l'appoint de chauffage n'est pas pris en "
                "compte (besoins à puissance illimitée) ; le remettre à 0")
        saisi = self._texte("ap_meteo").strip('"')
        chemin = os.path.expanduser(saisi)
        # la meteo recue d'un noeud meteo relie passe AVANT le champ saisi
        meteo, emetteur = self._meteo_du_signal()
        if meteo is None and not os.path.isfile(chemin):
            if not saisi:
                raise ValueError(
                    "avant-projet : aucune météo reçue ; relier par signal un "
                    "nœud météo (« Température extérieure ») en source "
                    "« Fichier EPW »")
            raise ValueError(
                "avant-projet : fichier météo EPW introuvable (%r) ; relier "
                "par signal un nœud « Température extérieure » en source "
                "« Fichier EPW »" % chemin)
        batiment = self._batiment_avant_projet()
        saisons = self.choice("ap_saisons", self.SAISONS_ANNEE)
        h_bas = self.num("ap_hext2", 5.0)
        if meteo is not None:
            # cle sur le CONTENU de la meteo recue, pas sur un fichier
            cle = ("avant-projet", repr(batiment), saisons, h_bas, "signal",
                   meteo.empreinte())
        else:
            fichier = os.stat(chemin)
            cle = ("avant-projet", repr(batiment), saisons, h_bas, chemin,
                   fichier.st_mtime_ns, fichier.st_size)
        memoire = self._en_memoire(cle)
        if memoire is None:
            memoire = self._calculer_avant_projet(
                batiment, chemin, saisons, h_bas, meteo)
            self._calcul_annuel = (cle, memoire)
        zone, r, encadrement, n_heures, ville = memoire

        zone.besoin_chauffage_W = r['puissance_max_chauffage_W']
        self._model = zone
        self.value = [None]
        surface = batiment.plancher_m2
        self.show_result("besoin", fmt(r['puissance_max_chauffage_W'],
                                       "%.3f", 1e-3))
        for cle in ("terr", "penv", "pren", "tpar", "ppar"):
            self.show_result(cle, "-")
        self.show_result("pc", fmt(zone.capacite_J_K, "%.1f", 1e-3))
        self.show_result("ean", fmt(r['besoin_chauffage_kWh'], "%.3f", 1e-3))
        self.show_result("pmax", fmt(r['puissance_max_chauffage_W'], "%.3f",
                                     1e-3))
        self.show_result("hinc", fmt(zone.heures_sous_consigne_h, "%.0f"))
        self.show_result("eanf", fmt(r['besoin_froid_kWh'], "%.3f", 1e-3))
        self.show_result("pmaxf", fmt(r['puissance_max_froid_W'], "%.3f",
                                      1e-3))
        self.show_result("ratio", "%.0f / %.0f" % (
            r['besoin_chauffage_kWh'] / surface,
            r['besoin_froid_kWh'] / surface))
        self.show_result("encadre", encadrement)
        etat = "avant-projet : %d h, %s" % (n_heures, ville)
        if meteo is not None:
            etat += " ; météo reçue par signal de « %s »" % emetteur
            if saisi:
                etat += " (chemin EPW saisi ignoré)"
        self.show_result("etat", etat)
        self._publier_horaire(zone)
        return self.value

    def _meteo_du_signal(self):
        """``(météo, titre de l'émetteur)`` d'un nœud météo relié par signal,
        sinon ``(None, None)``.

        Toute liaison de signal venant d'un nœud qui publie une météo horaire
        complète (``PUBLIE_METEO_HORAIRE`` : nœud 996 en source « Fichier
        EPW ») la transmet : son modèle porte ``meteo_horaire``
        (``Building.meteo.MeteoHoraire``). Un nœud météo relié sans météo
        complète (profil fictif, Meteociel, temps réel : pas de rayonnement)
        ne fournit rien ici."""
        scene = getattr(self, "scene", None)
        if scene is None:
            return None, None
        for lien in _links(scene):
            if _resolve_node_ref(scene, lien.get("tgt")) is not self:
                continue
            source = _resolve_node_ref(scene, lien.get("src"))
            if source is None or not getattr(source, "PUBLIE_METEO_HORAIRE",
                                             False):
                continue
            a_jour = getattr(source, "meteo_horaire_a_jour", None)
            meteo = a_jour() if callable(a_jour) else getattr(
                node_model(source), "meteo_horaire", None)
            if meteo is not None:
                titre = getattr(source, "title", None) or source.op_title
                return meteo, str(titre)
        return None, None

    def _calculer_avant_projet(self, batiment, chemin, saisons, h_bas,
                               meteo=None):
        """Les simulations annuelles de l'avant-projet.

        ``meteo`` : météo reçue du nœud météo (aucun fichier ouvert ici).
        Sans elle, REPLI des scènes existantes : le fichier ``chemin``, lu par
        le lecteur de ``Building.meteo``."""
        if meteo is not None:
            donnees, site = meteo.donnees, meteo.site
        else:
            donnees, site = lire_meteo_epw(chemin)
        chauffe = froid = None
        if saisons == self.SAISONS_FIXES:
            jour = [t.month * 100 + t.day for t in donnees.index]
            chauffe = [j >= 1015 or j <= 415 for j in jour]
            froid = [515 <= j <= 915 for j in jour]
        zone = avant_projet.simuler(batiment, donnees, site,
                                    chauffage_actif=chauffe, froid_actif=froid)
        r = avant_projet.resultats(zone)
        encadrement = "-"
        if h_bas > 0:
            _, bornes = avant_projet.simuler_encadrement(
                batiment, donnees, site, h_bas, chauffage_actif=chauffe,
                froid_actif=froid)
            encadrement = "%.2f à %.2f MWh ; %.2f à %.2f MWh" % tuple(
                v / 1000 for cle in ('besoin_chauffage_kWh', 'besoin_froid_kWh')
                for v in bornes[cle])
        return zone, r, encadrement, len(donnees), site.get('city', '')

    def evalImplementation(self):
        self._avertissement_air = None      # remis a zero a chaque calcul
        if self.choice("mode", self.MODE_ETABLI) == self.MODE_AVANT_PROJET:
            return self._eval_avant_projet()
        for cle in ("eanf", "pmaxf", "ratio", "encadre"):
            self.show_result(cle, "-")
        vol = self._volume()
        self._model = vol
        # signaux entrants (temperature exterieure d'une meteо, consigne d'un
        # regulateur...) : ecrits dans le MODELE avant le calcul, comme la
        # vanne generique. Un champ saisi n'est jamais modifie.
        inject_incoming(self, vol)

        # ---- air neuf : le PORT prime sur les champs saisis -----------------
        # Une entree connectee porte l'etat REEL souffle par la CTA (temperature,
        # humidite, debit). Les champs `tsouff`/`qsouff` restent le repli quand
        # aucun air n'est cable : c'est ce qui permet d'utiliser le noeud seul.
        qsouff = self.num("qsouff", 0.0)
        tsouff = self.num("tsouff", 22.0) if qsouff > 0 else None
        air_neuf = None
        if self.inputs and self.inputs[0].edges:
            try:
                etat = air_state(self._air_amont())
                tsouff = etat['temperature']
                qsouff = etat['volume_flow']
                air_neuf = etat
            except Exception as exc:
                # Reprendre tsouff/qsouff donnait un besoin sans air neuf,
                # affiche « ok » (VB55, 10/12/2026).
                self._refuser("air raccordé mais non calculé en amont (%s)"
                              % (str(exc)[:120] or type(exc).__name__))

        mode = self.choice("mode", self.MODE_ETABLI)
        etat = "ok"
        if mode == self.MODE_ANNEE:
            cle = (None if vol.t_ext_horaire_C is None
                   else self._cle_annee(vol, tsouff, qsouff))
            memoire = self._en_memoire(cle) if cle is not None else None
            if memoire is not None:
                vol, t, besoin, etat = memoire
                self._model = vol
            else:
                t, besoin, etat = self._annee(vol, tsouff, qsouff)
                self._calcul_annuel = (cle, (vol, t, besoin, etat))
        elif mode == self.MODE_PAS:
            vol.initialiser(self.num("tin", 20.0), self.num("tparoi", 20.0))
            t = vol.pas_de_temps(self.num("dt", 60.0), self.num("qinj", 0.0),
                                 t_soufflage_C=tsouff, debit_soufflage_m3h=qsouff)
            # besoin reevalue a la nouvelle temperature de zone
            vol.t_consigne_C = t
            besoin = vol.besoin_chauffage(t_soufflage_C=tsouff,
                                          debit_soufflage_m3h=qsouff)
        else:
            t = vol.initialiser()
            besoin = vol.besoin_chauffage(t_soufflage_C=tsouff,
                                          debit_soufflage_m3h=qsouff)
            if vol.appoint_chauffage_W > 0:
                # appoint recu : la zone se stabilise la ou il equilibre les
                # pertes (le besoin publie reste celui de la consigne)
                t = vol.temperature_equilibre(t_soufflage_C=tsouff,
                                              debit_soufflage_m3h=qsouff)
                vol.t_zone_C = t      # le signal t_zone_C emet l'equilibre
                etat = "appoint %.0f W : zone à l'équilibre" % vol.appoint_chauffage_W
            if vol.paroi is not None:
                # regime etabli : la paroi est a l'equilibre entre T et T_ext
                r_i = vol.paroi.resistance_int_K_W
                r_e = vol.paroi.resistance_ext_K_W
                vol.t_paroi_C = t - (t - vol.t_ext_C) * r_i / (r_i + r_e)

        self.show_result("besoin", fmt(
            besoin / 1000.0 if besoin is not None else None, "%.3f"))
        self.show_result("terr", fmt(t, "%.2f"))
        self.show_result("penv", fmt(vol.pertes_enveloppe_W / 1000.0, "%.3f"))
        self.show_result("pren", fmt(vol.pertes_renouv_W / 1000.0, "%.3f"))
        self.show_result("pc", fmt(vol.capacite_J_K / 1000.0, "%.1f"))
        massif = vol.paroi is not None or vol.sol is not None
        self.show_result("tpar", fmt(vol.t_paroi_C, "%.2f"))
        self.show_result("ppar", fmt(
            (vol.pertes_paroi_W + vol.pertes_sol_W) / 1000.0 if massif else None,
            "%.3f"))
        self.show_result("ean", fmt(vol.besoin_annuel_chauffage_kWh, "%.3f", 1e-3))
        self.show_result("pmax", fmt(vol.puissance_max_chauffage_W, "%.3f", 1e-3))
        self.show_result("hinc", fmt(vol.heures_sous_consigne_h, "%.0f"))
        self.show_result("etat", etat)
        self._publier_horaire(vol, besoin, t)

        # ---- air extrait : sortie du port fluide ----------------------------
        # La zone est parfaitement melangee : l'air extrait est a la temperature
        # de zone et a l'humidite de l'air neuf qui l'a alimentee (le volume ne
        # modelise ni l'humidite produite par les occupants ni la condensation).
        self.value = []
        if air_neuf is not None:
            try:
                from AHU.AirPort.AirPort import AirPort
                sortie = AirPort()
                sortie.w = air_neuf['port'].w
                # air neuf = air extrait + infiltration (sortie hors extraction)
                sortie.F = vol.debit_air_extrait_kg_s(air_neuf['port'].F, t)
                sortie.P = air_neuf['port'].P
                sortie.h = Air_h(T_db=t, w=sortie.w)
                self.value = [air_out(sortie)]
            except Exception as exc:
                self._avertissement_air = (
                    "air extrait non publie (%s)" % str(exc)[:60])
                self.value = [None]
        else:
            self.value = [None]
        return self.value

