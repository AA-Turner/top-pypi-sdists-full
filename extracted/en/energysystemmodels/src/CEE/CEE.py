
"""Fiches CEE -- calcul du volume de certificats et du montant associe.

⚠️ UN COEFFICIENT CEE EST UNE DONNEE REGLEMENTAIRE ET DATEE (story 80-20)
-------------------------------------------------------------------------
Quand l'arrete change, l'ancienne valeur devient FAUSSE -- et le code
continue de la rendre sans rien signaler. La consequence n'est pas une
imprecision de calcul, c'est une VALORISATION FAUSSE, donc financiere et de
conformite.

Ce defaut NE SE VOIT DANS AUCUN TEST DE SORTIE : un coefficient perime
produit un nombre parfaitement plausible. D'ou `FICHE_VERSIONS` et
`fiche_version()`, qui rendent la base reglementaire VISIBLE, et signalent
explicitement quand elle est INCONNUE.

`FICHE_VERSIONS` ne contient que ce qui a ete VERIFIE contre le document
officiel. Une fiche absente de ce registre n'est pas une fiche sans version :
c'est une fiche dont la version n'a pas ete verifiee. La difference est
ecrite dans `fiche_version()`, elle n'est pas laissee a l'interpretation.

DATE D'ENGAGEMENT : UNE FICHE N'EST APPLICABLE QUE SUR SA PERIODE
-----------------------------------------------------------------
Chaque fiche porte une date de debut et, le cas echeant, une date de fin
(`validite.py`, catalogue officiel de 276 fiches depuis 2015 ; `None` = pas
de fin connue). Tout calcul -- `calcul_CEE` comme l'appel direct d'une
fonction de fiche -- accepte `date_engagement` (alias `date_execution`,
`date_commande`) : la date d'acceptation du devis / de commande, qui fait
foi. Par defaut, la date du jour (date de la simulation).
Si la fiche n'est pas applicable a cette date, le resultat vaut 0 MWh cumac
et une `FicheNonApplicableWarning` le dit. Si les coefficients codes ne sont
pas ceux de la version en vigueur, une `VersionFicheWarning` le dit.

MONTANT, PAS ELIGIBILITE
------------------------
Ce module calcule le MONTANT d'une operation supposee eligible. Il ne verifie
AUCUNE condition d'eligibilite. Pour IND-UT-134, restent hors code :
  - pas de pas de collecte superieur a 10 minutes ;
  - historique glissant conserve ;
  - alarme explicite sur derive ;
  - duree de vie de 6 ans du systeme de mesurage.
Ces conditions relevent des exigences de plan de mesurage (NF EN 17267,
NF ISO 50015, FD X 30-148). Les verifier est une story a part -- celle-ci
ecrit la frontiere, elle ne la deplace pas.

⚠️ LES NORMES M&V NE FOURNISSENT AUCUNE EQUATION. ANSI/ASHRAE 111, IPMVP,
NF ISO 50015 et NF EN 17267 cadrent une DEMARCHE de mesure et de
verification. Ne jamais ecrire qu'un calcul d'ici << vient de l'IPMVP >> ou
<< de l'ASHRAE 111 >> : leur portee est la methode, pas la formule.
"""

import contextvars
import functools
import json
import math
import os
import re
import warnings

from . import bonifications as _bonifications
from ._commun import choisir as _choisir
from ._commun import fraction as _fraction
from .validite import (FicheNonApplicableWarning, VersionFicheWarning,
                       alerter, fiches_applicables, normaliser_date,
                       validite_fiche)

euro_MWhcumac=5.0 #euro/MWhcumac

# --------------------------------------------------------------------------
# Prix du MWh cumac -- PARAMETRE DATE, pas une constante physique
# --------------------------------------------------------------------------

EURO_MWHCUMAC_DEFAUT = 5.0
"""Valeur historique du module, CONSERVEE telle quelle.

⚠️ Ce n'est pas une constante : le prix du MWh cumac est un PRIX DE MARCHE,
qui varie, et dont le montant en euros depend LINEAIREMENT. La valeur 5,0
etait ecrite en globale de module, sans date ni source. Elle est conservee
pour ne changer aucun resultat, mais elle porte desormais son statut.

`euro_MWhcumac` reste une globale pour ne pas casser les appelants ; les
fiches acceptent en plus un parametre optionnel `prix_mwh_cumac` dont la
valeur par defaut None retombe sur la globale -- comportement inchange.
"""

EURO_MWHCUMAC_SOURCE = (
    "prix de marche NON DATE et NON SOURCE, herite du module. A renseigner "
    "au moment de l'emploi : le montant en euros lui est proportionnel."
)


# --------------------------------------------------------------------------
# Versions reglementaires VERIFIEES des fiches
# --------------------------------------------------------------------------

FICHE_VERSIONS = {
    'IND_UT_134': {
        'version': 'A35.2',
        'titre': "Systeme de mesurage d'indicateurs de performance energetique",
        'verifie_le': '2026-08-10',
        'verification': (
            "12 constantes verifiees une a une contre la fiche officielle "
            "v. A35.2 : 29,4 kWh cumac/kW ; coefficients de fonctionnement "
            "1 / 2,2 / 3 / 4,2 ; facteur F 1 / 1,96 / 2,89 / 3,78 / 4,63 / "
            "5,45 ; et la formule. TOUTES EXACTES."
        ),
        'arrete': (
            "reference d'arrete NON RENSEIGNEE -- la fiche officielle a ete "
            "verifiee mais l'arrete qui la porte n'a pas ete releve."
        ),
    },
}
"""Versions reglementaires VERIFIEES. Une fiche absente n'a pas ete verifiee."""


class VersionFicheInconnueError(KeyError):
    """La base reglementaire d'une fiche n'est pas connue.

    Levee par `fiche_version(..., strict=True)`. Sous-classe de KeyError pour
    rester rattrapable, mais nomme la cause : ce n'est pas une cle absente,
    c'est une valorisation dont on ne peut pas garantir la base legale.
    """


def fiche_version(nom_fiche, strict=False):
    """Base reglementaire d'une fiche, ou signalement explicite de son absence.

    Rend un dictionnaire portant au moins `version` et `statut`. Pour une
    fiche non verifiee, `version` vaut None et `statut` vaut
    'version_inconnue' -- JAMAIS un montant presente comme si sa base
    reglementaire etait etablie (AC3).

    `strict=True` leve `VersionFicheInconnueError` au lieu de signaler, pour
    les appelants qui refusent de valoriser sans base connue.
    """
    connue = FICHE_VERSIONS.get(nom_fiche)
    if connue is not None:
        info = dict(connue)
        info['statut'] = 'version_verifiee'
        info['fiche'] = nom_fiche
        return info
    if strict:
        raise VersionFicheInconnueError(
            "fiche %r : version reglementaire NON VERIFIEE. Un coefficient "
            "perime produit un montant plausible et faux -- refuser de "
            "valoriser plutot que de publier une base legale inconnue."
            % (nom_fiche,))
    return {
        'fiche': nom_fiche,
        'version': None,
        'statut': 'version_inconnue',
        'avertissement': (
            "la version reglementaire de cette fiche n'a PAS ete verifiee. "
            "Le montant rendu peut reposer sur un coefficient perime, sans "
            "que rien ne le signale dans le resultat."
        ),
    }
H1=[1,2,3,5,8,10,14,15,19,21,23,25,27,28,38,39,42,43,45,51,52,54,55,57,58,59,60,61,62,63,67,68,69,70,71,73,74,75,76,77,78,80,87,88,89,90,91,92,93,94,95,975]
H2=[4,7,9,12,16,17,18,22,24,26,29,31,32,33,35,36,37,40,41,44,46,47,48,49,50,53,56,64,65,72,79,81,82,84,85,86]
H3=[6,11,13,20,30,34,66,83,971,972,973,974,976]

#################################Transport#########################

def _valeur_admise(fiche, nom, valeur, admises):
    if valeur not in admises:
        raise ValueError("%s : %s = %r inconnu. Valeurs admises : %s."
                         % (fiche, nom, valeur, ", ".join(map(repr, admises))))


def TRA_EQ_101(longueur_uti,nb_voyage_an,nb_uti):
    """Unité de transport intermodal rail-route.

    `longueur_uti` : 'UTIinf9' ou 'UTIsup9'. `nb_voyage_an` est un nombre de
    voyages PAR AN : un relevé de six mois est à doubler avant l'appel
    (TRA_EQ_108, 109, 110 et 120 le doublent elles-mêmes)."""
    global euro_MWhcumac
    _valeur_admise("TRA-EQ-101", "longueur_uti", longueur_uti, ("UTIinf9", "UTIsup9"))

    if longueur_uti=="UTIinf9":
        kWh_cumac=9300*(float(nb_voyage_an)*float(nb_uti))
    if longueur_uti=="UTIsup9":
        kWh_cumac=18500*(float(nb_voyage_an)*float(nb_uti))
    MWh_cumac=kWh_cumac/1000
    euro=MWh_cumac*euro_MWhcumac

    value = {
         "fiche_cee": "TRA_EQ_101",
         "titre": "Unité de transport intermodal pour le transport combiné rail-route",
        "euro_MWhcumac": euro_MWhcumac,
        "MWh_cumac": MWh_cumac,
        "euro": euro,
    }
 
    # Dictionary to JSON Object using dumps() method
    # Return JSON Object
    return json.dumps(value,ensure_ascii=False)

def TRA_EQ_107(type_bateau,bassin_navigation,nb_voyage_uti):
    """Unité de transport intermodal fluvial-route.

    `nb_voyage_uti` est un nombre de voyages PAR AN : un relevé de six mois est
    à doubler avant l'appel (TRA_EQ_108, 109, 110 et 120 le doublent
    elles-mêmes)."""
    global euro_MWhcumac
    _valeur_admise("TRA-EQ-107", "type_bateau", type_bateau, (
        "Bateau DEK (1 000 t)", "Bateau RHK (1 350 t)",
        "Bateau Grand Rhénan (2 500 t)", "Bateau Convois (4 400 t)"))
    _valeur_admise("TRA-EQ-107", "bassin_navigation", bassin_navigation, (
        "Seine", "Rhône", "Nord Pas-de-Calais", "Rhin/Moselle", "Interbassin"))

    if type_bateau=="Bateau DEK (1 000 t)":
        if bassin_navigation=="Seine":
            Ga=3800
        if bassin_navigation=="Rhône":
            Ga=3200 
        if bassin_navigation=="Nord Pas-de-Calais":
            Ga=3300 
        if bassin_navigation=="Rhin/Moselle":
            Ga=1200 
        if bassin_navigation=="Interbassin":
            Ga=2900
    if type_bateau=="Bateau RHK (1 350 t)":
        if bassin_navigation=="Seine":
            Ga=7900 
        if bassin_navigation=="Rhône":
            Ga=7500  
        if bassin_navigation=="Nord Pas-de-Calais":
            Ga=4000 
        if bassin_navigation=="Rhin/Moselle":
            Ga=2600 
        if bassin_navigation=="Interbassin":
            Ga=5500
    if type_bateau=="Bateau Grand Rhénan (2 500 t)":
        if bassin_navigation=="Seine":
            Ga=8500 
        if bassin_navigation=="Rhône":
            Ga=7800 
        if bassin_navigation=="Nord Pas-de-Calais":
            Ga=4700
        if bassin_navigation=="Rhin/Moselle":
            Ga=4100
        if bassin_navigation=="Interbassin":
            Ga=6300

    if type_bateau=="Bateau Convois (4 400 t)":
        if bassin_navigation=="Seine":
            Ga=9000
        if bassin_navigation=="Rhône":
            Ga=8500 
        if bassin_navigation=="Nord Pas-de-Calais":
            Ga=8300
        if bassin_navigation=="Rhin/Moselle":
            Ga=6500 
        if bassin_navigation=="Interbassin":
            Ga=8000

    
    kWh_cumac=Ga*float(nb_voyage_uti)
    MWh_cumac=kWh_cumac/1000
    euro=MWh_cumac*euro_MWhcumac

    value = {
         "fiche_cee": "TRA_EQ_107",
         "titre": "Unité de transport intermodal pour le transport combiné fluvial-route",
        "euro_MWhcumac": euro_MWhcumac,
        "MWh_cumac": MWh_cumac,
        "euro": euro,
    }
 
    # Dictionary to JSON Object using dumps() method
    # Return JSON Object
    return json.dumps(value,ensure_ascii=False)

