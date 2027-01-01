"""Dimensionnement de reseau aeraulique : perte constante, regain statique.

C'EST UN SERVICE, PAS UN COMPOSANT
-----------------------------------
Ce module ne se branche sur rien. Il prend une description de reseau et rend
un tableau : fonctions pures, aucun `FluidPort`, aucun etat, aucun
`calculate()`. Un `Object` avec `Inlet`/`Outlet` suggererait qu'on peut
l'inserer dans un reseau -- or il PRODUIT le reseau. Meme raisonnement que
`FanSystemEffect` en 80-7 : le type doit interdire le mauvais usage.

PERTE CONSTANTE : L'ORDRE EST IMPOSE, ET IL EST CONTRE-INTUITIF
----------------------------------------------------------------
    << The equal friction method [...] uses a CONSTANT FRICTION RATE. The
       TARGET VELOCITY DETERMINES THE SIZE OF THE FIRST DUCT SECTION both
       downstream and upstream of the fan. From the size determined by the
       target velocity, THE DESIGN FRICTION RATE IS DETERMINED to size all
       remaining duct sections. >>
    -- ASHRAE Handbook-Fundamentals, 2021 SI, ch.21, §6.3, p.21.19.

Ce n'est donc PAS l'utilisateur qui choisit `j` : c'est la VITESSE CIBLE de
la premiere section qui le fixe. `j*` est un RESULTAT de la section initiale,
pas une donnee d'entree du reseau.

    1. D1 <- plus petit diametre de la serie tel que V1 <= V_cible
    2. j* <- j(Q1, D1)                       le taux de conception, DEDUIT
    3. pour chaque section i : Di <- plus petit diametre tel que j(Qi,Di) <= j*

REGAIN STATIQUE : DESCENDANT, DISCRET, ET LE CRITERE D'ARRET SURPREND
----------------------------------------------------------------------
    dp_s,1-2 = (pv1 - pv2) - dp_t,1-2                        eq. (41)
    -- 2021 SI, ch.21, p.21.19.

    << This method sizes the main and branch ducts after a junction so that
       the recovery in static pressure caused by the reduced velocity is
       APPROXIMATELY EQUAL to the total pressure drop caused by the duct and
       fittings [...] TYPICALLY THE NEXT SMALLER SIZE AVAILABLE is selected
       and the calculations are repeated. >>

🔴 LE CRITERE D'ARRET SE LIT DANS LA TABLE 16, ET IL EST INVERSE DE CELUI
QU'ON SUPPOSE. La << Static Regain Iteration Process for Section 4 >>
(2021 SI, ch.21, Table 16, p.21.29) publie ses deux iterations :

    iteration 1 : taille 375 mm ->  (pv1-pv2) - dp = +19
    iteration 2 : taille 350 mm ->  (pv1-pv2) - dp =  -7   << Solution >>

On part de la taille AMONT, on descend d'un cran tant que l'expression reste
POSITIVE, et on retient le PREMIER cran qui la rend NEGATIVE. ASHRAE accepte
donc un leger deficit de regain plutot qu'un exces -- et la Table 17 le
confirme : la section 4 vaut bien 350 mm en regain statique.

⚠️ LA FORME CLASSIQUE DU REGAIN EST INTERDITE PAR LA SOURCE :

    dp_r = R . (pv1 - pv2)                   eq. (46), 2001, ch.34, p.34.18

    << Typically R-values ranging from 0.5 to 0.95 have been used. [...] THE
       CLASSICAL STATIC REGAIN METHOD USING AN R-VALUE SHOULD NOT BE USED
       BECAUSE R IS NOT PREDICTABLE. >>

C'est la forme qu'on trouve dans la plupart des cours et mementos en ligne.
Elle n'est pas implementee ici, et aucun parametre `R` n'existe.

METHODE T : HORS PERIMETRE, ET C'EST ASHRAE QUI TRANCHE
--------------------------------------------------------
    << In 1988, Dr. Robert J. Tsal developed the T-method to design systems
       with a minimum LCC. The T-method was technically sound, but the system
       cost was not sufficiently accurate. As a result, THE T-METHOD WAS
       REMOVED FROM THE HANDBOOK IN 2013. >>
    -- 2021 SI, ch.21, p.21.20.

Elle est encore decrite dans la 2001 (ch.34, p.34.19-34.21) et serait donc
implementable. Trois raisons de s'en abstenir : ASHRAE l'a retiree pour
imprecision des couts ; sa fonction objectif exige des donnees ECONOMIQUES
(heures de fonctionnement, taux d'actualisation, duree d'amortissement) dont
une bibliotheque de cycles thermodynamiques n'a pas vocation a porter ; et
elle optimise un cout de cycle de vie, pas un critere hydraulique -- elle
n'est pas de meme nature que les deux autres.

AUCUNE fonction de ce module ne la propose, ni ne l'approche.
"""

