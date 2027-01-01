"""kij -- d'ou vient un parametre d'interaction binaire, et ce qu'on fait quand
il n'existe pas.

LE DEFAUT QUE CE MODULE CORRIGE
-------------------------------
`peng_robinson.mixture_ab` lisait les kij ainsi :

    k = kij.get((ni, nj), kij.get((nj, ni), 0.0))

Un couple absent valait donc **zero, en silence** -- ce que l'invariant n.2 du
depot interdit. Mais le vrai defaut etait plus concret que cela.

Le depot PORTE une table de kij publies (`src/kij_peng_robinson.py`, 16 corps
du gaz naturel, sources GPSA / DECHEMA / Nishiumi / Coutinho). Elle nomme les
corps `C1, C2, C3, nC4`. Le backend Peng-Robinson, lui, les nomme `CH4, C2H6,
C3H8, n-Butane`. **L'intersection des deux nomenclatures compte DEUX corps sur
douze** (CO2 et N2) : `kij(C1, C2) = 0,0026` existait, publie, et etait
inatteignable depuis le backend. Tous les couples hydrocarbures valaient zero
non pas faute de valeur, mais faute de NOM.

Le tableau `SYNONYMES` ci-dessous fait le pont. Effet mesure sur un gaz naturel
type (85 % CH4, 70 bar, 300 K) : 15 des 66 couples deviennent atteignables, et
la masse volumique se deplace de **-0,385 %** (Z : +0,387 %). Petit, mais
systematique -- et surtout, ce n'etait pas un choix.

LA VOIE PREDICTIVE, ET CE QU'ELLE COUVRE VRAIMENT
--------------------------------------------------
Quand aucun kij n'est publie pour un couple, la litterature offre une voie
PREDICTIVE par contribution de groupes -- PPR78 (Jaubert & Mutelet, 2004),
PSRK (Holderbaum & Gmehling, 1991), UNIFAC. `predictive_route()` dit, couple
par couple, si cette voie est OUVERTE : elle interroge les decompositions en
groupes que la bibliotheque `thermo` embarque (jeu DDBST, 30 034 corps).

⚠️ ETAT MESURE, ET IL EST DECEVANT : sur les douze corps du backend, le jeu
DDBST embarque ne decompose que **quatre** corps -- C2H6, C3H8, n-Butane et
H2O. Les gaz legers en sont absents, **methane compris**, c'est-a-dire le
constituant principal du gaz naturel. La methode PSRK publiee leur attribue
pourtant des groupes principaux dedies ; ils ne sont simplement pas dans le
fichier d'affectation livre.

MISE A JOUR DU 01/12/2026 : Holderbaum & Gmehling 1991 (PSRK) et Gmehling et
al. 2019 sont desormais DETENUS (registre), mais PSRK n'est PAS code ici.
PPR78 (Jaubert & Mutelet 2004, detenu) est disponible par :func:`ppr78`,
delegue a ``thermo`` : il couvre CH4, C2H6, C3H8 et n-Butane (les six groupes
de 2004, methane compris par son groupe CH4 dedie). Les autres corps restent
sans voie predictive en l'etat ; ``matrix(policy='ppr78', T=...)`` prend la
table publiee d'abord, PPR78 ensuite, et leve sinon.

AUCUNE VALEUR N'EST INVENTEE ICI
---------------------------------
Ce module ne cree aucun kij. Il route vers ceux que le depot porte deja, dit
d'ou ils viennent, et refuse nommement quand il n'y en a pas.
"""

import itertools


class MissingKijError(KeyError):
    """Aucun kij publie pour ce couple, et la voie predictive ne le couvre pas.

    Sous-classe de `KeyError` pour rester rattrapable par un appelant existant,
    mais elle NOMME le couple et les deux voies possibles. Le message est
    destine a l'ingenieur : il doit pouvoir decider, pas deviner.
    """


#: Pont entre la nomenclature du backend (`FluidPort/peng_robinson.COMPONENTS`)
#: et celle de la table publiee (`kij_peng_robinson.COMPONENTS`).
#: C'est ce tableau qui manquait : sans lui, deux corps sur douze seulement
#: etaient atteignables.
SYNONYMES = {
    'CH4': 'C1',
    'C2H6': 'C2',
    'C3H8': 'C3',
    'n-Butane': 'nC4',
    'CO2': 'CO2',
    'N2': 'N2',
    # Corps de la table publiee qui n'ont pas d'equivalent dans le backend :
    # iC4, iC5, nC5, C6 a C12. Ils restent accessibles sous leur propre nom.
}