def TRA_EQ_108(type_ligne,nb_voyage_ligne,distance_routiere_france=None,distance_feroviaire_france=None,
               version_fiche=None):
    """Wagon d'autoroute ferroviaire.

    vA37-6 (depuis le 01/04/2020, PDF vérifié, formule lue sur l'image) :
      ligne i hors Calais-Folkstone : (145 x dri - 72 x dfi) x 2 x Vi
      Calais-Folkstone              : 6 290 x 2 x V
    ⚠️ L'ancien code omettait le facteur 2 : depuis le 01/04/2020 il rendait
    la MOITIÉ du volume. Il reste employé pour les dates antérieures, sans
    que sa version ait été vérifiée. Un total négatif est ramené à 0
    (règle héritée, que la fiche n'écrit pas)."""
    global euro_MWhcumac

    facteur = 2 if version_fiche in (None, "A37-6") else 1
    if type_ligne not in ("Calais_Folkstone", "Autre"):
        raise ValueError("TRA-EQ-108 : type_ligne %r inconnu (attendu "
                         "'Calais_Folkstone' ou 'Autre')." % (type_ligne,))
    if type_ligne=="Calais_Folkstone":
        kWh_cumac=6290*facteur*float(nb_voyage_ligne)
    if type_ligne=="Autre":
        kWh_cumac=(145*float(distance_routiere_france)-72*float(distance_feroviaire_france))*facteur*float(nb_voyage_ligne)
        if kWh_cumac<0:
            kWh_cumac=0

    MWh_cumac=kWh_cumac/1000
    euro=MWh_cumac*euro_MWhcumac

    value = {
         "fiche_cee": "TRA_EQ_108",
         "titre": "Wagon d'autoroute ferroviaire",
        "euro_MWhcumac": euro_MWhcumac,
        "MWh_cumac": MWh_cumac,
        "euro": euro,
    }
 
    # Dictionary to JSON Object using dumps() method
    # Return JSON Object
    return json.dumps(value,ensure_ascii=False)


# ########################################Industrie##################################
#fonctionnement : "1*8h" ,"2*8h" ,"8h_ArrWE" ,"3*8h_sansArrWE"
#Equipement_type : "pump","fan","air compressor","chiller"
#puissance_nominale : <=1000 kW , Puissance électrique nominale du moteur entraînant le système moto-régulé (en kW)
#Heat_Use : "chauffage de locaux","ECS","procédé industriel"
# puissance_nominale : Puissance nominal de l'échangeur ou au max la puissance électrique nominale du compresseur

def IND_UT_103(fonctionnement, Department, Heat_Use, puissance_nominale):

    global euro_MWhcumac
    global H1,H2,H3

    _choisir(_MODE_COEF, fonctionnement, "fonctionnement", "IND-UT-103")
    _choisir(dict.fromkeys(("chauffage de locaux", "ECS", "procédé industriel")), Heat_Use,
             "Heat_Use", "IND-UT-103")
    if Heat_Use != "procédé industriel" and Department not in H1 + H2 + H3:
        raise ValueError("IND-UT-103 : Department = %r inconnu (numéro entier du département "
                         "attendu, ex. 38)." % (Department,))

    if Heat_Use=="chauffage de locaux" or Heat_Use=="ECS":

        if Department in H1:
            if fonctionnement=="1*8h" :
                kWhcumac_kW=6400
            if fonctionnement=="2*8h" :
                kWhcumac_kW=15900
            if fonctionnement=="3*8h_ArrWE" :
                kWhcumac_kW=19700
            if fonctionnement=="3*8h_sansArrWE":
                kWhcumac_kW=26700              

        if Department in H2:
            if fonctionnement=="1*8h" :
                kWhcumac_kW=6000
            if fonctionnement=="2*8h" :
                kWhcumac_kW=15000
            if fonctionnement=="3*8h_ArrWE" :
                kWhcumac_kW=18600
            if fonctionnement=="3*8h_sansArrWE":
                kWhcumac_kW=25200

        if Department in H3:
            if fonctionnement=="1*8h" :
                kWhcumac_kW=5000
            if fonctionnement=="2*8h" :
                kWhcumac_kW=12600
            if fonctionnement=="3*8h_ArrWE" :
                kWhcumac_kW=15600
            if fonctionnement=="3*8h_sansArrWE":
                kWhcumac_kW=21100

    if Heat_Use=="procédé industriel":
        if fonctionnement=="1*8h" :
            kWhcumac_kW=10300
        if fonctionnement=="2*8h" :
            kWhcumac_kW=25600
        if fonctionnement=="3*8h_ArrWE" :
            kWhcumac_kW=31800
        if fonctionnement=="3*8h_sansArrWE":
            kWhcumac_kW=43100

    kWh_cumac=kWhcumac_kW*puissance_nominale
    MWh_cumac=kWh_cumac/1000
    euro=MWh_cumac*euro_MWhcumac

    return "Système de récupération de chaleur sur un compresseur d’air : ",MWh_cumac, euro

#: IND-UT-131 vA37-2 (depuis le 01/04/2020, PDF vérifié) :
#: (borne basse exclue, borne haute incluse, kWhc/m si D < 508 mm, kWhc/m2 sinon)
IND_UT_131_A37_2 = (
    (-80, -10, 300, 450),
    (-10, 10, 180, 400),
    (40, 100, 1050, 1300),
    (100, 300, 1900, 2050),
    (300, math.inf, 1850, 1850),
)


def _ind_ut_131_a37_2(fonctionnement, T, S, L):
    for bas, haut, par_m, par_m2 in IND_UT_131_A37_2:
        if bas < T <= haut:
            break
    else:
        raise ValueError(
            "IND-UT-131 vA37-2 : température du fluide %r °C hors des plages "
            "de la fiche (-80 < T <= 10 ou T > 40)." % (T,))
    coef = _mode_coef(fonctionnement)
    return par_m2 * coef * S if S is not None else par_m * coef * L


def IND_UT_131(*Data, version_fiche=None):
    #fonctionnement,  Temperature,Geometry,S (Plan)
    #fonctionnement,Temperature, Geometry ,D,L (Cylindre)
    # vA37-2 (depuis le 01/04/2020, vérifiée) : IND_UT_131_A37_2. Avant :
    # ancien code ci-dessous, version NON vérifiée.

    fonctionnement=Data[0]
    Temperature=Data[1]
    Geometery=Data[2]
    L=None
    if Geometery=="cylindre":
        D=Data[3]
        L=Data[4]
        if D>=508:
            S=3.141592653589793*D/1000*L
        if D<508:
            S=None
    elif Geometery=="plan":
        S=Data[3]
    else:
        raise ValueError("IND-UT-131 : Geometry %r inconnue (attendu "
                         "'cylindre' ou 'plan')." % (Geometery,))

    if version_fiche in (None, "A37-2"):
        kWh_cumac = _ind_ut_131_a37_2(fonctionnement, float(Temperature), S, L)
        MWh_cumac = kWh_cumac / 1000
        return ("Isolation thermique des parois planes ou cylindriques sur des "
                "installations industrielles (France métropolitaine) : ",
                MWh_cumac, MWh_cumac * euro_MWhcumac)

    if fonctionnement=="1*8h" :
        Coef=1.0
    if fonctionnement=="2*8h" :
        Coef=2.2
    if fonctionnement=="3*8h_ArrWE" :
        Coef=3.0
    if fonctionnement=="3*8h_sansArrWE":
        Coef=4.2
    
    if S is not None:
        print("equation plan ou grand diamètre")
        if -60 < Temperature <=0:
            kWhcumac_m2=80
        if 0 < Temperature <=40:
            kWhcumac_m2=0
        if 40 < Temperature <=100:
            kWhcumac_m2=190
        if 100 < Temperature <=300:
            kWhcumac_m2=490
        if 300 < Temperature <=600:
            kWhcumac_m2=1100
        kWh_cumac=kWhcumac_m2*Coef*S
    

    else:
        print("equation cylindre avec D<508 mm")
        if -60 < Temperature <=0:
            kWhcumac_m=53
        if 0 < Temperature <=40:
            kWhcumac_m=0
        if 40 < Temperature <=100:
            kWhcumac_m=110
        if 100 < Temperature <=300:
            kWhcumac_m=310
        if 300 < Temperature <=600:
            kWhcumac_m=850
        kWh_cumac=kWhcumac_m*Coef*L

    MWh_cumac=kWh_cumac/1000
    euro=MWh_cumac*euro_MWhcumac
    

    return "Isolation thermique des parois planes ou cylindriques sur des installations industrielles (France métropolitaine) : ",MWh_cumac, euro

def IND_UT_130(fonctionnement,puissance_nominale):
    global euro_MWhcumac
    _choisir(_MODE_COEF, fonctionnement, "fonctionnement", "IND-UT-130")
    if puissance_nominale<=20000:
        
        
        if fonctionnement=="1*8h" :
            kWhcumac_kW=340
        if fonctionnement=="2*8h" :
            kWhcumac_kW=740
        if fonctionnement=="3*8h_ArrWE" :
            kWhcumac_kW=1000
        if fonctionnement=="3*8h_sansArrWE"  :
            kWhcumac_kW=1400
        
       

       
            
        kWh_cumac=kWhcumac_kW*puissance_nominale
        MWh_cumac=kWh_cumac/1000
        euro=MWh_cumac*euro_MWhcumac

    else:
        MWh_cumac=0
        euro=0
    return "Condenseur sur les effluents gazeux d’une chaudière de production de vapeur : ",MWh_cumac, euro,

# Facteur F par duree de contrat -- fiche IND-UT-134 v. A35.2, verifie.
IND_UT_134_F = {1: 1, 2: 1.96, 3: 2.89, 4: 3.78, 5: 4.63}
IND_UT_134_F_MAX = 5.45      # applique des 6 ans et au-dela

# Coefficient de fonctionnement -- fiche IND-UT-134 v. A35.2, verifie.
IND_UT_134_FONCTIONNEMENT = {
    "1*8h": 1,
    "2*8h": 2.2,
    "3*8h_ArrWE": 3,
    "3*8h_sansArrWE": 4.2,
}

IND_UT_134_KWHCUMAC_KW = 29.4    # kWh cumac / kW, fiche v. A35.2