import math

import pandas as pd

from ThermodynamicCycles.Aeraulic import duct_sizes
from ThermodynamicCycles.line_velocity import velocity as _line_velocity
from ThermodynamicCycles.Aeraulic.StraightPipe import Object as _StraightPipe


# ---------------------------------------------------------------------------
# Series de diametres
# ---------------------------------------------------------------------------

# 🔴 CE N'EST PAS UNE SERIE NORMALISEE, ET ELLE N'EST JAMAIS LE DEFAUT.
#
# Les diametres ci-dessous sont TRANSCRITS de la Table 17 << Summary of System
# Duct Sizes >> de l'Example 8 -- *ASHRAE Handbook-Fundamentals, 2021 SI,
# ch.21, Table 17, p.21.29* -- relue VISUELLEMENT sur la page rendue, la
# couche texte ne faisant pas foi.
#
# Elle existe pour UNE raison : rejouer le golden de l'Example 8. ASHRAE
# dimensionne en pouces convertis (15", 14", 13", 12", 10", 9", 8") ; la serie
# ISO R10/R20 du cours MFA, livree par 80-6 et qui reste le DEFAUT, ne contient
# aucun de ces diametres -- ni 375, ni 350, ni 325, ni 300.
#
# ⚠️ AUCUNE valeur n'est completee : les trous restent des trous. Cette liste
# est exactement ce que la Table 17 imprime, pas une serie de fabrication
# reconstituee. La citer comme telle serait la fabriquer.
ASHRAE_EXAMPLE8_SERIES_MM = (200, 225, 250, 300, 325, 350, 375)

ASHRAE_EXAMPLE8_SERIES_SOURCE = (
    'ASHRAE Handbook-Fundamentals, 2021 SI, ch.21, Table 17 '
    '"Summary of System Duct Sizes", p.21.29 (Example 8) -- diametres de '
    "l'exemple, PAS une serie normalisee de fabrication")


#: Diametre des quatre raccordements terminaux de l'Example 8 (boites VAV T1 a
#: T4) : 200 mm, Tables 14, 15 et 17, p.21.26-21.29. C'est une DONNEE de
#: l'exemple, retenue seulement avec la serie 'ashrae_example8'.
ASHRAE_EXAMPLE8_TERMINAL_D_MM = 200

#: Traitement d'un raccordement terminal SANS diametre impose `D_m`.
TERMINAL_SIZING = (None, 'method', 'smallest')


def _serie(series):
    """Rend la suite de diametres, en METRES et triee.

    `series` accepte le nom d'une serie de 80-6 ('principal',
    'complementary'), la chaine 'ashrae_example8', ou une suite de diametres
    en metres fournie par l'appelant.
    """
    if series is None:
        series = 'principal'
    if isinstance(series, str):
        if series.strip().lower() in ('ashrae_example8', 'ashrae-example8'):
            return tuple(d / 1000.0 for d in ASHRAE_EXAMPLE8_SERIES_MM)
        return tuple(d / 1000.0 for d in duct_sizes.standard_series(series))
    valeurs = sorted(float(d) for d in series)
    if not valeurs:
        raise ValueError('la serie de diametres fournie est vide')
    return tuple(valeurs)


