# -*- coding: utf-8 -*-
"""Melanges et solutions geres par CoolProp, exposes sous une forme choisissable.

POURQUOI (2026-09-24)
---------------------
L'IHM ne proposait que des corps purs : impossible de simuler un circuit d'eau
glacee en eau glycolee, alors que CoolProp sait calculer ses proprietes
(backend INCOMP). Ce module fait le lien, sans rien reimplementer
(invariant n.6) : la liste des fluides, le type de fraction (massique /
volumique) et la PLAGE DE CONCENTRATION admise viennent tous de CoolProp.

Trois familles :
  * solutions aqueuses INCOMP (eau glycolee MEG / MPG, saumures, LiBr...) :
    elles EXIGENT une concentration -> `INCOMP::MEG[0.30]` ;
  * liquides purs INCOMP (fluides caloporteurs : huiles, DowJ, AS10...) ;
  * melanges predefinis HEOS (`R410A.mix`, gaz naturels...).

Ce que CoolProp NE fournit PAS pour les solutions INCOMP : la pression de
vapeur. Le solveur de reseau le dit (cavitation << non verifiee >>) au lieu de
l'estimer.
"""

from functools import lru_cache

#: Libelles des solutions dont l'identite est certaine. Ce ne sont que des
#: NOMS (aucune valeur physique) ; les autres codes sont affiches tels que
#: CoolProp les nomme, plutot qu'avec un libelle devine.
SOLUTION_LABELS = {
    'MEG': 'eau glycolée (éthylène glycol)',
    'MPG': 'eau glycolée (propylène glycol)',
    'MEA': 'eau + éthanol',
    'MMA': 'eau + méthanol',
    'MGL': 'eau + glycérol',
    'MAM': 'eau + ammoniac',
    'MNA': 'saumure (chlorure de sodium)',
    'MCA': 'saumure (chlorure de calcium)',
    'MKA': 'eau + acétate de potassium',
    'MKF': 'eau + formiate de potassium',
    'LiBr': 'eau + bromure de lithium',
}

#: Separateur entre le code CoolProp et son libelle dans un choix d'IHM.
SEPARATOR = ' — '
INCOMP_PREFIX = 'INCOMP::'


def _cp():
    import CoolProp.CoolProp as CP
    return CP


@lru_cache(maxsize=None)
def incompressible_solutions():
    """Codes CoolProp des solutions aqueuses (concentration requise).

    Exclus : les fluides d'exemple de CoolProp (`Example*`) et les coulis de
    glace (`Ice*`), dont la << concentration >> est une TEMPERATURE (plage
    240-265 K relevee), pas une fraction -- les proposer derouterait."""
    codes = _cp().get_global_param_string('incompressible_list_solution').split(',')
    return tuple(c for c in codes if c and not c.startswith(('Example', 'Ice')))


@lru_cache(maxsize=None)
def incompressible_pure():
    """Codes CoolProp des liquides purs incompressibles (caloporteurs), sans
    les fluides d'exemple de la bibliotheque."""
    codes = _cp().get_global_param_string('incompressible_list_pure').split(',')
    return tuple(c for c in codes if c and not c.startswith('Example'))


@lru_cache(maxsize=None)
def predefined_mixtures():
    """Melanges predefinis HEOS (`*.mix`), sans les doublons en MAJUSCULES."""
    names = _cp().get_global_param_string('predefined_mixtures').split(',')
    return tuple(sorted({n for n in names if n.endswith('.mix')}, key=str.lower))


@lru_cache(maxsize=None)
def fraction_kind(code):
    """'massique' | 'volumique' | 'molaire' : la base de la concentration
    attendue par CoolProp pour la solution `code`."""
    state = _cp().AbstractState('INCOMP', code)
    if state.using_mass_fractions():
        return 'massique'
    if state.using_volu_fractions():
        return 'volumique'
    return 'molaire'


def solution_choice(code):
    """Libelle d'IHM d'une solution : `INCOMP::MEG — eau glycolée (...) [% massique]`."""
    label = SOLUTION_LABELS.get(code, code)
    return '%s%s%s%s[%% %s]' % (INCOMP_PREFIX, code, SEPARATOR, label + ' ', fraction_kind(code))


def mixture_choices():
    """Choix a ajouter a la liste des fluides d'une source.

    Ordre : eau glycolee d'abord (le cas des circuits d'eau glacee), puis les
    autres solutions, les liquides caloporteurs, les melanges predefinis."""
    solutions = list(incompressible_solutions())
    first = [c for c in ('MEG', 'MPG') if c in solutions]
    rest = [c for c in solutions if c not in first]
    out = [solution_choice(c) for c in first + rest]
    out += [INCOMP_PREFIX + c for c in incompressible_pure()]
    out += list(predefined_mixtures())
    return out


def choice_code(choice):
    """Nom CoolProp contenu dans un choix d'IHM (le libelle est retire)."""
    return str(choice or '').split(SEPARATOR, 1)[0].strip()


def is_solution(choice):
    code = choice_code(choice)
    return (code.upper().startswith(INCOMP_PREFIX.upper())
            and '[' not in code
            and code[len(INCOMP_PREFIX):] in incompressible_solutions())


def resolve_fluid(choice, concentration_pct=None):
    """Nom de fluide CoolProp a partir d'un choix d'IHM et d'une concentration.

    Corps pur, liquide pur INCOMP, melange predefini : rendus tels quels
    (libelle retire). Solution INCOMP : `INCOMP::MEG[0.3]` pour 30 %. Une
    solution SANS concentration leve une erreur : l'eau glycolee a 0 % n'est
    pas un defaut raisonnable, c'est de l'eau. La plage admise n'est pas
    recopiee ici : CoolProp la verifie au premier calcul et son message la
    donne (<< Your composition 0.9 is not between 0 and 0.6 >>).
    """
    code = choice_code(choice)
    if not is_solution(code):
        return code
    if concentration_pct is None or str(concentration_pct).strip() == '':
        raise ValueError("%s est une solution : sa concentration (%% %s) est requise"
                         % (code, fraction_kind(code[len(INCOMP_PREFIX):])))
    x = float(concentration_pct) / 100.0
    if not 0.0 <= x < 1.0:
        raise ValueError("concentration de %s hors de [0 ; 100[ %% : %r"
                         % (code, concentration_pct))
    return '%s[%s]' % (code, repr(round(x, 6)))