def _ind_ut_134_facteur_duree(duree_contrat):
    """Facteur F de IND-UT-134, avec erreur explicite hors des cas enumeres.

    ⚠️ REMPLACE UNE CASCADE DE `if` SANS `else` (story 80-20). Pour
    `duree_contrat = 2,5` -- ou toute valeur non entiere entre 1 et 5 --
    AUCUNE branche ne s'executait, `F` n'etait jamais lie, et la ligne
    suivante levait un `UnboundLocalError` qui ne disait rien de la cause.

    ⚠️ ET L'EGALITE ETAIT FLOTTANTE (`duree_contrat == 1.0`) : meme famille
    de defaut que `cumulative_delta_H == 0` de PinchAnalysis (story 80-19),
    deuxieme occurrence dans un module sans rapport. La comparaison passe
    desormais par un arrondi a l'entier, avec verification que la valeur
    fournie EST bien entiere.
    """
    if duree_contrat is None:
        raise ValueError(
            "IND_UT_134 : duree_contrat doit etre fournie (annees).")
    if duree_contrat >= 6.0:
        return IND_UT_134_F_MAX
    entier = int(round(duree_contrat))
    if abs(duree_contrat - entier) > 1e-9 or entier not in IND_UT_134_F:
        raise ValueError(
            "IND_UT_134 : duree_contrat = %r hors des cas de la fiche. La "
            "fiche v. A35.2 n'enumere que 1, 2, 3, 4, 5 annees et >= 6 ; "
            "elle ne definit AUCUNE interpolation. Valeurs admises : %s ou "
            ">= 6." % (duree_contrat, sorted(IND_UT_134_F)))
    return IND_UT_134_F[entier]


def _ind_ut_134_coefficient(fonctionnement):
    """Coefficient de fonctionnement, avec erreur explicite si inconnu.

    ⚠️ Meme defaut que ci-dessus : une chaine inattendue laissait
    `kWh_cumac` non lie.
    """
    try:
        return IND_UT_134_FONCTIONNEMENT[fonctionnement]
    except KeyError:
        raise ValueError(
            "IND_UT_134 : fonctionnement %r inconnu. Valeurs admises par la "
            "fiche v. A35.2 : %s."
            % (fonctionnement, ', '.join(sorted(IND_UT_134_FONCTIONNEMENT)))
        ) from None


def IND_UT_134(fonctionnement, duree_contrat, puissance_nominale,
               prix_mwh_cumac=None):
    """Fiche CEE IND-UT-134 -- systeme de mesurage d'IPE.

    ⚠️ Calcule le MONTANT, pas l'ELIGIBILITE : voir la docstring du module.

    `prix_mwh_cumac` est optionnel ; None retombe sur la globale
    `euro_MWhcumac`, donc le comportement par defaut est INCHANGE.
    """
    global euro_MWhcumac
    prix = euro_MWhcumac if prix_mwh_cumac is None else prix_mwh_cumac

    F = _ind_ut_134_facteur_duree(duree_contrat)
    coefficient = _ind_ut_134_coefficient(fonctionnement)

    kWh_cumac = IND_UT_134_KWHCUMAC_KW * coefficient * puissance_nominale * F
    MWh_cumac=kWh_cumac/1000
    euro = MWh_cumac * prix
    euro_MWhcumac_utilise = prix

    # données de Outlet
    version = fiche_version('IND_UT_134')
    value = {
         "fiche_cee": "IND_UT_134",
         "titre": "Système de mesurage d’indicateurs de performance énergétique",
        "euro_MWhcumac": euro_MWhcumac_utilise,
        "MWh_cumac": MWh_cumac,
        "euro": euro,
        # Story 80-20 : la base reglementaire voyage AVEC le montant. Sans
        # elle, un coefficient perime rend un nombre plausible et faux.
        "version_fiche": version['version'],
        "statut_version": version['statut'],
        "prix_mwh_cumac_source": EURO_MWHCUMAC_SOURCE,
        "perimetre": "montant uniquement -- l'eligibilite n'est PAS verifiee",
    }
 
    # Dictionary to JSON Object using dumps() method
    # Return JSON Object
    return json.dumps(value,ensure_ascii=False)

#: IND-UT-135 vA31-1, section 5 : kWh cumac par kW selon la température de
#: consigne du réseau, [12 ; 15[, [15 ; 18[ et [18 ; 21] °C.
_IND_UT_135 = {"H1": (7400, 9900, 12300), "H2": (4900, 8200, 11500),
               "H3": (3300, 5800, 9000)}


def IND_UT_135(fonctionnement, Department, Supply_Temperature, puissance_nominale):
    """Freecooling par eau de refroidissement en substitution d'un groupe
    froid (v A31-1).

    kWh cumac = montant(zone, consigne) x coefficient de fonctionnement x P.
    Supply_Temperature : température de consigne du réseau hydraulique, au
    départ du groupe (°C), de 12 à 21 °C inclus. Hors de cette plage la fiche
    ne donne aucun montant : ValueError. P : puissance électrique nominale du
    groupe de production de froid (kW).
    Source : fiche vA31-1, section 5."""
    montants = _IND_UT_135[_zone_climatique(Department=Department)]
    if not 12 <= Supply_Temperature <= 21:
        raise ValueError(
            "IND-UT-135 : Supply_Temperature = %r °C hors de la plage de la "
            "fiche, 12 à 21 °C (température de consigne du réseau "
            "hydraulique, au départ du groupe froid)." % (Supply_Temperature,))
    if Supply_Temperature < 15:
        kWhcumac_kW = montants[0]
    elif Supply_Temperature < 18:
        kWhcumac_kW = montants[1]
    else:
        kWhcumac_kW = montants[2]

    kWh_cumac = kWhcumac_kW * _mode_coef(fonctionnement) * puissance_nominale
    MWh_cumac = kWh_cumac / 1000
    euro = MWh_cumac * euro_MWhcumac

    return "Freecooling par eau de refroidissement en substitution d’un groupe froid : ", MWh_cumac, euro

def IND_UT_136(fonctionnement, Equipement_type,puissance_nominale):
    global euro_MWhcumac
    _choisir(_MODE_COEF, fonctionnement, "fonctionnement", "IND-UT-136")
    _choisir(dict.fromkeys(("pump", "fan", "air compressor", "chiller")), Equipement_type,
             "Equipement_type", "IND-UT-136")


    if puissance_nominale<=1000:
        if Equipement_type=="pump" or Equipement_type=="fan":
        
            if fonctionnement=="1*8h" :
                kWh_cumac=7800*puissance_nominale
            if fonctionnement=="2*8h" :
                kWh_cumac=17100*puissance_nominale
            if fonctionnement=="3*8h_ArrWE" :
                kWh_cumac=23300*puissance_nominale
            if fonctionnement=="3*8h_sansArrWE"  :
                kWh_cumac=32600*puissance_nominale
            MWh_cumac=kWh_cumac/1000
            euro=MWh_cumac*euro_MWhcumac

        if Equipement_type=="air compressor" or Equipement_type=="chiller":
        
            if fonctionnement=="1*8h" :
                kWhcumac_kW=4400
            if fonctionnement=="2*8h" :
                kWhcumac_kW=9800
            if fonctionnement=="3*8h_ArrWE" :
                kWhcumac_kW=13300
            if fonctionnement=="3*8h_sansArrWE":
                kWhcumac_kW=18600
            
            kWh_cumac=kWhcumac_kW*puissance_nominale
            MWh_cumac=kWh_cumac/1000
            euro=MWh_cumac*euro_MWhcumac

    else:
        MWh_cumac=0
        euro=0
    return "Systèmes moto-régulés : ",MWh_cumac, euro,


# ==================================================================
# Fiches industrie additionnelles (secteur industrie, encore éligibles)
# Sources : PDF officiels ecologie.gouv.fr / calculateur ADEME.
# Convention mode de fonctionnement (identique aux fiches existantes) :
#   "1*8h", "2*8h", "3*8h_ArrWE" (3x8 avec arrêt WE), "3*8h_sansArrWE" (3x8 sans arrêt)
# Toutes ces fonctions renvoient un JSON (fiche_cee, titre, kWh_cumac, MWh_cumac, euro).
# ==================================================================

_MODE_COEF = {"1*8h": 1.0, "2*8h": 2.2, "3*8h_ArrWE": 3.0, "3*8h_sansArrWE": 4.2}


def _mode_coef(fonctionnement):
    try:
        return _MODE_COEF[fonctionnement]
    except KeyError:
        raise ValueError(
            f"Mode de fonctionnement inconnu : {fonctionnement!r}. "
            f"Attendu l'un de {sorted(_MODE_COEF)}."
        )


def _pick_mode(mapping, fonctionnement):
    if fonctionnement not in mapping:
        raise ValueError(
            f"Mode de fonctionnement inconnu : {fonctionnement!r}. "
            f"Attendu l'un de {sorted(mapping)}."
        )
    return mapping[fonctionnement]


def _zone_climatique(zone=None, Department=None):
    """Retourne 'H1'/'H2'/'H3' depuis une zone explicite ou un numéro de département."""
    if zone is not None:
        z = str(zone).strip().upper()
        if z in ("H1", "H2", "H3"):
            return z
        raise ValueError(f"Zone climatique inconnue : {zone!r} (attendu H1/H2/H3).")
    if Department is not None:
        if Department in H1:
            return "H1"
        if Department in H2:
            return "H2"
        if Department in H3:
            return "H3"
        raise ValueError(f"Département {Department!r} non rattaché à une zone H1/H2/H3.")
    raise ValueError("Fournir zone (H1/H2/H3) ou Department.")


# Zones géographiques A/B/C/D propres à IND-UT-125 (traitement d'eau)
_ZONE_125_A = {"2A", "2B", 3, 12, 15, 19, 22, 23, 29, 35, 42, 43, 47, 48, 49, 50,
               53, 56, 58, 63, 64, 65, 70, 74, 87, 88, 971, 972, 973, 974, 975, 976}
_ZONE_125_B = {1, 2, 4, 6, 11, 14, 17, 24, 26, 27, 38, 39, 45, 55, 76, 77, 78, 80, 83, 84, 89, 95}
_ZONE_125_C = {7, 8, 9, 10, 13, 16, 18, 21, 25, 28, 30, 31, 32, 33, 36, 37, 40, 41, 44, 46,
               51, 52, 54, 61, 66, 67, 68, 69, 71, 72, 75, 79, 81, 82, 85, 86, 90, 92, 93, 94}
_ZONE_125_D = {5, 34, 57, 59, 60, 62, 73, 91}


def _cee_result(fiche, titre, kWh_cumac, extra=None):
    if kWh_cumac is None:
        kWh_cumac = 0
    kWh_cumac = max(0.0, float(kWh_cumac))
    MWh_cumac = kWh_cumac / 1000
    euro = MWh_cumac * euro_MWhcumac
    value = {
        "fiche_cee": fiche,
        "titre": titre,
        "euro_MWhcumac": euro_MWhcumac,
        "kWh_cumac": kWh_cumac,
        "MWh_cumac": MWh_cumac,
        "euro": euro,
    }
    if extra:
        value.update(extra)
    return json.dumps(value, ensure_ascii=False)


# ----- Régulation / moteurs -----

def IND_UT_102(application, puissance_nominale):
    """Système de variation électronique de vitesse sur un moteur asynchrone (v A19.2).
    P (kW) <= 3000. application: pompage / ventilation / compresseur d'air /
    compresseur frigorifique / autres. Non cumulable avec IND-UT-133."""
    coefs = {"pompage": 12400, "ventilation": 12200, "compresseur d'air": 11900,
             "compresseur frigorifique": 7100, "autres": 5500}
    if application not in coefs:
        raise ValueError(f"Application inconnue : {application!r}. Attendu {sorted(coefs)}.")
    P = float(puissance_nominale)
    kWh = coefs[application] * P if P <= 3000 else 0
    return _cee_result("IND-UT-102",
                       "Système de variation électronique de vitesse sur un moteur asynchrone", kWh)