# ---------------------------------------------------------------------------
# Grandeurs hydrauliques
# ---------------------------------------------------------------------------

def velocity(flow_m3_s, d_m):
    """Vitesse debitante dans un conduit rond (`ThermodynamicCycles.line_velocity`)."""
    return _line_velocity(flow_m3_s, d_m)


def friction_rate(flow_m3_s, d_m, rho=1.2, mu=1.81e-5, epsilon=0.00009):
    """Taux de frottement `j` en Pa/m dans un conduit rond.

    `j = lambda . (1/Dh) . rho.u^2/2` -- la perte lineique par metre.
    Le facteur de frottement reprend les correlations de `Aeraulic/StraightPipe`
    (Haaland, puis 64/Re en laminaire) : elles ne sont pas reecrites ici.
    """
    d_m = float(d_m)
    u = velocity(flow_m3_s, d_m)
    re = _StraightPipe.calculate_reynolds_number(rho, u, d_m, mu)
    if re <= 0:
        return 0.0
    if re < 2300:
        lambda_ = 64.0 / re
    else:
        lambda_ = _StraightPipe._friction_factor_haaland(re, float(epsilon) / d_m)
    return lambda_ * (1.0 / d_m) * (rho * u ** 2 / 2.0)


def dynamic_pressure(flow_m3_s, d_m, rho=1.2):
    """`pv = rho.V^2/2` -- 2021 SI, ch.21, p.21.9, eq. (29)."""
    return 0.5 * float(rho) * velocity(flow_m3_s, d_m) ** 2


def _nombre(valeur, quoi, minimum_exclu=True):
    """`valeur` en flottant fini, > 0 (ou >= 0) ; sinon ValueError."""
    try:
        x = float(valeur)
    except (TypeError, ValueError):
        raise ValueError('%s : nombre attendu, recu %r' % (quoi, valeur)) from None
    if not math.isfinite(x) or x < 0 or (minimum_exclu and x == 0):
        raise ValueError('%s doit etre %s 0 (recu %r)'
                         % (quoi, '>' if minimum_exclu else '>=', valeur))
    return x


def _verifier_sections(sections, vitesse, parents=False, terminal_sizing=None,
                       d_impose=True):
    """Controle les entrees et rend la liste des sections (VB77, 23/12/2026).

    Refus nommes : liste vide, identifiant absent ou en double, debit nul,
    negatif ou absent, longueur negative, `D_m` mal employe. Avec
    `parents=True` (regain statique), le `parent` de chaque section
    dimensionnee par la methode doit etre declare AVANT elle.
    """
    sections = list(sections)
    if not sections:
        raise ValueError('aucune section a dimensionner : la liste est vide')
    _nombre(vitesse, 'vitesse de dimensionnement (m/s)')
    if terminal_sizing not in TERMINAL_SIZING:
        raise ValueError('terminal_sizing=%r inconnu (%s)' % (
            terminal_sizing, ', '.join(repr(v) for v in TERMINAL_SIZING)))
    vus = set()
    for rang, section in enumerate(sections):
        if section.get('id') is None:
            raise ValueError('section de rang %d : cle id absente' % (rang + 1,))
        nom = 'section %r' % (section['id'],)
        if section['id'] in vus:
            raise ValueError('%s : identifiant en double' % nom)
        _nombre(section.get('flow_m3_s'), '%s : flow_m3_s' % nom)
        _nombre(section.get('length_m', 0.0), '%s : length_m' % nom, False)
        if section.get('D_m') is not None:
            if not d_impose:
                raise ValueError('%s : D_m n\'est pas lu par cette methode' % nom)
            if rang == 0:
                raise ValueError('%s : D_m refuse, la section initiale est '
                                 'dimensionnee par la vitesse cible' % nom)
            if not section.get('terminal'):
                raise ValueError('%s : D_m n\'est lu qu\'avec terminal=True' % nom)
            _nombre(section['D_m'], '%s : D_m' % nom)
        par_methode = (not section.get('terminal')
                       or (section.get('D_m') is None
                           and terminal_sizing == 'method'))
        if parents and rang > 0 and par_methode:
            if section.get('parent') not in vus:
                raise ValueError(
                    '%s : parent %r inconnu ou declare apres elle ; le regain '
                    'statique part du diametre amont'
                    % (nom, section.get('parent')))
        vus.add(section['id'])
    return sections


