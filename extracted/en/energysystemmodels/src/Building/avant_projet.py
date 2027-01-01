# -*- coding: utf-8 -*-
"""Bâtiment d'AVANT-PROJET : une zone ``BuildingRC`` décrite par des surfaces
par orientation, des compositions de parois et une météo EPW.

C'est le montage jugé contre EnergyPlus
(``test/Building/test_buildingrc_avant_projet.py``) : soleil par
``SolarSystem`` (+30 min, ciel de Perez), vitrage connu par ``U`` et ``g``
(:mod:`Building.vitrage`), aucun rayonnement transmis directement dans l'air,
retour par les vitrages. Il n'ajoute aucune physique : il assemble les classes
existantes.

DOMAINE VÉRIFIÉ : une zone, bilan sensible, sans masque ni protection solaire,
consignes constantes, ventilation constante. Accord mesuré avec EnergyPlus
**à coefficients d'échange identiques** ; un EnergyPlus laissant la convection
extérieure dépendre du vent et de la pluie s'écarte davantage, surtout sur le
besoin de froid (voir :func:`simuler_encadrement`).

AUCUNE VALEUR PHYSIQUE PAR DÉFAUT : toutes les données sont à fournir.
"""
from dataclasses import dataclass, replace

from Building.BuildingRC import BuildingRC, Fenetre
from Building.enveloppe import SIGMA, MasseInterne, ParoiOrientee
from Building.vitrage import (modificateur_angle_vitrage,
                              transmission_solaire_normale)
from HeatTransfer.CompositeWall import Object as CompositeWall

#: Azimuts (nord 0, est 90, sud 180, ouest 270).
AZIMUTS = {'N': 0, 'E': 90, 'S': 180, 'O': 270}

#: Plancher : ``'intermediaire'`` (plancher et plafond sont la meme dalle, vue
#: par ses deux faces ; pas de toiture), ``'sur_local'`` (local identique en
#: dessous : arriere adiabatique), ``'sur_sol'`` (temperature imposee dessous).
PLANCHERS = ('intermediaire', 'sur_local', 'sur_sol')

#: Reglages du montage juge contre EnergyPlus (a citer tels quels).
DECALAGE_EPW_MIN = 30.0
MODELE_CIEL = 'perez'


def lire_couches(texte):
    """``"épaisseur_mm|λ|ρ|cp ; ..."`` de l'EXTÉRIEUR vers l'INTÉRIEUR.

    ``ρ = 0`` : couche sans masse (lame d'air, isolant très léger). Pour un
    plancher, l'« intérieur » est le côté de la zone (le dessus du sol)."""
    couches = []
    for rang, morceau in enumerate(
            (m for m in str(texte).split(';') if m.strip()), 1):
        champs = [c.strip().replace(',', '.') for c in morceau.split('|')]
        if len(champs) != 4:
            raise ValueError(
                "couche %d : attendu « epaisseur_mm|lambda|rho|cp », recu %r"
                % (rang, morceau.strip()))
        try:
            e, lam, rho, cp = (float(c) for c in champs)
        except ValueError:
            raise ValueError("couche %d : valeur non numerique dans %r"
                             % (rang, morceau.strip()))
        if not (e > 0 and lam > 0 and rho >= 0 and cp >= 0):
            raise ValueError("couche %d : epaisseur et lambda > 0, rho et cp "
                             ">= 0" % rang)
        couches.append((e / 1000.0, lam, rho, cp))
    if not couches:
        raise ValueError("aucune couche (« epaisseur_mm|lambda|rho|cp ; ... »)")
    return couches