def IND_UT_114(application, puissance_nominale):
    """Moto-variateur synchrone à aimants permanents ou à réluctance (v A24.2). P (kW) <= 1000."""
    coefs = {"pompage": 17800, "ventilation": 17600, "compresseur d'air": 9200,
             "compresseur frigorifique": 14500, "autres": 11400}
    if application not in coefs:
        raise ValueError(f"Application inconnue : {application!r}. Attendu {sorted(coefs)}.")
    P = float(puissance_nominale)
    kWh = coefs[application] * P if P <= 1000 else 0
    return _cee_result("IND-UT-114",
                       "Moto-variateur synchrone à aimants permanents ou à réluctance", kWh)


def IND_UT_127(type_transmission, puissance_nominale):
    """Système de transmission performant (v A25-2, version en vigueur).
    type_transmission : 'poulie_courroie_synchrone' (820) ou 'transmission_directe' (1900).
    P = puissance électrique nominale du moteur associé (kW). Applications pompe/ventilateur/compresseur."""
    coefs = {"poulie_courroie_synchrone": 820, "transmission_directe": 1900}
    if type_transmission not in coefs:
        raise ValueError(f"Type de transmission inconnu : {type_transmission!r}. Attendu {sorted(coefs)}.")
    kWh = coefs[type_transmission] * float(puissance_nominale)
    return _cee_result("IND-UT-127", "Système de transmission performant", kWh)


def IND_UT_132(puissance_utile):
    """Moteur asynchrone de classe IE4 (v A26-1). 0,12 <= P_utile <= 1000 kW (affine par morceaux)."""
    P = float(puissance_utile)
    if P < 0.12 or P > 1000:
        kWh = 0
    elif P <= 0.75:
        kWh = 4900 * P + 2600
    elif P <= 375:
        kWh = 700 * P + 12000
    else:
        kWh = 1600 * P
    return _cee_result("IND-UT-132", "Moteur asynchrone de classe IE4", kWh)


def IND_UT_133(heures_fonctionnement, taux_freinage, puissance_utile):
    """Système électronique de pilotage d'un moteur électrique avec récupération d'énergie (v A28.1).
    kWh cumac = H x F x 9,25 x P.  H = heures/an, F = fraction de temps en freinage (ex 0,05),
    P = puissance utile (kW) <= 1000. Applications : levage ou centrifugation. Non cumulable IND-UT-102.
    F hors de [0 ; 1] lève ValueError : « Pour un pourcentage de 5%, la valeur prise en compte dans le
    calcul est de 0,05 » (fiche vA28.1, section 5)."""
    P = float(puissance_utile)
    if not 0 <= float(taux_freinage) <= 1:
        raise ValueError("IND-UT-133 : taux_freinage = %r est une fraction entre 0 et 1 "
                         "(0.05 pour 5 %%)." % (taux_freinage,))
    kWh = float(heures_fonctionnement) * float(taux_freinage) * 9.25 * P if P <= 1000 else 0
    return _cee_result("IND-UT-133",
                       "Système électronique de pilotage d'un moteur électrique avec récupération d'énergie", kWh)


# ----- Chaudières / fours -----

def IND_UT_104(fonctionnement, puissance_nominale):
    """Économiseur sur les effluents gazeux d'une chaudière de production de vapeur (gaz/GPL, < 20 MW)."""
    montant = _pick_mode({"1*8h": 330, "2*8h": 720, "3*8h_ArrWE": 990, "3*8h_sansArrWE": 1400}, fonctionnement)
    kWh = montant * float(puissance_nominale)
    return _cee_result("IND-UT-104",
                       "Économiseur sur les effluents gazeux d'une chaudière de production de vapeur", kWh)


def IND_UT_105(fonctionnement, puissance_nominale):
    """Brûleur micro-modulant sur chaudière industrielle (< 20 MW)."""
    montant = _pick_mode({"1*8h": 550, "2*8h": 1200, "3*8h_ArrWE": 1600, "3*8h_sansArrWE": 2300}, fonctionnement)
    kWh = montant * float(puissance_nominale)
    return _cee_result("IND-UT-105", "Brûleur micro-modulant sur chaudière industrielle", kWh)


def IND_UT_118(nature, fonctionnement, puissance_nominale, temperature_fumees=None):
    """Brûleur avec dispositif de récupération de chaleur sur four industriel (gaz naturel, T_fumées >= 600°C).
    nature : 'auto_recuperateur' | 'regeneratif' | 'recuperateur_fumees'.
    Pour auto/regeneratif : temperature_fumees (°C) requise."""
    if nature == "recuperateur_fumees":
        montant = _pick_mode({"1*8h": 1000, "2*8h": 2300, "3*8h_ArrWE": 3100, "3*8h_sansArrWE": 4300}, fonctionnement)
        kWh = montant * float(puissance_nominale)
    elif nature in ("auto_recuperateur", "regeneratif"):
        if temperature_fumees is None:
            raise ValueError("temperature_fumees (°C) requise pour un brûleur auto-récupérateur/régénératif.")
        T = float(temperature_fumees)
        if T < 600:
            kWh = 0
        else:
            if nature == "auto_recuperateur":
                m = 1600 if T <= 750 else 2500 if T <= 1000 else 4100 if T <= 1250 else 5800
            else:
                m = 2300 if T <= 750 else 3500 if T <= 1000 else 5600 if T <= 1250 else 7800
            kWh = m * _mode_coef(fonctionnement) * float(puissance_nominale)
    else:
        raise ValueError(f"Nature d'opération inconnue : {nature!r}. "
                         "Attendu 'auto_recuperateur'/'regeneratif'/'recuperateur_fumees'.")
    return _cee_result("IND-UT-118",
                       "Brûleur avec dispositif de récupération de chaleur sur four industriel", kWh)


def IND_UT_125(fonctionnement, puissance_nominale, zone=None, Department=None):
    """Traitement d'eau performant sur chaudière de production de vapeur (< 20 MW).
    zone : 'A'|'B'|'C'|'D' OU Department (numéro) pour déduire la zone géographique."""
    if zone is not None:
        z = str(zone).strip().upper()
    elif Department is not None:
        if Department in _ZONE_125_A:
            z = "A"
        elif Department in _ZONE_125_B:
            z = "B"
        elif Department in _ZONE_125_C:
            z = "C"
        elif Department in _ZONE_125_D:
            z = "D"
        else:
            raise ValueError(f"Département {Department!r} non rattaché à une zone A/B/C/D.")
    else:
        raise ValueError("Fournir zone (A/B/C/D) ou Department.")
    table = {
        "1*8h": {"A": 70, "B": 230, "C": 460, "D": 650},
        "2*8h": {"A": 160, "B": 520, "C": 1000, "D": 1400},
        "3*8h_ArrWE": {"A": 220, "B": 700, "C": 1400, "D": 1900},
        "3*8h_sansArrWE": {"A": 300, "B": 990, "C": 2000, "D": 2700},
    }
    row = _pick_mode(table, fonctionnement)
    if z not in row:
        raise ValueError(f"Zone inconnue : {z!r} (attendu A/B/C/D).")
    kWh = row[z] * float(puissance_nominale)
    return _cee_result("IND-UT-125",
                       "Traitement d'eau performant sur chaudière de production de vapeur", kWh)


# ----- Froid -----

def IND_UT_113(type_condensation, delta_T, fonctionnement, puissance_nominale):
    """Système de condensation frigorifique à haute efficacité.
    type_condensation : 'eau' (ΔT<=8) | 'air_sec' (ΔT<=12) | 'air_humide' (ΔT<=22).
    ΔT arrondi à la valeur entière immédiatement supérieure présente au barème."""
    tables = {
        "eau": {8: 680, 7: 1000, 6: 1400},
        "air_sec": {12: 790, 11: 1100, 10: 1400, 9: 1700, 8: 2000, 7: 2400, 6: 2800,
                    5: 3100, 4: 3600, 3: 4000, 2: 4400, 1: 4900, 0: 5400},
        "air_humide": {22: 790, 21: 1100, 20: 1400, 19: 1700, 18: 2000, 17: 2400, 16: 2800,
                       15: 3100, 14: 3600, 13: 4000, 12: 4400, 11: 4900, 10: 5400},
    }
    if type_condensation not in tables:
        raise ValueError(f"Type de condensation inconnu : {type_condensation!r}. Attendu {sorted(tables)}.")
    table = tables[type_condensation]
    key = math.ceil(float(delta_T))
    lo, hi = min(table), max(table)
    if key < lo:
        key = lo
    if key > hi:
        kWh = 0  # ΔT au-delà du plafond d'éligibilité de la fiche
    else:
        kWh = table[key] * _mode_coef(fonctionnement) * float(puissance_nominale)
    return _cee_result("IND-UT-113", "Système de condensation frigorifique à haute efficacité", kWh)


def IND_UT_115(puissance_nominale):
    """Régulation groupe de production de froid — basse pression flottante. 1500 kWhc/kW."""
    kWh = 1500 * float(puissance_nominale)
    return _cee_result(
        "IND-UT-115",
        "Système de régulation sur un groupe de production de froid permettant d'avoir une basse pression flottante",
        kWh)


def IND_UT_116(type_condensation, puissance_nominale, zone=None, Department=None):
    """Régulation groupe de production de froid — haute pression flottante.
    type_condensation : 'atmosphere' | 'eau'. zone : 'H1'|'H2'|'H3' OU Department."""
    z = _zone_climatique(zone=zone, Department=Department)
    if type_condensation not in ("atmosphere", "eau"):
        raise ValueError(f"Type de condensation inconnu : {type_condensation!r} (attendu 'atmosphere'/'eau').")
    if z in ("H1", "H2"):
        montant = 14300 if type_condensation == "atmosphere" else 11700
    else:  # H3
        montant = 13500 if type_condensation == "atmosphere" else 10400
    kWh = montant * float(puissance_nominale)
    return _cee_result(
        "IND-UT-116",
        "Système de régulation sur un groupe de production de froid permettant d'avoir une haute pression flottante",
        kWh)


# ----- Air comprimé -----

def IND_UT_120(puissance_nominale):
    """Compresseur d'air basse pression à vis ou centrifuge (P < 400 kW). 19300 kWhc/kW."""
    P = float(puissance_nominale)
    kWh = 19300 * P if P < 400 else 0
    return _cee_result("IND-UT-120", "Compresseur d'air basse pression à vis ou centrifuge", kWh)


def IND_UT_122(fonctionnement, puissance_nominale):
    """Sécheur d'air comprimé à adsorption utilisant un apport calorifique pour sa régénération.
    P = somme des puissances électriques des compresseurs connectés (kW)."""
    montant = _pick_mode({"1*8h": 2300, "2*8h": 5000, "3*8h_ArrWE": 6800, "3*8h_sansArrWE": 9500}, fonctionnement)
    kWh = montant * float(puissance_nominale)
    return _cee_result(
        "IND-UT-122",
        "Sécheur d'air comprimé à adsorption utilisant un apport calorifique pour sa régénération", kWh)


def IND_UT_124(nb_compresseurs, type_sequenceur, puissance_nominale):
    """Séquenceur électronique pour le pilotage d'une centrale de production d'air comprimé.
    nb_compresseurs : 2 à 8 (>8 -> 8). type_sequenceur : 'sans' | 'avec' (optimisation d'énergie).
    P = puissance électrique nominale totale des compresseurs pilotés (kW)."""
    tables = {
        "sans": {2: 560, 3: 1100, 4: 1700, 5: 2200, 6: 2700, 7: 3200, 8: 3700},
        "avec": {2: 2400, 3: 3000, 4: 3600, 5: 4100, 6: 4600, 7: 5100, 8: 5600},
    }
    if type_sequenceur not in tables:
        raise ValueError(f"Type de séquenceur inconnu : {type_sequenceur!r} (attendu 'sans'/'avec').")
    N = int(nb_compresseurs)
    if N > 8:
        N = 8
    kWh = tables[type_sequenceur][N] * float(puissance_nominale) if N >= 2 else 0
    return _cee_result(
        "IND-UT-124",
        "Séquenceur électronique pour le pilotage d'une centrale de production d'air comprimé", kWh)