def _diametre_terminal(section, series, serie, terminal_sizing, motif):
    """`(diametre, drapeau)` d'un raccordement terminal, ou `None` si la
    methode doit le dimensionner (`terminal_sizing='method'`).

    ASHRAE Fundamentals 2021 SI, ch.21, p.21.19 : << VAV terminal unit inlet
    duct should be the same size as the inlet to the box >>. Le diametre est
    donc celui de la boite ou du diffuseur : une DONNEE.
    """
    if section.get('D_m') is not None:
        return float(section['D_m']), (
            'raccordement terminal : diametre impose par la boite ou le '
            'diffuseur (2021 SI, ch.21, p.21.19)')
    if terminal_sizing == 'method':
        return None
    if terminal_sizing == 'smallest':
        return serie[0], motif
    if (isinstance(series, str) and series.strip().lower()
            in ('ashrae_example8', 'ashrae-example8')):
        return ASHRAE_EXAMPLE8_TERMINAL_D_MM / 1000.0, motif
    raise ValueError(
        'section %r : raccordement terminal sans diametre. Donner D_m (m), '
        'l\'entree de la boite VAV ou du diffuseur, ou choisir '
        "terminal_sizing='method' (dimensionne comme les autres sections)"
        % (section['id'],))


_DRAPEAU_TERMINAL_METHODE = (
    'raccordement terminal sans D_m : dimensionne par la methode, a comparer '
    'a l\'entree de la boite ou du diffuseur (2021 SI, ch.21, p.21.19)')


def _diametre_pour_vitesse(flow_m3_s, v_cible, serie):
    """Plus petit diametre de la serie tel que V <= v_cible.

    Arrondi VERS LE HAUT : reduire encore ferait monter la vitesse au-dessus
    de la cible.
    """
    for d in serie:
        if velocity(flow_m3_s, d) <= v_cible:
            return d, False
    return serie[-1], True          # meme le plus grand ne suffit pas


def _diametre_pour_j(flow_m3_s, j_cible, serie, rho, mu, epsilon):
    """Plus petit diametre de la serie tel que j <= j_cible."""
    for d in serie:
        if friction_rate(flow_m3_s, d, rho, mu, epsilon) <= j_cible:
            return d, False
    return serie[-1], True


# ---------------------------------------------------------------------------
# Methodes de dimensionnement
# ---------------------------------------------------------------------------