@dataclass
class Batiment:
    """Données d'avant-projet. Surfaces en m2, compositions au format de
    :func:`lire_couches`, coefficients en W/m2.K.

    VALIDATION
    ----------
    BESTEST, Judkoff & Neymark 1995 (NREL/TP-472-6231), intervalles de
    référence de la partie III p. 3-2 à 3-6 (huit logiciels), météo DRYCOLD :
    cas 600 et 900 décrits par cette SAISIE (``zone()`` puis ``simuler``) :

    * 600 : chauffage 4,898 MWh [4,296 ; 5,709], froid 6,844 [6,137 ; 7,964],
      pointes 3,974 kW [3,437 ; 4,354] et 6,418 kW [5,965 ; 6,812] ;
    * 900 : chauffage 1,602 [1,170 ; 2,041], froid 2,731 [2,132 ; 3,415],
      pointes 3,518 [2,850 ; 3,797] et 3,482 [2,888 ; 3,567].

    8 grandeurs sur 8 dans les intervalles. Écarts de description assumés :
    modificateur d'angle déduit de U et g au lieu du tableau 1-8, h extérieur
    du vitrage = celui des parois (29,3 au lieu de 21,0), ciel de Perez,
    solaire intérieur réparti par le modèle. Test :
    test/Building/test_avant_projet_bestest.py (ignoré sans DRYCOLD.mos).
    Pas de scène : la saisie du nœud 995 lit un EPW, la météo BESTEST est au
    format .mos (non versionnée)."""

    volume_m3: float
    #: Surfaces OPAQUES des facades ``{'N': m2, 'E': m2, 'S': m2, 'O': m2}``.
    murs_m2: dict
    #: Surfaces des BAIES (vitre + cadre) par facade, memes cles.
    fenetres_m2: dict
    couches_mur: str
    u_fenetre_W_m2K: float
    g_fenetre: float
    fraction_cadre: float

    toiture_m2: float
    couches_toiture: str
    plancher_m2: float
    type_plancher: str
    couches_plancher: str
    t_sous_plancher_C: float

    #: Cloisons dont les DEUX faces donnent dans la zone.
    cloisons_m2: float
    couches_cloisons: str
    #: Murs mitoyens d'un local identique : surface vue de la zone,
    #: composition symetrique complete.
    mitoyens_m2: float
    couches_mitoyens: str

    absorptance_ext: float
    emissivite_ext: float
    h_conv_ext_W_m2K: float
    h_conv_int_mur_W_m2K: float
    h_conv_int_horizontal_W_m2K: float
    h_rad_int_W_m2K: float
    absorptance_solaire_int: float
    albedo_sol: float

    debit_renouv_m3h: float
    apports_internes_W: float
    fraction_radiative_apports: float
    t_consigne_chaud_C: float
    t_consigne_froid_C: float

    def h_ext(self):
        """Echange exterieur : convection + part radiative linearisee a
        10 degC (4 eps sigma T3)."""
        return (self.h_conv_ext_W_m2K
                + 4 * self.emissivite_ext * SIGMA * 283.15 ** 3)

    def zone(self):
        """La zone ``BuildingRC`` correspondante."""
        if self.type_plancher not in PLANCHERS:
            raise ValueError("type_plancher %r inconnu (%s)"
                             % (self.type_plancher, ", ".join(PLANCHERS)))
        inconnues = (set(self.murs_m2) | set(self.fenetres_m2)) - set(AZIMUTS)
        if inconnues:
            raise ValueError("orientation inconnue : %s (N, E, S, O)"
                             % ", ".join(sorted(inconnues)))
        surfaces = (list(self.murs_m2.values())
                    + list(self.fenetres_m2.values())
                    + [self.toiture_m2, self.plancher_m2, self.cloisons_m2,
                       self.mitoyens_m2])
        if any(s < 0 for s in surfaces):
            raise ValueError("une surface est negative")
        if not self.plancher_m2 > 0:
            raise ValueError("surface de plancher requise")
        if self.type_plancher == 'intermediaire' and self.toiture_m2:
            raise ValueError(
                "plancher intermediaire : la dalle fait deja office de "
                "plafond ; une toiture impose 'sur_local' ou 'sur_sol'")

        h_ext = self.h_ext()
        h_mur = self.h_conv_int_mur_W_m2K
        h_hor = self.h_conv_int_horizontal_W_m2K

        def mur(texte, surface, h_int, h_exterieur):
            paroi = CompositeWall(he=h_exterieur, hi=h_int, A=surface)
            for e, lam, rho, cp in lire_couches(texte):
                paroi.add_layer(e, conductivity=lam,
                                capacite_volumique=rho * cp)
            return paroi

        parois = [ParoiOrientee(
            mur(self.couches_mur, s, h_mur, h_ext), AZIMUTS[o], 90,
            self.absorptance_ext, self.emissivite_ext)
            for o, s in self.murs_m2.items() if s > 0]
        if self.toiture_m2 > 0:
            parois.append(ParoiOrientee(
                mur(self.couches_toiture, self.toiture_m2, h_hor, h_ext),
                180, 0, self.absorptance_ext, self.emissivite_ext))

        angle = transmission = None
        if any(s > 0 for s in self.fenetres_m2.values()):
            transmission = transmission_solaire_normale(self.u_fenetre_W_m2K,
                                                        self.g_fenetre)
            angle = modificateur_angle_vitrage(self.u_fenetre_W_m2K,
                                               self.g_fenetre)
        fenetres = [Fenetre(
            s, self.u_fenetre_W_m2K, azimut_deg=AZIMUTS[o], inclinaison_deg=90,
            facteur_g=self.g_fenetre, fraction_cadre=self.fraction_cadre,
            modificateur_angle=angle, transmission_solaire=transmission,
            h_int_conv_W_m2K=h_mur if self.h_rad_int_W_m2K else None,
            emissivite=self.emissivite_ext, h_ext_W_m2K=h_ext)
            for o, s in self.fenetres_m2.items() if s > 0]

        masses = []
        if self.cloisons_m2 > 0:
            masses.append(MasseInterne(
                mur(self.couches_cloisons, self.cloisons_m2, h_mur, h_mur),
                deux_faces=True))
        if self.mitoyens_m2 > 0:
            # moitie de la surface avec ses deux faces = plan median adiabatique
            masses.append(MasseInterne(
                mur(self.couches_mitoyens, self.mitoyens_m2 / 2, h_mur, h_mur),
                deux_faces=True))
        if self.type_plancher == 'sur_sol':
            parois.append(ParoiOrientee(
                mur(self.couches_plancher, self.plancher_m2, h_hor, 1000.0),
                180, 180, 0.0, 0.0,
                temperature_imposee_C=self.t_sous_plancher_C, plancher=True))
        else:
            masses.append(MasseInterne(
                mur(self.couches_plancher, self.plancher_m2, h_hor, h_hor),
                deux_faces=self.type_plancher == 'intermediaire',
                plancher=True))

        return BuildingRC(
            self.volume_m3, 10.0, parois=parois, fenetres=fenetres,
            masses_internes=masses, debit_renouv_m3h=self.debit_renouv_m3h,
            apports_internes_W=self.apports_internes_W,
            fraction_radiative_apports=self.fraction_radiative_apports,
            t_consigne_C=self.t_consigne_chaud_C,
            t_consigne_froid_C=self.t_consigne_froid_C,
            h_rad_int_W_m2K=self.h_rad_int_W_m2K,
            absorptance_solaire_interieure=self.absorptance_solaire_int,
            masse_volumique_variable=False)