def IND_UT_140(fonctionnement, debit_air):
    """Mise en veille automatique d'une machine utilisant de l'air comprimé (2025).
    debit_air D = débit d'air comprimé à la pression de service (L/min ANR, 200..4000).
    Forfait kWhc/(L/min) selon le mode de fonctionnement de la machine."""
    forfait = _pick_mode({"1*8h": 71, "2*8h": 57, "3*8h_ArrWE": 45, "3*8h_sansArrWE": 30}, fonctionnement)
    kWh = forfait * float(debit_air)
    return _cee_result("IND-UT-140",
                       "Mise en veille automatique d'une machine utilisant de l'air comprimé", kWh)


# ----- Transport (fiche 2026) -----

TRA_EQ_133_KWHCUMAC_VEHICULE = 42_200   # fiche TRA-EQ-133 vA85-1


def TRA_EQ_133(nb_vehicules=1):
    """Achat ou location d'une voiture particulière électrique d'occasion
    (vA85-1, arrêté du 10 août 2026, applicable au 01/09/2026).

    « Montant en kWh cumac par véhicule acheté ou loué : 42 200 ». Durée de
    vie conventionnelle : 12 ans.

    ⚠️ BONIFICATION NON APPLIQUÉE : l'arrêté de création institue aussi une
    bonification, non codée ici. Le volume rendu est hors bonification.
    """
    n = int(nb_vehicules)
    if n != nb_vehicules or n < 1:
        raise ValueError("TRA-EQ-133 : nb_vehicules = %r, attendu un entier "
                         ">= 1." % (nb_vehicules,))
    return _cee_result(
        "TRA-EQ-133",
        "Achat ou location d'une voiture particulière électrique d'occasion",
        TRA_EQ_133_KWHCUMAC_VEHICULE * n,
        extra={"bonification": "NON APPLIQUÉE (non codée)"})


# ----- Électrification de la chaleur (fiche 2026) -----

IND_UT_141_KWHCUMAC_MW = 8_600_000   # kWh cumac / MW, arrêté du 01/09/2026
IND_UT_141_P_MAX_MW = 20.0           # puissance installée < 20 MW
#: PROJET de modification soumis à consultation publique du 08 au 29/12/2026 :
#: électrification PARTIELLE (remplacement d'une partie des chaudières à
#: combustible, ou hybridation en complément). NON EN VIGUEUR.
IND_UT_141_PROJET_PARTIELLE_KWHCUMAC_MW = 3_700_000
IND_UT_141_PROJET = ("projet de modification de la fiche IND-UT-141, consultation "
                     "publique du 08/12/2026 au 29/12/2026 : NON EN VIGUEUR, "
                     "dispositions susceptibles d'évoluer")


class ProjetDeFicheWarning(UserWarning):
    """Calcul fondé sur un projet de fiche en consultation, pas sur un texte en vigueur."""


def IND_UT_141(puissance_thermique_nominale, puissance_remplacee=None,
               besoin_chaleur_max=None, configuration="totale"):
    """Chaudière industrielle électrique (fiche créée par l'arrêté du
    1er septembre 2026, JORF n° 0206 du 04/09/2026, NOR ECOR2620296A).

    kWh cumac = 8 600 000 x P, P en MW : puissance thermique nominale
    totale des chaudières électriques installées. Durée de vie
    conventionnelle : 22 ans.

    La fiche plafonne P à la puissance maximale du besoin de chaleur (étude
    de dimensionnement) et, en remplacement, à la puissance nominale totale
    des chaudières remplacées : `besoin_chaleur_max` et `puissance_remplacee`
    (MW), optionnels, appliquent ces plafonds.

    Hors code (éligibilité) : remplacement TOTAL de chaudières à combustible
    de puissance totale <= 20 MW, rendement >= 99 %, fluide > 110 °C, secours
    à combustible <= 500 h/an et <= 8 % de l'énergie finale annuelle.

    ⚠️ BONIFICATION NON APPLIQUÉE : le coefficient α (arrêté du 29/12/2014,
    art. 3-7-6 IV, créé le 01/09/2026 et modifié le 18/09/2026) dépend de P,
    mais sa formule n'est publiée qu'en IMAGE dans le texte consolidé et
    n'a pas pu être relevée. Le volume rendu est le volume HORS bonification.

    ``configuration`` : ``'totale'`` (défaut, arrêté du 01/09/2026, inchangé)
    ou ``'partielle'`` — PROJET de modification en consultation publique du 8
    au 29 décembre 2026, NON EN VIGUEUR : chaudière électrique remplaçant une
    partie des chaudières à combustible ou installée en complément
    (hybridation), 3 700 000 kWh cumac x P (MW). Le projet garde l'électrification
    totale à 8 600 000 x P et les critères communs (électrodes, jet ou
    thermoplongeur ; P < 20 MW ; vapeur, eau surchauffée ou fluide thermique à
    plus de 110 °C ; étude préalable de dimensionnement). En partielle, le
    calcul émet ``ProjetDeFicheWarning`` et le résultat porte ``statut_texte`` ;
    le plafond ``puissance_remplacee`` ne s'applique que s'il est donné (sans
    objet en hybridation). Source : texte de la consultation rapporté par
    Zoheir le 11/12/2026, projet d'arrêté lui-même non relu ; à reprendre à la
    publication de l'arrêté définitif.
    """
    if configuration not in ("totale", "partielle"):
        raise ValueError("IND-UT-141 : configuration = %r, attendu 'totale' ou "
                         "'partielle'." % (configuration,))
    P = float(puissance_thermique_nominale)
    if not 0 < P < IND_UT_141_P_MAX_MW:
        raise ValueError(
            "IND-UT-141 : puissance thermique nominale P = %r MW hors du "
            "domaine de la fiche (0 < P < 20 MW)." % (puissance_thermique_nominale,))
    plafonds = {"besoin_chaleur_max": besoin_chaleur_max,
                "puissance_remplacee": puissance_remplacee}
    P_retenue = min([P] + [float(v) for v in plafonds.values() if v is not None])
    extra = {
        "P_declaree_MW": P,
        "P_retenue_MW": P_retenue,
        "configuration": configuration,
        "bonification": ("coefficient α NON APPLIQUÉ : formule non "
                         "relevée (image dans le texte officiel)"),
    }
    if configuration == "partielle":
        warnings.warn("IND-UT-141, électrification partielle : " + IND_UT_141_PROJET,
                      ProjetDeFicheWarning, stacklevel=2)
        kWh = IND_UT_141_PROJET_PARTIELLE_KWHCUMAC_MW * P_retenue
        extra["statut_texte"] = IND_UT_141_PROJET
    else:
        kWh = IND_UT_141_KWHCUMAC_MW * P_retenue
    return _cee_result(
        "IND-UT-141", "Chaudière industrielle électrique", kWh, extra=extra)


# ----- Presse à injecter -----

def IND_UT_129(nature, fonctionnement, puissance_nominale):
    """Presse à injecter tout électrique ou hybride (v A32.3).
    nature : 'electrique_neuve' | 'hybride2_neuve' | 'hybride1_neuve'
             | 'transfo_hybride2' | 'transfo_hybride1'."""
    tables = {
        "electrique_neuve": {"1*8h": 12000, "2*8h": 26300, "3*8h_ArrWE": 36000, "3*8h_sansArrWE": 50300},
        "hybride2_neuve": {"1*8h": 7700, "2*8h": 17000, "3*8h_ArrWE": 23100, "3*8h_sansArrWE": 32400},
        "hybride1_neuve": {"1*8h": 4500, "2*8h": 9900, "3*8h_ArrWE": 13500, "3*8h_sansArrWE": 18900},
        "transfo_hybride2": {"1*8h": 4200, "2*8h": 9200, "3*8h_ArrWE": 12600, "3*8h_sansArrWE": 17600},
        "transfo_hybride1": {"1*8h": 2800, "2*8h": 6200, "3*8h_ArrWE": 8400, "3*8h_sansArrWE": 11700},
    }
    if nature not in tables:
        raise ValueError(f"Nature d'opération inconnue : {nature!r}. Attendu {sorted(tables)}.")
    montant = _pick_mode(tables[nature], fonctionnement)
    kWh = montant * float(puissance_nominale)
    return _cee_result("IND-UT-129", "Presse à injecter tout électrique ou hybride", kWh)


# ----- Chaleur fatale (fiches 2025) -----

def IND_UT_137(Q, Eelec, version=None, version_fiche=None):
    """PAC en rehausse de température de chaleur fatale récupérée (chaleur fatale > 25°C, P_chaud <= 2 MW).
    Q = chaleur annuelle fournie (kWh/an), Eelec = électricité annuelle absorbée (kWh/an).
    Formule 10,986*(Q-Eelec), identique en vA65-2 et vA84-3 (PDF vérifiés).
    version : pour imposer une formule — 'vA65-2' ou 'vA62-1' (origine,
    10,986*(Q-1,9*Eelec), jamais appliquée : remplacée par vA65-2 avant sa
    date d'application)."""
    Q = float(Q)
    E = float(Eelec)
    if version is None:
        version = "vA65-2"
    if version == "vA65-2":
        kWh = 10.986 * (Q - E)
    elif version == "vA62-1":
        kWh = 10.986 * (Q - 1.9 * E)
    else:
        raise ValueError(f"Version inconnue : {version!r} (attendu 'vA65-2'/'vA62-1').")
    return _cee_result(
        "IND-UT-137",
        "Mise en place d'un système de pompe(s) à chaleur en rehausse de température de chaleur fatale récupérée",
        kWh, extra={"version": version})


def IND_UT_138(D, Precup, rendement, Pconso):
    """Conversion de chaleur fatale en électricité ou en air comprimé.
    kWh cumac = 14,134 x D x (Precup x η - Pconso). D = heures/an, Precup = kW thermique,
    η = rendement brut, en FRACTION (0.12 pour 12 % ; la fiche vA62.1 l'exprime en %) ; hors de
    [0 ; 1] : ValueError. Pconso = variation kW électrique des auxiliaires."""
    eta = _fraction(rendement, "rendement", "IND-UT-138", "0.12 pour 12 %")
    kWh = 14.134 * float(D) * (float(Precup) * eta - float(Pconso))
    return _cee_result("IND-UT-138",
                       "Conversion de chaleur fatale en électricité ou en air comprimé", kWh)


def IND_UT_139(rendement, capacite_stockage, nb_cycles):
    """Système de stockage de chaleur fatale.
    kWh cumac = 14,134 x η x C x Nc.  η = rendement, en FRACTION (0.9 pour 90 % ; la fiche
    l'exprime en %) ; hors de [0 ; 1] : ValueError. C = capacité max (kWh),
    Nc = nombre annuel de cycles équivalents à 100 % de la capacité."""
    eta = _fraction(rendement, "rendement", "IND-UT-139", "0.9 pour 90 %")
    kWh = 14.134 * eta * float(capacite_stockage) * float(nb_cycles)
    return _cee_result("IND-UT-139", "Système de stockage de chaleur fatale", kWh)


# ----- Enveloppe (France d'outre-mer) -----

def IND_EN_101(type_construction, surface):
    """Isolation des murs (France d'outre-mer). R >= 1,2 m².K/W. type_construction : 'existant'|'neuf'."""
    montant = {"existant": 270, "neuf": 240}.get(type_construction)
    if montant is None:
        raise ValueError(f"type_construction inconnu : {type_construction!r} (attendu 'existant'/'neuf').")
    kWh = montant * float(surface)
    return _cee_result("IND-EN-101", "Isolation des murs (France d'outre-mer)", kWh)