def size_equal_friction(sections, target_velocity, rho=1.2, mu=1.81e-5,
                        epsilon=0.00009, series='principal',
                        long_section_m=4.5, terminal_sizing=None):
    """Dimensionne un reseau arborescent a taux de frottement constant.

    `sections` : suite de dicts `{'id', 'flow_m3_s', 'length_m', 'parent',
    'terminal', 'D_m'}`. La topologie est FOURNIE et arborescente -- ce module ne la
    decouvre pas et ne resout aucun maillage.

    La PREMIERE section de la liste est la section initiale : c'est elle que
    la vitesse cible dimensionne, et c'est d'elle que `j*` se deduit.

    `terminal=True` marque un raccordement terminal (antenne de diffuseur ou
    de boite VAV) : la source l'exclut du taux de conception, il prend la
    taille de l'entree de la boite ou du diffuseur (2021 SI, ch.21, p.21.19).
    Cette taille est une donnee : cle `D_m` (m), obligatoire. Sans elle :
    `terminal_sizing=None` (defaut) refuse par ValueError ; `'method'`
    dimensionne au taux de conception, avec un drapeau ; `'smallest'` rend
    l'ancien calcul (plus petit diametre de la serie, sans egard au debit).
    La serie `'ashrae_example8'` porte la donnee de l'exemple, 200 mm.

    Entrees refusees par une ValueError qui nomme la section : voir
    `_verifier_sections`.

    Rend un `pandas.DataFrame`, une ligne par section.
    """
    sections = _verifier_sections(sections, target_velocity,
                                  terminal_sizing=terminal_sizing)
    serie = _serie(series)
    lignes = []
    drapeaux_globaux = []

    premiere = sections[0]
    d1, hors_serie = _diametre_pour_vitesse(
        float(premiere['flow_m3_s']), float(target_velocity), serie)
    j_etoile = friction_rate(premiere['flow_m3_s'], d1, rho, mu, epsilon)
    if hors_serie:
        drapeaux_globaux.append(
            'section initiale : meme le plus grand diametre de la serie '
            'depasse la vitesse cible')

    for section in sections:
        q = float(section['flow_m3_s'])
        drapeaux = []
        terminal = None
        if section is not premiere and section.get('terminal'):
            terminal = _diametre_terminal(
                section, series, serie, terminal_sizing,
                'raccordement terminal : hors taux de conception (2021 SI, '
                'ch.21, p.21.19)')
            if terminal is None:
                drapeaux.append(_DRAPEAU_TERMINAL_METHODE)
        if section is premiere:
            d = d1
        elif terminal:
            d = terminal[0]
            drapeaux.append(terminal[1])
        else:
            d, borne = _diametre_pour_j(q, j_etoile, serie, rho, mu, epsilon)
            if borne:
                drapeaux.append(
                    'aucun diametre de la serie ne tient le taux de '
                    'conception : le plus grand est retenu')

        lignes.append(_ligne(section, d, j_etoile, rho, mu, epsilon,
                             drapeaux, long_section_m))

    df = pd.DataFrame(lignes).set_index('id')
    df.attrs['method'] = 'equal_friction'
    df.attrs['j_design_pa_m'] = j_etoile
    df.attrs['flags'] = drapeaux_globaux
    return df