#: Noms usuels, pour interroger `thermo`/`chemicals` sur la voie predictive.
NOMS_USUELS = {
    'CH4': 'methane', 'C2H6': 'ethane', 'C3H8': 'propane',
    'n-Butane': 'n-butane', 'CO2': 'carbon dioxide', 'N2': 'nitrogen',
    'H2O': 'water', 'NH3': 'ammonia', 'H2': 'hydrogen', 'Ar': 'argon',
    'O2': 'oxygen', 'CO': 'carbon monoxide',
}

#: Politiques de `matrix()` et de `mixture_ab()`.
POLITIQUES = ('strict', 'zero', 'ppr78')


def _nom_table(espece):
    """Nom du corps dans la table publiee, ou le nom recu tel quel."""
    return SYNONYMES.get(espece, espece)


def _table():
    from kij_peng_robinson import kij_pairs
    return kij_pairs


def resolve(espece_i, espece_j):
    """kij publie du couple, et son origine.

    Rend `(valeur, origine)` ou `origine` vaut :

    * ``'identique'`` -- meme corps, kii = 0 par construction ;
    * ``'publie'``    -- lu dans `kij_peng_robinson.kij_pairs`.

    Leve `MissingKijError` sinon, en nommant le couple et les deux voies.
    """
    if espece_i == espece_j:
        return 0.0, 'identique'
    a, b = _nom_table(espece_i), _nom_table(espece_j)
    table = _table()
    if (a, b) in table:
        return table[(a, b)], 'publie'
    if (b, a) in table:
        return table[(b, a)], 'publie'

    predictif = predictive_route(espece_i, espece_j)
    raise MissingKijError(
        "kij absent pour le couple (%s, %s). Aucune valeur n'est prise par "
        "defaut : un kij nul est une HYPOTHESE (melange ideal au sens de van "
        "der Waals), pas une absence de donnee. Deux voies : (1) acquerir une "
        "valeur publiee et l'ajouter a kij_peng_robinson.kij_pairs avec sa "
        "source ; (2) la voie predictive par contribution de groupes -- %s. "
        "Pour assumer explicitement le kij nul, passer policy='zero'."
        % (espece_i, espece_j, predictif['message']))


def predictive_route(espece_i, espece_j):
    """La voie predictive par contribution de groupes est-elle ouverte ?

    Interroge les decompositions en groupes du jeu DDBST embarque par `thermo`
    (invariant n.6 : deleguer plutot que reimplementer). Rend un dictionnaire
    ``{disponible, groupes, manquants, message}``.

    ⚠️ Ne CALCULE aucun kij : cette fonction dit si la route PSRK existe,
    elle ne la parcourt pas (PSRK non code). Le calcul PPR78 est dans
    :func:`ppr78`.
    """
    groupes, manquants = {}, []
    for espece in (espece_i, espece_j):
        decomposition = groupes_psrk(espece)
        if decomposition is None:
            manquants.append(espece)
        else:
            groupes[espece] = decomposition

    if manquants:
        message = ("elle est FERMEE ici : le jeu DDBST embarque par `thermo` "
                   "ne decompose pas %s en groupes. Les gaz legers en sont "
                   "absents, methane compris. Aucune source PSRK/PPR78 n'etant "
                   "detenue, rien ne peut etre ajoute de memoire"
                   % ', '.join(manquants))
    else:
        message = ("elle est OUVERTE : %s se decomposent en groupes DDBST "
                   "(%s). PSRK : sources detenues (Holderbaum & Gmehling "
                   "1991, Gmehling 2019) mais methode non codee. PPR78 : "
                   "voir kij.ppr78 (Jaubert & Mutelet 2004)"
                   % (' et '.join(groupes), groupes))
    return dict(disponible=not manquants, groupes=groupes,
                manquants=manquants, message=message)


def groupes_psrk(espece):
    """Decomposition en groupes PSRK (jeu DDBST de `thermo`), ou ``None``.

    La cle du jeu DDBST est une **cle InChI**, pas un numero CAS -- piege qui
    fait rendre ``None`` a toute recherche par CAS.
    """
    try:
        import chemicals
        import thermo.unifac as unifac
    except Exception:
        return None
    if not getattr(unifac, 'DDBST_PSRK_assignments', None):
        try:
            unifac.load_group_assignments_DDBST()
        except Exception:
            return None
    nom = NOMS_USUELS.get(espece, espece)
    try:
        cle = chemicals.search_chemical(nom).InChI_key
    except Exception:
        return None
    return unifac.DDBST_PSRK_assignments.get(cle)