def IND_EN_102(type_construction, surface, version_fiche=None):
    """Isolation de combles ou de toitures (France d'outre-mer). R >= 1,2 m².K/W.
    Fiche vA64-3 : « La présente fiche est abrogée à compter du 1er mai
    2027 » -- dernier jour d'engagement le 30/04/2027 (catalogue).

    vA33-2 (01/09/2020 - 31/12/2024) : section 5 reformulée, coefficients
    identiques (existant 1 600, neuf 1 400 kWhc/m² ; vérifié sur l'image du
    PDF, scanné sans couche texte). `version_fiche` ne change donc pas le
    calcul ; toute version (y compris VERSION_ANCIENNE) garde ce barème."""
    montant = {"existant": 1600, "neuf": 1400}.get(type_construction)
    if montant is None:
        raise ValueError(f"type_construction inconnu : {type_construction!r} (attendu 'existant'/'neuf').")
    kWh = montant * float(surface)
    return _cee_result("IND-EN-102", "Isolation de combles ou de toitures (France d'outre-mer)", kWh)


# ----- Bâtiment industriel -----

#: IND-BA-110 vA71-4 (01/08/2025) : kWhc par kW de puissance de chauffage.
IND_BA_110_A71_4 = {
    "convectif": {"H1": 7200, "H2": 8000, "H3": 8500},
    "radiatif": {"H1": 2500, "H2": 2800, "H3": 3000},
}


def IND_BA_110(type_chauffage, fonctionnement=None, hauteur=None,
               puissance_nominale=None, zone=None, Department=None,
               version_fiche=None):
    """Système de déstratification d'air (local de hauteur >= 5 m).
    type_chauffage : 'convectif' | 'radiatif' (cumuler les deux appels si local mixte).
    P = puissance nominale du système de chauffage du local (kW).

    La version est choisie selon la date d'engagement :
    - vA71-4 (depuis le 01/08/2025, PDF vérifié) : montant par kW selon la
      zone et le type de système seulement (convectif 7 200 / 8 000 / 8 500,
      radiatif 2 500 / 2 800 / 3 000 kWhc/kW en H1 / H2 / H3). Ni le mode de
      fonctionnement ni la hauteur n'interviennent plus.
    - vA20-2 (08/02/2016 - 12/06/2025, PDF vérifié sur l'image, section 5) :
      coefficient de hauteur (H1 1,0 / 2,7 ; H2 1,1 / 3,1 ; H3 1,4 / 3,7
      pour 5 <= h < 10 / 10 <= h) x montant par mode de fonctionnement
      (convectif 1 300 / 2 700 / 2 900 / 4 000 ; radiatif 470 / 940 / 1 000 /
      1 400 kWhc/kW) x P. Barème identique à l'ancien code. La fiche exige
      h >= 5 m : h < 5 lève ValueError.
    - autre version non codée (vA14-1 avant le 08/02/2016, vA69-3 du
      13/06 au 31/07/2025) : ancien code (même barème que vA20-2, h < 5
      rendant 0), avec `VersionFicheWarning`."""
    z = _zone_climatique(zone=zone, Department=Department)
    if puissance_nominale is None:
        raise ValueError("IND-BA-110 : puissance_nominale (kW) requise.")
    if version_fiche in (None, "A71-4"):
        if type_chauffage not in IND_BA_110_A71_4:
            raise ValueError(f"type_chauffage inconnu : {type_chauffage!r} (attendu 'convectif'/'radiatif').")
        if hauteur is not None and float(hauteur) < 5:
            raise ValueError("IND-BA-110 : hauteur sous plafond %r m < 5 m, "
                             "hors du champ de la fiche." % (hauteur,))
        kWh = IND_BA_110_A71_4[type_chauffage][z] * float(puissance_nominale)
        return _cee_result("IND-BA-110", "Système de déstratification d'air",
                           kWh, extra={"version_calcul": "A71-4"})
    if fonctionnement is None or hauteur is None:
        raise ValueError("IND-BA-110 avant le 01/08/2025 : fonctionnement et "
                         "hauteur requis.")
    h = float(hauteur)
    if h < 5:
        if version_fiche == "A20-2":
            raise ValueError("IND-BA-110 vA20-2 : hauteur sous plafond %r m "
                             "< 5 m, hors du champ de la fiche." % (hauteur,))
        return _cee_result("IND-BA-110", "Système de déstratification d'air", 0)
    coef_h = {"H1": (1.0, 2.7), "H2": (1.1, 3.1), "H3": (1.4, 3.7)}[z]
    coef = coef_h[0] if h < 10 else coef_h[1]
    montants = {
        "convectif": {"1*8h": 1300, "2*8h": 2700, "3*8h_ArrWE": 2900, "3*8h_sansArrWE": 4000},
        "radiatif": {"1*8h": 470, "2*8h": 940, "3*8h_ArrWE": 1000, "3*8h_sansArrWE": 1400},
    }
    if type_chauffage not in montants:
        raise ValueError(f"type_chauffage inconnu : {type_chauffage!r} (attendu 'convectif'/'radiatif').")
    montant = _pick_mode(montants[type_chauffage], fonctionnement)
    kWh = coef * montant * float(puissance_nominale)
    return _cee_result("IND-BA-110", "Système de déstratification d'air", kWh)


def IND_BA_113(surface, zone=None, Department=None):
    """Lanterneaux d'éclairage zénithal (France métropolitaine).
    surface = projection horizontale de la surface éclairante (m²). zone : 'H1'|'H2'|'H3' OU Department."""
    z = _zone_climatique(zone=zone, Department=Department)
    montant = {"H1": 3400, "H2": 4000, "H3": 6400}[z]
    kWh = montant * float(surface)
    return _cee_result("IND-BA-113", "Lanterneaux d'éclairage zénithal", kWh)


def IND_BA_114(surface, zone_geographique="metropole"):
    """Conduits de lumière naturelle. 17100 kWhc/m² x coef (métropole 1 ; outre-mer 1,5).
    surface = somme des sections des tubes (m²)."""
    coef = {"metropole": 1.0, "outremer": 1.5}.get(zone_geographique)
    if coef is None:
        raise ValueError(f"zone_geographique inconnue : {zone_geographique!r} (attendu 'metropole'/'outremer').")
    kWh = 17100 * coef * float(surface)
    return _cee_result("IND-BA-114", "Conduits de lumière naturelle", kWh)


def IND_BA_117(type_appareil, fonctionnement, puissance_nominale, zone=None, Department=None):
    """Chauffage décentralisé performant.
    type_appareil : 'radiant' (panneaux/tubes radiants) | 'aerotherme_non_modulant' | 'aerotherme_modulant'.
    P = puissance utile totale installée (kW). zone : 'H1'|'H2'|'H3' OU Department."""
    z = _zone_climatique(zone=zone, Department=Department)
    montants = {
        "radiant": {"H1": 650, "H2": 740, "H3": 790},
        "aerotherme_non_modulant": {"H1": 1300, "H2": 1100, "H3": 590},
        "aerotherme_modulant": {"H1": 2100, "H2": 1700, "H3": 1000},
    }
    if type_appareil not in montants:
        raise ValueError(f"type_appareil inconnu : {type_appareil!r}. Attendu {sorted(montants)}.")
    montant = montants[type_appareil][z]
    kWh = montant * _mode_coef(fonctionnement) * float(puissance_nominale)
    return _cee_result("IND-BA-117", "Chauffage décentralisé performant", kWh)


# ================================
# Registry & dispatcher
# ================================

# La validite d'une fiche se lit desormais dans le catalogue officiel
# (`validite.py`), a la date d'engagement. L'ancienne liste figee ecrivait :
#  - IND-UT-136 « abrogee par arrete du 18/08/2025 » : le catalogue dit
#    « abrogee au 01/08/2025 » (arrete du 27/06/2025) ;
#  - TRA-EQ-108 « operation close au 31/03/2020 » : FAUX. La version A37-6
#    s'applique depuis le 01/04/2020 et la fiche est toujours publiee.
# `DEPRECATED_FICHES` reste expose pour les appelants : ce sont les fiches
# codees qui ne sont plus applicables A LA DATE DE L'IMPORT.


def _normalize_fiche_code(fiche):
    if fiche is None:
        return None
    fiche = str(fiche).strip().upper()
    fiche = fiche.replace("_", "-")
    fiche = fiche.replace(" ", "")
    return fiche


# --------------------------------------------------------------------------
# Version reglementaire des coefficients CODES
# --------------------------------------------------------------------------

#: Version de fiche dont les coefficients sont codes, telle que la docstring
#: de chaque fonction la declare. Une fiche absente : version NON RENSEIGNEE.
VERSIONS_CODEES = {
    "IND-UT-102": "A19-2",
    "IND-UT-114": "A24-2",
    "IND-UT-127": "A25-2",
    "IND-UT-129": "A32-3",
    "IND-UT-132": "A26-1",
    "IND-UT-133": "A28-1",
    "IND-UT-134": "A35-2",
    # Fiches codées avant le 28/09/2026 sans version déclarée : chaque
    # coefficient du code a été retrouvé dans le PDF de la version en vigueur
    # (contrôle de présence, 28/09/2026).
    "TRA-EQ-101": "A14-1", "TRA-EQ-107": "A17-1", "IND-UT-103": "A17-2",
    "IND-UT-130": "A19-1", "IND-UT-135": "A31-1", "IND-UT-104": "A14-1",
    "IND-UT-105": "A14-1", "IND-UT-113": "A14-1", "IND-UT-115": "A15-1",
    "IND-UT-116": "A14-1", "IND-UT-118": "A14-1", "IND-UT-120": "A14-1",
    "IND-UT-122": "A14-1", "IND-UT-124": "A14-1", "IND-UT-125": "A14-1",
    "IND-UT-138": "A62-1", "IND-UT-139": "A73-2", "IND-UT-140": "A65-1",
    "IND-BA-113": "A26-1", "IND-BA-114": "A15-1", "IND-BA-117": "A27-1",
    "IND-EN-101": "A23-1",
    # IND-UT-136 vA31-1 : PDF retiré du site, copie Wayback du 29/06/2024 ;
    # les 8 montants (7 800 ... 32 600 ; 4 400 ... 18 600) et la limite de
    # 1 MW vérifiés sur l'image de la section 5.
    "IND-UT-136": "A31-1",
    "IND-UT-141": "arrêté du 01/09/2026",
    "TRA-EQ-133": "A85-1",
}


#: Fiches dont la fonction code PLUSIEURS versions et choisit selon la date
#: d'engagement : elle recoit `version_fiche`. Toute version vérifiée contre
#: le PDF officiel est listée ; une date antérieure retombe sur l'ancien code,
#: dont la version n'a pas été vérifiée (`VERSION_ANCIENNE`, signalée).
VERSIONS_MULTIPLES = {
    # Même formule 10,986 x (Q - Eélec) dans les deux versions (PDF vérifiés).
    "IND-UT-137": ("A65-2", "A84-3"),
    # A20-2 : barème vérifié sur l'image du PDF (identique à l'ancien code).
    "IND-BA-110": ("A20-2", "A71-4"),
    # A33-2 : section 5 reformulée, coefficients identiques (vérifié sur
    # l'image ; PDF scanné, sans couche texte).
    "IND-EN-102": ("A33-2", "A64-3"),
    "IND-UT-131": ("A37-2",),
    "TRA-EQ-108": ("A37-6",),
}
from ._commun import VERSION_ANCIENNE  # noqa: E402