def size_static_regain(sections, target_velocity, rho=1.2, mu=1.81e-5,
                       epsilon=0.00009, series='principal',
                       long_section_m=4.5, terminal_sizing=None):
    """Dimensionne par regain statique -- 2021 SI, ch.21, eq. (41).

    ⚠️ N'IMPLEMENTE PAS la forme classique a facteur `R` (eq. 46 de la 2001),
    qu'ASHRAE deconseille explicitement : `R` n'est pas previsible. Aucun
    parametre `R` n'existe dans cette signature, et c'est deliberé.

    ALGORITHME, tel que la Table 16 le publie sur la section 4 : on part de la
    taille AMONT, on descend d'un cran tant que `(pv_amont - pv) - dp` reste
    POSITIF, et on retient le PREMIER cran qui la rend NEGATIVE.

    La boucle TERMINE PAR CONSTRUCTION : le nombre de crans est fini. Un
    compteur d'iterations sur une boucle finie serait un faux filet -- le
    risque n'est pas la divergence mais l'absence de cran satisfaisant, qui
    est signalee par un drapeau et non par un resultat silencieux.

    `parent` est requis et doit etre declare avant son aval (sauf section
    initiale). Raccordements terminaux (`D_m`, `terminal_sizing`) et entrees
    refusees : comme `size_equal_friction`.
    """
    sections = _verifier_sections(sections, target_velocity, parents=True,
                                  terminal_sizing=terminal_sizing)
    serie = _serie(series)
    lignes = []

    premiere = sections[0]
    d1, hors_serie = _diametre_pour_vitesse(
        float(premiere['flow_m3_s']), float(target_velocity), serie)
    j_etoile = friction_rate(premiere['flow_m3_s'], d1, rho, mu, epsilon)

    retenus = {premiere['id']: d1}

    for section in sections:
        q = float(section['flow_m3_s'])
        longueur = float(section.get('length_m', 0.0))
        drapeaux = []

        terminal = None
        if section is not premiere and section.get('terminal'):
            terminal = _diametre_terminal(
                section, series, serie, terminal_sizing,
                'raccordement terminal : hors regain (2021 SI, ch.21, p.21.19)')
            if terminal is None:
                drapeaux.append(_DRAPEAU_TERMINAL_METHODE)
        if section is premiere:
            d = d1
        elif terminal:
            d = terminal[0]
            drapeaux.append(terminal[1])
        else:
            parent = section['parent']
            d_amont = retenus[parent]
            q_amont = _debit_de(sections, parent)
            pv_amont = dynamic_pressure(q_amont, d_amont, rho)

            candidats = [c for c in serie if c <= d_amont]
            # 🔴 LE CRITERE EST << LE PLUS PROCHE DE ZERO >>, PAS UN CHANGEMENT
            # DE SIGNE. La Table 15 publie les trois iterations de la section 6
            # et retient celle dont le regain net vaut +8, pas la suivante qui
            # vaut -16 :
            #     6a (350) : (69 - 31) - 14 = +24
            #     6b (325) : (69 - 41) - 20 =  +8   << size selected >>
            #     6c (300) : (69 - 57) - 28 = -16
            # tandis que la section 4 retient -7 plutot que +19. Ni << premier
            # negatif >> ni << plus petit positif >> ne rendent les deux : le
            # critere est |regain net| MINIMAL, et c'est exactement ce que le
            # texte enonce -- << the recovery in static pressure [...] is
            # APPROXIMATELY EQUAL to the total pressure drop >>.
            meilleur = None
            for candidat in sorted(candidats, reverse=True):
                pv = dynamic_pressure(q, candidat, rho)
                # ⚠️ `dp` est la perte TOTALE de la section -- frottement ET
                # singularites (Table 16 : (93-69) - 31 = -7, ou 31 Pa est le
                # total de la Table 14, pas le seul frottement).
                somme_c = _sum_c_pour(section, candidat)
                dp = (friction_rate(q, candidat, rho, mu, epsilon) * longueur
                      + somme_c * pv)
                regain_net = (pv_amont - pv) - dp
                if meilleur is None or abs(regain_net) < abs(meilleur[1]):
                    meilleur = (candidat, regain_net)
            d = meilleur[0] if meilleur else d_amont
            if meilleur and abs(meilleur[1]) > 0.5 * pv_amont:
                drapeaux.append(
                    'aucun cran de la serie n\'approche l\'equilibre du regain '
                    '(meilleur ecart : %.1f Pa)' % (meilleur[1],))

        retenus[section['id']] = d
        lignes.append(_ligne(section, d, j_etoile, rho, mu, epsilon,
                             drapeaux, long_section_m))

    df = pd.DataFrame(lignes).set_index('id')
    df.attrs['method'] = 'static_regain'
    df.attrs['j_design_pa_m'] = j_etoile
    df.attrs['flags'] = []
    return df


def size_constant_velocity(sections, transport_velocity, rho=1.2, mu=1.81e-5,
                           epsilon=0.00009, series='principal',
                           long_section_m=4.5):
    """Extraction industrielle : diametre impose par la vitesse de transport.

    *ASHRAE Handbook-Fundamentals, 2021 SI, ch.21, §6.4 et Example 9.*

    🔴 L'ARRONDI VA DANS L'AUTRE SENS QUE POUR LA PERTE CONSTANTE, et c'est
    physique : la vitesse de transport est un MINIMUM -- elle maintient les
    particules en suspension. On retient donc le plus grand diametre tel que
    `V >= V_transport`, c'est-a-dire un arrondi VERS LE BAS.

    Mesure sur l'Example 9 : 850 L/s a 20 m/s donne un diametre calcule de
    232,6 mm ; ASHRAE retient 224 mm, ou la vitesse vaut 21,6 m/s -- donc
    bien au-dessus du minimum, et non en dessous.

    `terminal` n'a pas d'effet ici ; `D_m` est refuse.
    """
    sections = _verifier_sections(sections, transport_velocity, d_impose=False)
    serie = _serie(series)
    lignes = []

    for section in sections:
        q = float(section['flow_m3_s'])
        drapeaux = []
        candidats = [d for d in serie
                     if velocity(q, d) >= float(transport_velocity)]
        if candidats:
            d = max(candidats)
        else:
            d = serie[0]
            drapeaux.append(
                'aucun diametre de la serie ne tient la vitesse de transport '
                'minimale : le plus petit est retenu')
        lignes.append(_ligne(section, d, None, rho, mu, epsilon, drapeaux,
                             long_section_m))

    df = pd.DataFrame(lignes).set_index('id')
    df.attrs['method'] = 'constant_velocity'
    df.attrs['flags'] = []
    return df