#: Decomposition des corps du noyau Peng-Robinson dans les SIX groupes de
#: PPR78 (Jaubert & Mutelet 2004, Table 1 p. 288 : CH3, CH2, CH, C, CH4,
#: C2H6). Les autres corps (N2, CO2, H2O, H2...) ont des groupes publies dans
#: des articles PPR78 POSTERIEURS, non detenus : ils restent refuses.
PPR78_GROUPES_2004 = {
    'CH4': {'CH4': 1},
    'C2H6': {'C2H6': 1},
    'C3H8': {'CH3': 2, 'CH2': 1},
    'n-Butane': {'CH3': 2, 'CH2': 2},
}


def ppr78(espece_i, espece_j, T):
    """kij(T) predictif PPR78 entre deux corps du noyau Peng-Robinson.

    Calcul DELEGUE a ``thermo.group_contribution.ppr78.PPR78_kij`` (version
    'original' : groupes et A_kl / B_kl de Jaubert & Mutelet 2004, Table 1),
    avec les Tc, Pc, omega du noyau (Poling, Annexe A -- la source des
    constantes de l'article, p. 289). Leve `MissingKijError` pour un corps hors
    des six groupes de 2004.

    VALIDATION (test/ThermodynamicCycles/test_kij_ppr78.py, 2026-12-01) :
    exemple de l'annexe de Jaubert & Mutelet 2004 (p. 302, propane / n-butane,
    303,15 K) : k12 = 0,0028 retrouve ; matrice A_kl / B_kl de ``thermo``
    identique a la Table 1 (p. 288) pour 14 couples sur 15 -- B(CH3, C2H6)
    -29,51 contre -29,5 imprime (0,03 %, ecart documente).
    """
    from ThermodynamicCycles.FluidPort import peng_robinson as pr
    from thermo.group_contribution.ppr78 import PPR78_kij
    noms = []
    for e in (espece_i, espece_j):
        try:
            nom = pr._resolve(e)
        except KeyError:
            nom = e
        if nom not in PPR78_GROUPES_2004:
            raise MissingKijError(
                "PPR78 : %r hors des six groupes de Jaubert & Mutelet 2004 "
                "(CH3, CH2, CH, C, CH4, C2H6) ; ses groupes sont dans des "
                "articles PPR78 posterieurs, non detenus" % (e,))
        noms.append(nom)
    ci, cj = (pr.COMPONENTS[n] for n in noms)
    return float(PPR78_kij(T, PPR78_GROUPES_2004[noms[0]], PPR78_GROUPES_2004[noms[1]],
                           ci['Tc'], ci['Pc'], ci['w'], cj['Tc'], cj['Pc'], cj['w'],
                           version='original'))


def matrix(especes, policy='strict', T=None):
    """Table des kij d'un melange, prete pour `mixture_ab`.

    ``policy='strict'`` (defaut) leve `MissingKijError` au premier couple sans
    valeur. ``policy='zero'`` prend 0 pour les couples absents -- une hypothese
    ASSUMEE, et les couples concernes sont rendus.

    Rend ``(kij, defauts)`` ou `defauts` est la liste des couples pris a zero.
    """
    if policy not in POLITIQUES:
        raise ValueError("policy inconnue %r ; attendu %s"
                         % (policy, ' | '.join(POLITIQUES)))
    if policy == 'ppr78' and T is None:
        raise ValueError("policy='ppr78' : la temperature T (K) est requise, "
                         "le kij PPR78 depend de T")
    kij, defauts = {}, []
    for i, j in itertools.combinations(sorted(especes), 2):
        try:
            valeur, _ = resolve(i, j)
        except MissingKijError:
            if policy == 'strict':
                raise
            if policy == 'ppr78':
                kij[(i, j)] = ppr78(i, j, T)        # leve si hors 2004
                continue
            defauts.append((i, j))
            continue
        kij[(i, j)] = valeur
    return kij, defauts


def couples_publies(especes):
    """Couples de `especes` pour lesquels un kij publie existe."""
    trouves = []
    for i, j in itertools.combinations(sorted(especes), 2):
        try:
            valeur, origine = resolve(i, j)
        except MissingKijError:
            continue
        if origine == 'publie':
            trouves.append((i, j, valeur))
    return trouves