def _charger_equivalences():
    chemin = os.path.join(os.path.dirname(__file__), "versions_equivalentes.json")
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)["equivalences"]
    except FileNotFoundError:
        return {}


#: Versions passées dont la section « Montant » est identique à celle d'une
#: version codée (tools/cee/comparer_versions.py) : {code: {passée: codée}}.
VERSIONS_EQUIVALENTES = _charger_equivalences()

#: Versions que le catalogue désigne par leur arrêté, faute de PDF sur la page
#: du ministère au relevé : le numéro est lu au Journal officiel. Hors du
#: fichier JSON, que `comparer_versions.py` réécrit.
_VERSIONS_DESIGNEES_PAR_ARRETE = {
    # JO du 23/08/2026, texte 10 : « BAR-TH-174 (v. A86.4) » et
    # « BAR-TH-175 (v. A86.4) », annexe 1 de chaque fiche.
    "BAR-TH-174": {"arrêté du 17/08/2026": "A86-4"},
    "BAR-TH-175": {"arrêté du 17/08/2026": "A86-4"},
}
for _code, _noms in _VERSIONS_DESIGNEES_PAR_ARRETE.items():
    VERSIONS_EQUIVALENTES.setdefault(_code, {}).update(_noms)
del _code, _noms


def _resoudre_version(code, en_vigueur):
    """Version dont les coefficients seront employés à cette date."""
    en_vigueur = VERSIONS_EQUIVALENTES.get(code, {}).get(en_vigueur, en_vigueur)
    versions = VERSIONS_MULTIPLES.get(code)
    if versions is None:
        return VERSIONS_CODEES.get(code)
    if en_vigueur is None:
        return versions[-1]
    return en_vigueur if en_vigueur in versions else VERSION_ANCIENNE


def _version_codee(code, args, kwargs, en_vigueur=None):
    if code == "IND-UT-137":
        # L'appelant peut encore imposer la formule historique.
        version = kwargs.get("version", args[2] if len(args) > 2 else None)
        if version is not None:
            return str(version).lstrip("v")
    return _resoudre_version(code, en_vigueur)


_ALIAS_DATE = ("date_engagement", "date_execution", "date_commande")

#: Vrai pendant qu'un calcul passe par `calcul_CEE`, qui controle lui-meme la
#: validite : les fonctions de fiche appelees dessous ne la recontrolent pas.
_EN_CALCUL = contextvars.ContextVar("_EN_CALCUL", default=False)


def _extraire_date(kwargs):
    """Retire de `kwargs` la date d'engagement et ses alias ; la rend."""
    fournies = {k: kwargs.pop(k) for k in _ALIAS_DATE if k in kwargs}
    valeurs = {k: v for k, v in fournies.items() if v is not None}
    if len(valeurs) > 1:
        raise ValueError(
            "date d'engagement fournie deux fois (%s) : n'en donner qu'une."
            % ", ".join(sorted(valeurs)))
    return next(iter(valeurs.values()), None)


def _champs_validite(v, version_codee):
    return {
        "date_engagement": v["date_engagement"],
        "applicable": v["applicable"],
        "statut_validite": v["statut"],
        "date_debut_fiche": v["date_debut"],
        "date_fin_fiche": v["date_fin"],
        "version_en_vigueur": v["version_en_vigueur"],
        "version_codee": version_codee,
    }


def _alerter_version(code, v, version_codee, stacklevel=3):
    """Signale ce qui rend le montant douteux sans le rendre nul."""
    alertes = []
    en_vigueur = v["version_en_vigueur"]
    identique = VERSIONS_EQUIVALENTES.get(code, {}).get(en_vigueur)
    if version_codee and en_vigueur and version_codee not in (en_vigueur,
                                                               identique):
        alertes.append(
            "%s : coefficients codes selon la version %s, mais la version en "
            "vigueur au %s est %s. Le montant peut etre faux."
            % (code, version_codee, v["date_engagement"], en_vigueur))
    alertes += ["%s : %s" % (code, n) for n in v["notes"] if "ÉCART" in n]
    for a in alertes:
        warnings.warn(a, VersionFicheWarning, stacklevel=stacklevel)
    return alertes


def _annuler(resultat, v, version_codee):
    """Meme format que la fonction de fiche, volume et montant a zero."""
    if isinstance(resultat, str):
        data = json.loads(resultat)
        data["MWh_cumac"] = data["euro"] = 0.0
        if "kWh_cumac" in data:
            data["kWh_cumac"] = 0.0
        data.update(_champs_validite(v, version_codee))
        data["alerte"] = v["message"]
        return json.dumps(data, ensure_ascii=False)
    if isinstance(resultat, tuple):
        return (resultat[0], 0.0, 0.0) + tuple(resultat[3:])
    return resultat


def _annoter(resultat, v, version_codee, alertes):
    if isinstance(resultat, str):
        data = json.loads(resultat)
        data.update(_champs_validite(v, version_codee))
        if alertes:
            data["alerte"] = " | ".join(alertes)
        return json.dumps(data, ensure_ascii=False)
    return resultat


def _avec_validite(code):
    """Ajoute `date_engagement` (et ses alias) a une fonction de fiche.

    Sans date : la date du jour. Fiche non applicable : meme format de
    resultat, 0 MWh cumac, 0 euro, et `FicheNonApplicableWarning`.
    """
    def decorer(fonction):
        @functools.wraps(fonction)
        def fiche(*args, **kwargs):
            date = _extraire_date(kwargs)
            if _EN_CALCUL.get():
                return fonction(*args, **kwargs)
            v = validite_fiche(code, date)
            if code in VERSIONS_MULTIPLES and "version_fiche" not in kwargs:
                kwargs["version_fiche"] = _resoudre_version(
                    code, v["version_en_vigueur"])
            resultat = fonction(*args, **kwargs)
            version_codee = _version_codee(code, args, kwargs,
                                           v["version_en_vigueur"])
            if v["applicable"] is not True:
                alerter(v)
                return _annuler(resultat, v, version_codee)
            alertes = _alerter_version(code, v, version_codee)
            return _annoter(resultat, v, version_codee, alertes)
        fiche.code_fiche = code
        return fiche
    return decorer


def _as_dict_from_result(fiche_code, result):
    """Normalize result to a dict with kWh/MWh and euro."""
    if isinstance(result, str):
        try:
            data = json.loads(result)
        except json.JSONDecodeError:
            data = {"fiche_cee": fiche_code, "raw": result}
        return data

    if isinstance(result, (tuple, list)):
        # Expected format: (description, MWh_cumac, euro) or similar
        data = {
            "fiche_cee": fiche_code,
            "titre": result[0] if len(result) > 0 else None,
            "MWh_cumac": result[1] if len(result) > 1 else None,
            "euro": result[2] if len(result) > 2 else None,
            "euro_MWhcumac": euro_MWhcumac,
        }
        return data

    return {"fiche_cee": fiche_code, "raw": result}


def _ensure_kwh_cumac(data):
    if "kWh_cumac" not in data and "MWh_cumac" in data and data["MWh_cumac"] is not None:
        data["kWh_cumac"] = data["MWh_cumac"] * 1000
    return data


def list_fiches(include_deprecated=False, date_engagement=None):
    """Fiches CODEES applicables a la date d'engagement (defaut : ce jour).

    Pour toutes les fiches du catalogue officiel, codees ou non :
    `validite.fiches_applicables(date)`.
    """
    jour = normaliser_date(date_engagement)
    applicables = set(fiches_applicables(jour))
    active = sorted(k for k in FICHE_REGISTRY if k in applicables)
    if include_deprecated:
        return {"available": active,
                "deprecated": sorted(set(FICHE_REGISTRY) - applicables)}
    return active


def calcul_CEE(fiche, return_details=False, date_engagement=None,
               bonification=None, parametres_bonification=None, **kwargs):
    """
    Dispatcher générique de calcul CEE.

    Parameters
    ----------
    fiche : str
        Code fiche standardisée (ex: "IND-UT-103", "TRA-EQ-107").
    return_details : bool
        Si True, retourne un dict complet. Sinon retourne kWh_cumac.
    date_engagement : date, datetime ou str, optionnel
        Date d'engagement de l'opération (acceptation du devis, commande) :
        c'est elle qui fait foi. Alias acceptés : `date_execution`,
        `date_commande`. Par défaut : la date du jour (date de simulation).
        Si la fiche n'est pas applicable à cette date, le résultat vaut
        0 kWh cumac et une `FicheNonApplicableWarning` est émise.
    bonification : str, optionnel
        Identifiant d'une bonification (`bonifications.BONIFICATIONS`, ex.
        "4" pour les zones non interconnectées) appliquée au volume de base ;
        `bonifications.bonifications_possibles(fiche, date)` les liste.
        Sans effet si la fiche n'est pas applicable.
    parametres_bonification : dict, optionnel
        Paramètres de la bonification (catégorie de ménage, énergie
        remplacée, date_achevement...). Toute erreur remonte : pas de
        retombée sur le volume de base.
    **kwargs : dict
        Paramètres spécifiques à la fiche.
    """
    fiche_code = _normalize_fiche_code(fiche)
    kwargs["date_engagement"] = date_engagement
    date = _extraire_date(kwargs)

    if fiche_code not in FICHE_REGISTRY:
        connue = validite_fiche(fiche_code, date)["titre"]
        raison = FICHES_NON_CODEES.get(fiche_code)
        raise ValueError(
            f"Fiche non supportée : {fiche_code}"
            + (f" — fiche officielle « {connue} » dont le calcul n'est pas "
               f"codé." if connue else "")
            + (f" Raison : {raison}" if raison else ""))

    v = validite_fiche(fiche_code, date)
    if fiche_code in VERSIONS_MULTIPLES:
        kwargs["version_fiche"] = _resoudre_version(
            fiche_code, v["version_en_vigueur"])
    version_codee = _version_codee(fiche_code, (), kwargs,
                                   v["version_en_vigueur"])
    if v["applicable"] is not True:
        alerter(v)
        data = {
            "fiche_cee": fiche_code,
            "titre": v["titre"],
            "euro_MWhcumac": euro_MWhcumac,
            "kWh_cumac": 0.0,
            "MWh_cumac": 0.0,
            "euro": 0.0,
            "alerte": v["message"],
        }
    else:
        jeton = _EN_CALCUL.set(True)
        try:
            result = FICHE_REGISTRY[fiche_code](**kwargs)
        finally:
            _EN_CALCUL.reset(jeton)
        data = _ensure_kwh_cumac(_as_dict_from_result(fiche_code, result))
        alertes = _alerter_version(fiche_code, v, version_codee)
        if alertes:
            data["alerte"] = " | ".join(alertes)
    data.update(_champs_validite(v, version_codee))

    if bonification is not None and v["applicable"] is True:
        # Erreurs (paramètre manquant, hors période, source périmée) remontées
        # telles quelles : jamais de retombée silencieuse sur le volume de base.
        b = _bonifications.appliquer_bonification(
            bonification, fiche_code, data["kWh_cumac"], v["date_engagement"],
            **(parametres_bonification or {}))
        prix = data.get("euro_MWhcumac", euro_MWhcumac)
        data.update(
            kWh_cumac_base=b["kWh_cumac_base"],
            kWh_cumac=b["kWh_cumac_bonifie"],
            MWh_cumac=b["kWh_cumac_bonifie"] / 1000,
            euro=b["kWh_cumac_bonifie"] / 1000 * prix,
            bonification={k: b[k] for k in b
                          if k not in ("kWh_cumac_bonifie", "kWh_cumac_base")},
        )

    if return_details:
        return data
    return data.get("kWh_cumac")