# ---------------------------------------------------------------------------

def _sum_c_pour(section, d_m):
    """Somme des coefficients de la section, POUR LE DIAMETRE TESTE.

    🔴 `C` N'EST PAS CONSTANT QUAND ON REDIMENSIONNE. Le te qui termine une
    section est un `SD5-12` dont le coefficient depend du rapport `Ds/Dc` :
    la Table 15 publie 0.14 a 350 mm, **0.15** a 325 et 0.13 a 300 pour la
    MEME section 6. Employer une valeur unique fausse le regain.

    `section['sum_C_by_D_mm']`, s'il est fourni, donne les coefficients
    publies par diametre ; sinon on retombe sur `sum_C`, ce qui reste juste
    tant qu'on ne redimensionne pas.
    """
    par_diametre = section.get('sum_C_by_D_mm')
    if par_diametre:
        cle = int(round(float(d_m) * 1000.0))
        if cle in par_diametre:
            return float(par_diametre[cle])
    return float(section.get('sum_C', 0.0))


def _debit_de(sections, identifiant):
    return next(float(s['flow_m3_s']) for s in sections
                if s['id'] == identifiant)


def _ligne(section, d, j_etoile, rho, mu, epsilon, drapeaux, long_section_m):
    q = float(section['flow_m3_s'])
    longueur = float(section.get('length_m', 0.0))
    v = velocity(q, d)
    j = friction_rate(q, d, rho, mu, epsilon)
    somme_c = float(section.get('sum_C', 0.0))
    pv = dynamic_pressure(q, d, rho)

    if longueur > long_section_m:
        drapeaux = list(drapeaux) + [
            'section de plus de %.1f m : hors taux de conception (2021 SI, '
            'ch.21, p.21.19)' % (long_section_m,)]

    return {
        'id': section['id'],
        'parent': section.get('parent'),
        'flow_m3_s': q,
        'D_norm_m': d,
        'V_m_s': v,
        'j_pa_m': j,
        'length_m': longueur,
        'pv_pa': pv,
        'sum_C': somme_c,
        'delta_P_pa': j * longueur + somme_c * pv,
        'flags': drapeaux,
    }


def path_total_pressure(df, path_ids):
    """Perte totale cumulee le long d'un chemin, en Pa."""
    return float(sum(df.loc[i, 'delta_P_pa'] for i in path_ids))


def system_unbalance(df, paths):
    """Desequilibre de chaque chemin par rapport au plus resistant.

    Rend `{nom: (p_t, desequilibre)}`. Le chemin critique porte 0 %.

    ⚠️ Au-dela d'environ 30 %, ASHRAE recommande de reprendre les DIAMETRES
    plutot que de compenser au registre (2021 SI, ch.21, p.21.19) -- c'est le
    seuil que `Balancing.verify_balance()` signale en 80-9.
    """
    totaux = dict((nom, path_total_pressure(df, ids))
                  for nom, ids in paths.items())
    critique = max(totaux.values()) if totaux else 0.0
    return dict((nom, (p, (critique - p) / critique if critique else 0.0))
                for nom, p in totaux.items())