def lire_meteo_epw(chemin):
    """``(donnees horaires, site)`` d'un fichier EPW, par ``pvlib``.

    ANCIEN NOM, conservé : la lecture des fichiers météo est le rôle de
    :mod:`Building.meteo` (:func:`Building.meteo.lire_meteo_epw`), que cette
    enveloppe appelle. Le bâtiment reçoit la météo en argument."""
    from Building.meteo import lire_meteo_epw as lire

    return lire(chemin)


def _meteo(donnees, site):
    """``(donnees, site)`` : tels quels, ou tirés d'une
    :class:`Building.meteo.MeteoHoraire` passée à la place de ``donnees``."""
    if site is None and hasattr(donnees, "donnees") and hasattr(donnees,
                                                                "site"):
        return donnees.donnees, donnees.site
    if site is None:
        raise ValueError("site de la meteo requis (latitude, longitude, "
                         "altitude), ou une MeteoHoraire")
    return donnees, site


def simuler(batiment, donnees, site=None, chauffage_actif=None,
            froid_actif=None, jours_prechauffage=60):
    """Simule l'année et rend la zone (résultats dans ses attributs).

    La météo est REÇUE : ``donnees`` et ``site`` (ceux d'un lecteur de
    :mod:`Building.meteo`), ou une :class:`Building.meteo.MeteoHoraire` seule
    (``simuler(batiment, meteo)``). Aucun fichier n'est ouvert ici."""
    donnees, site = _meteo(donnees, site)
    zone = batiment.zone()
    zone.calculer_ensoleillement(
        donnees, site['latitude'], site['longitude'], site['altitude'],
        albedo=batiment.albedo_sol, decalage_position_min=DECALAGE_EPW_MIN,
        modele_ciel=MODELE_CIEL)
    zone.simuler_annee(chauffage_actif=chauffage_actif,
                       froid_actif=froid_actif,
                       jours_prechauffage=jours_prechauffage)
    return zone


def resultats(zone):
    """Besoins (kWh) et puissances maximales (W) de l'année."""
    import numpy as np

    froid = -np.minimum(np.array(zone.q_chauffage_horaire_W), 0.0)
    return {'besoin_chauffage_kWh': zone.besoin_annuel_chauffage_kWh,
            'besoin_froid_kWh': float(froid.sum() / 1000),
            'puissance_max_chauffage_W': zone.puissance_max_chauffage_W,
            'puissance_max_froid_W': float(froid.max())}


def simuler_encadrement(batiment, donnees, site=None,
                        h_conv_ext_autre_W_m2K=None, **options):
    """Le même bâtiment avec DEUX convections extérieures, et pour chaque
    résultat ``(mini, maxi)``.

    La convection extérieure est la donnée qui pèse le plus sur la comparaison
    avec un EnergyPlus « par défaut ». Sur les 32 cas du dernier étage, avec 20
    et 5 W/m2.K : les 32 pointes de froid tombent à moins de 10 % de
    l'intervalle, 75 % des besoins de froid, mais la moitié seulement des
    besoins de chauffage. Ce n'est PAS un intervalle de confiance.

    Météo reçue comme pour :func:`simuler` ; avec une ``MeteoHoraire``,
    ``simuler_encadrement(batiment, meteo, h_conv_ext_autre_W_m2K=5.0)``."""
    donnees, site = _meteo(donnees, site)
    if h_conv_ext_autre_W_m2K is None:
        raise ValueError("h_conv_ext_autre_W_m2K requis (seconde convection "
                         "exterieure)")
    a = resultats(simuler(batiment, donnees, site, **options))
    autre = replace(batiment, h_conv_ext_W_m2K=h_conv_ext_autre_W_m2K)
    b = resultats(simuler(autre, donnees, site, **options))
    return a, {k: (min(a[k], b[k]), max(a[k], b[k])) for k in a}