def _wrap_TRA_EQ_101(longueur_uti, nb_voyage_an, nb_uti, **_):
    return TRA_EQ_101(longueur_uti, nb_voyage_an, nb_uti)


def _wrap_TRA_EQ_107(type_bateau, bassin_navigation, nb_voyage_uti, **_):
    return TRA_EQ_107(type_bateau, bassin_navigation, nb_voyage_uti)


def _wrap_TRA_EQ_108(type_ligne, nb_voyage_ligne, distance_routiere_france=None, distance_feroviaire_france=None,
                     version_fiche=None, **_):
    return TRA_EQ_108(type_ligne, nb_voyage_ligne, distance_routiere_france, distance_feroviaire_france,
                      version_fiche=version_fiche)


def _wrap_IND_UT_103(fonctionnement, Department, Heat_Use, puissance_nominale, **_):
    return IND_UT_103(fonctionnement, Department, Heat_Use, puissance_nominale)


def _wrap_IND_UT_130(fonctionnement, puissance_nominale, **_):
    return IND_UT_130(fonctionnement, puissance_nominale)


def _wrap_IND_UT_131(*, fonctionnement, Temperature, Geometry, S=None, D=None, L=None, version_fiche=None, **_):
    if Geometry == "plan":
        return IND_UT_131(fonctionnement, Temperature, Geometry, S, version_fiche=version_fiche)
    return IND_UT_131(fonctionnement, Temperature, Geometry, D, L, version_fiche=version_fiche)


def _wrap_IND_UT_134(fonctionnement, duree_contrat, puissance_nominale, **_):
    return IND_UT_134(fonctionnement, duree_contrat, puissance_nominale)


def _wrap_IND_UT_135(fonctionnement, Department, Supply_Temperature, puissance_nominale, **_):
    return IND_UT_135(fonctionnement, Department, Supply_Temperature, puissance_nominale)


def _wrap_IND_UT_136(fonctionnement, Equipement_type, puissance_nominale, **_):
    return IND_UT_136(fonctionnement, Equipement_type, puissance_nominale)


def _wrap_IND_UT_102(application, puissance_nominale, **_):
    return IND_UT_102(application, puissance_nominale)


def _wrap_IND_UT_114(application, puissance_nominale, **_):
    return IND_UT_114(application, puissance_nominale)


def _wrap_IND_UT_127(type_transmission, puissance_nominale, **_):
    return IND_UT_127(type_transmission, puissance_nominale)


def _wrap_IND_UT_132(puissance_utile, **_):
    return IND_UT_132(puissance_utile)


def _wrap_IND_UT_133(heures_fonctionnement, taux_freinage, puissance_utile, **_):
    return IND_UT_133(heures_fonctionnement, taux_freinage, puissance_utile)


def _wrap_IND_UT_104(fonctionnement, puissance_nominale, **_):
    return IND_UT_104(fonctionnement, puissance_nominale)


def _wrap_IND_UT_105(fonctionnement, puissance_nominale, **_):
    return IND_UT_105(fonctionnement, puissance_nominale)


def _wrap_IND_UT_118(nature, fonctionnement, puissance_nominale, temperature_fumees=None, **_):
    return IND_UT_118(nature, fonctionnement, puissance_nominale, temperature_fumees=temperature_fumees)


def _wrap_IND_UT_125(fonctionnement, puissance_nominale, zone=None, Department=None, **_):
    return IND_UT_125(fonctionnement, puissance_nominale, zone=zone, Department=Department)


def _wrap_IND_UT_113(type_condensation, delta_T, fonctionnement, puissance_nominale, **_):
    return IND_UT_113(type_condensation, delta_T, fonctionnement, puissance_nominale)


def _wrap_IND_UT_115(puissance_nominale, **_):
    return IND_UT_115(puissance_nominale)


def _wrap_IND_UT_116(type_condensation, puissance_nominale, zone=None, Department=None, **_):
    return IND_UT_116(type_condensation, puissance_nominale, zone=zone, Department=Department)


def _wrap_IND_UT_120(puissance_nominale, **_):
    return IND_UT_120(puissance_nominale)


def _wrap_IND_UT_122(fonctionnement, puissance_nominale, **_):
    return IND_UT_122(fonctionnement, puissance_nominale)


def _wrap_IND_UT_124(nb_compresseurs, type_sequenceur, puissance_nominale, **_):
    return IND_UT_124(nb_compresseurs, type_sequenceur, puissance_nominale)


def _wrap_IND_UT_140(fonctionnement, debit_air, **_):
    return IND_UT_140(fonctionnement, debit_air)


def _wrap_TRA_EQ_133(nb_vehicules=1, **_):
    return TRA_EQ_133(nb_vehicules)


def _wrap_IND_UT_141(puissance_thermique_nominale, puissance_remplacee=None,
                     besoin_chaleur_max=None, configuration="totale", **_):
    return IND_UT_141(puissance_thermique_nominale,
                      puissance_remplacee=puissance_remplacee,
                      besoin_chaleur_max=besoin_chaleur_max,
                      configuration=configuration)


def _wrap_IND_UT_129(nature, fonctionnement, puissance_nominale, **_):
    return IND_UT_129(nature, fonctionnement, puissance_nominale)


def _wrap_IND_UT_137(Q, Eelec, version=None, version_fiche=None, **_):
    return IND_UT_137(Q, Eelec, version=version, version_fiche=version_fiche)


def _wrap_IND_UT_138(D, Precup, rendement, Pconso, **_):
    return IND_UT_138(D, Precup, rendement, Pconso)


def _wrap_IND_UT_139(rendement, capacite_stockage, nb_cycles, **_):
    return IND_UT_139(rendement, capacite_stockage, nb_cycles)


def _wrap_IND_EN_101(type_construction, surface, **_):
    return IND_EN_101(type_construction, surface)


def _wrap_IND_EN_102(type_construction, surface, version_fiche=None, **_):
    return IND_EN_102(type_construction, surface, version_fiche=version_fiche)


def _wrap_IND_BA_110(type_chauffage, fonctionnement=None, hauteur=None, puissance_nominale=None, zone=None,
                     Department=None, version_fiche=None, **_):
    return IND_BA_110(type_chauffage, fonctionnement, hauteur, puissance_nominale, zone=zone, Department=Department,
                      version_fiche=version_fiche)


def _wrap_IND_BA_113(surface, zone=None, Department=None, **_):
    return IND_BA_113(surface, zone=zone, Department=Department)


def _wrap_IND_BA_114(surface, zone_geographique="metropole", **_):
    return IND_BA_114(surface, zone_geographique=zone_geographique)


def _wrap_IND_BA_117(type_appareil, fonctionnement, puissance_nominale, zone=None, Department=None, **_):
    return IND_BA_117(type_appareil, fonctionnement, puissance_nominale, zone=zone, Department=Department)


FICHE_REGISTRY = {
    "TRA-EQ-101": _wrap_TRA_EQ_101,
    "TRA-EQ-107": _wrap_TRA_EQ_107,
    "TRA-EQ-108": _wrap_TRA_EQ_108,
    "IND-UT-103": _wrap_IND_UT_103,
    "IND-UT-130": _wrap_IND_UT_130,
    "IND-UT-131": _wrap_IND_UT_131,
    "IND-UT-134": _wrap_IND_UT_134,
    "IND-UT-135": _wrap_IND_UT_135,
    "IND-UT-136": _wrap_IND_UT_136,
    "IND-UT-102": _wrap_IND_UT_102,
    "IND-UT-104": _wrap_IND_UT_104,
    "IND-UT-105": _wrap_IND_UT_105,
    "IND-UT-113": _wrap_IND_UT_113,
    "IND-UT-114": _wrap_IND_UT_114,
    "IND-UT-115": _wrap_IND_UT_115,
    "IND-UT-116": _wrap_IND_UT_116,
    "IND-UT-118": _wrap_IND_UT_118,
    "IND-UT-120": _wrap_IND_UT_120,
    "IND-UT-122": _wrap_IND_UT_122,
    "IND-UT-124": _wrap_IND_UT_124,
    "IND-UT-125": _wrap_IND_UT_125,
    "IND-UT-127": _wrap_IND_UT_127,
    "IND-UT-129": _wrap_IND_UT_129,
    "IND-UT-132": _wrap_IND_UT_132,
    "IND-UT-133": _wrap_IND_UT_133,
    "IND-UT-137": _wrap_IND_UT_137,
    "IND-UT-138": _wrap_IND_UT_138,
    "IND-UT-139": _wrap_IND_UT_139,
    "IND-UT-140": _wrap_IND_UT_140,
    "IND-UT-141": _wrap_IND_UT_141,
    "TRA-EQ-133": _wrap_TRA_EQ_133,
    "IND-BA-110": _wrap_IND_BA_110,
    "IND-BA-113": _wrap_IND_BA_113,
    "IND-BA-114": _wrap_IND_BA_114,
    "IND-BA-117": _wrap_IND_BA_117,
    "IND-EN-101": _wrap_IND_EN_101,
    "IND-EN-102": _wrap_IND_EN_102,
}


# --------------------------------------------------------------------------
# Fiches des modules de secteur (`fiches_*.py`)
# --------------------------------------------------------------------------

#: Fiches officielles dont le calcul n'est volontairement PAS codé, avec la
#: raison (montant dépendant d'un calcul non publié, formule illisible...).
FICHES_NON_CODEES = {}

_MODULES_FICHES = ("fiches_agri", "fiches_bar", "fiches_bat", "fiches_res_tra")


def _titre_officiel(code):
    return validite_fiche(code)["titre"]


def _exposer(code, fonction):
    """Fonction publique au format du module : JSON via `_cee_result`."""
    @functools.wraps(fonction)
    def publique(*args, **kwargs):
        res = dict(fonction(*args, **kwargs))
        kwh = float(res.pop("kWh_cumac"))
        if kwh < 0:
            res["alerte_negatif"] = ("volume calculé négatif (%g kWh cumac) "
                                     "ramené à 0." % kwh)
        return _cee_result(code, _titre_officiel(code), kwh, extra=res)
    return publique


def _integrer(module):
    for code, info in module.FICHES.items():
        nom = code.replace("-", "_")
        if code in FICHE_REGISTRY or nom in globals():
            raise RuntimeError("fiche %s codée deux fois (%s)"
                               % (code, module.__name__))
        versions = tuple(info["versions"])
        if len(versions) > 1:
            VERSIONS_MULTIPLES[code] = versions
        else:
            VERSIONS_CODEES[code] = versions[0]
        globals()[nom] = _exposer(code, info["fonction"])
        FICHE_REGISTRY[code] = (
            lambda _nom=nom, **kw: globals()[_nom](**kw))
    FICHES_NON_CODEES.update(getattr(module, "NON_CODEES", {}))


import importlib  # noqa: E402

for _module in _MODULES_FICHES:
    try:
        _integrer(importlib.import_module("." + _module, __package__))
    except ModuleNotFoundError as e:
        if e.name != "%s.%s" % (__package__, _module):
            raise
del _module

# Chaque fonction de fiche accepte `date_engagement` (et ses alias) quand on
# l'appelle directement, hors `calcul_CEE`.
for _nom in [n for n in list(globals()) if re.fullmatch(r"[A-Z]+_[A-Z]+_\d{3}", n)]:
    globals()[_nom] = _avec_validite(_normalize_fiche_code(_nom))(globals()[_nom])
del _nom

#: Fiches codees qui ne sont plus (ou pas encore) applicables a la date de
#: l'import. Conserve pour les appelants ; preferer `list_fiches(date)`.
DEPRECATED_FICHES = set(list_fiches(include_deprecated=True)["deprecated"])
