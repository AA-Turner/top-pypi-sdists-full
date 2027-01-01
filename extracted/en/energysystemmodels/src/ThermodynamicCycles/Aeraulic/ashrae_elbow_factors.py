"""Tables satellites des coudes rectangulaires ASHRAE (story 80-4).

Donnee : `ashrae_elbow_factors.json`, transcrite de l'ASHRAE
Handbook-Fundamentals **2001 (SI)**, ch.34 << Duct Design >>, p.34.54.

POURQUOI UN FICHIER A PART DU CATALOGUE
----------------------------------------
Le chapitre 34 imprime, SOUS la table de `Cp` de `CR3-1` et de `CR3-3`,
trois petites tables qui n'ont PAS de code de fitting : *Angle Factor K*,
*Curve Ratio CR* et *Throat Radius/Width Ratio*. Ce ne sont pas des
singularites -- ce sont des accessoires du fitting au-dessus d'elles.

Le catalogue `ashrae_fittings.json` (story 80-3) n'indexe que des blocs
portant un code. Ces tables y auraient ete rattachees de travers ou
perdues : elles vivent donc dans leur propre fichier, cite a la meme page.

🔴 DEUX NATURES A NE PAS CONFONDRE
-----------------------------------
C'est le piege principal de ces pages, et il ne leve aucune erreur :

  *Angle Factor K*      MULTIPLIE le coefficient  ->  Co = K(theta) . Cp
  *Curve Ratio CR*      CONVERTIT une geometrie   ->  ne multiplie RIEN
  *Throat Radius/Width* CONVERTIT une geometrie   ->  ne multiplie RIEN

Employer `CR` comme un facteur sur un coude a r/W = 0.55 rendrait
`0.218 . Cp` au lieu de `K . Cp` -- un `Co` faux d'un facteur 2 a 5, sans
le moindre signal. `geometry_ratio()` REFUSE donc de servir une table de
role `multiplier`, et `angle_factor()` refuse une table de role `geometry`.

CE QUE LE FACTEUR K CHANGE, MESURE
-----------------------------------
Un accesseur qui ignore K rend le `Cp` brut. Sur `CR3-1` a 45 degres,
K = 0.60 : le coefficient servi serait 0.21 au lieu de 0.126, soit **+67 %**
sur la perte de charge du coude, sans erreur ni avertissement.
"""

import io
import json
import os


_FACTEURS = None

_CHEMIN = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       'ashrae_elbow_factors.json')


class UnknownFactorTableError(KeyError):
    """Aucune table satellite pour ce couple (code, nom de table).

    Seuls `CR3-1` et `CR3-3` en portent dans l'edition 2001. Une absence
    n'autorise a inventer aucune valeur.
    """


def _charger():
    global _FACTEURS
    if _FACTEURS is None:
        with io.open(_CHEMIN, encoding='utf-8') as flux:
            _FACTEURS = json.load(flux)
    return _FACTEURS


def source_info():
    """Metadonnees de la source : edition, chapitre, page, motif du fichier."""
    return dict(_charger()['_source'])


def list_tables(code):
    """Noms des tables satellites d'un fitting, ou liste vide s'il n'en a pas."""
    return sorted((_charger()['factors'].get(code) or {}))


def get_table(code, name):
    """Table satellite brute, y compris son role et sa page."""
    tables = _charger()['factors'].get(code)
    if not tables or name not in tables:
        raise UnknownFactorTableError(
            "aucune table %r pour le fitting %r dans l'edition 2001 ch.34 "
            "p.34.54. Tables disponibles : %s. Ne pas inventer de valeur."
            % (name, code, list_tables(code)))
    return tables[name]


def _interpole(table, x):
    """Interpolation lineaire PAR VALEUR d'axe, bornee aux extremites.

    Rend (valeur, clamped). Meme regle que le catalogue : hors bornes on
    borne et on le SIGNALE, on n'extrapole jamais.
    """
    xs = [float(v) for v in table['x']]
    ys = [float(v) for v in table['k']]
    if x <= xs[0]:
        return ys[0], (x < xs[0])
    if x >= xs[-1]:
        return ys[-1], (x > xs[-1])
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i]), False
    return ys[-1], True


def angle_factor(code, theta_deg):
    """Facteur d'angle K d'un coude rectangulaire a rayon lisse.

    `Co = K(theta) . Cp(r/W, H/W)`. K vaut 1.00 a 90 degres -- l'angle de
    reference des tables de `Cp` -- et 0.00 a 0 degre : un coude d'angle
    nul ne perd rien.

    Rend un dictionnaire : `value`, `clamped`, `code`, `table`, `page`.
    Leve `ValueError` si la table demandee n'est pas un multiplicateur.

    *ASHRAE Handbook-Fundamentals, 2001 (SI), ch.34, p.34.54, table
    << Angle Factor K >>.*
    """
    table = get_table(code, 'angle_factor_K')
    if table.get('role') != 'multiplier':
        raise ValueError(
            "la table 'angle_factor_K' de %r porte le role %r : elle ne se "
            "multiplie pas au Cp." % (code, table.get('role')))
    valeur, borne = _interpole(table, float(theta_deg))
    return {'value': valeur, 'clamped': borne, 'code': code,
            'table': 'angle_factor_K', 'page': table.get('page')}


def geometry_ratio(code, name, r_over_W):
    """Grandeur geometrique derivee de r/W (Curve Ratio, Throat Radius).

    ⚠️ CE N'EST PAS UN FACTEUR MULTIPLICATIF. Ces tables convertissent une
    geometrie en une autre ; les appliquer au `Cp` fausserait le coefficient
    d'un facteur 2 a 5. La fonction REFUSE de servir une table de role
    `multiplier`, pour que la confusion leve au lieu de passer.

    *ASHRAE Handbook-Fundamentals, 2001 (SI), ch.34, p.34.54.*
    """
    table = get_table(code, name)
    if table.get('role') != 'geometry':
        raise ValueError(
            "la table %r de %r porte le role %r : ce n'est pas une "
            "conversion geometrique. Employer angle_factor() pour un "
            "multiplicateur." % (name, code, table.get('role')))
    valeur, borne = _interpole(table, float(r_over_W))
    return {'value': valeur, 'clamped': borne, 'code': code,
            'table': name, 'page': table.get('page')}


def has_angle_factor(code):
    """Vrai si ce fitting porte une table d'angle (donc si Co = K . Cp)."""
    tables = _charger()['factors'].get(code) or {}
    return 'angle_factor_K' in tables
