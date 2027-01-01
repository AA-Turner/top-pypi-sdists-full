"""Accesseur du catalogue de singularites aerauliques ASHRAE (story 80-3).

Donnee : `ashrae_fittings.json`, extrait du ch.34 << Duct Design >>, section
<< Fitting Loss Coefficients >>, de l'ASHRAE Handbook-Fundamentals **2001**,
p.34.29 a 34.68.

POURQUOI L'EDITION 2001
-----------------------
L'edition 2021 SI -- reference methodologique de l'Epic 80 -- NE PUBLIE PLUS
ces tables : son ch.21 renvoie a l'*ASHRAE Duct Fitting Database*, produit
distinct non detenu. La 2001 est la derniere edition detenue qui les imprime.

⚠️ CE CATALOGUE EST UN EXTRAIT, PAS LA BASE COMPLETE. L'en-tete de la page
34.29 le dit lui-meme, et c'est une lecture VISUELLE de la page rendue :

    << Fittings to support Examples 8 and 9 and some of the more common
       fittings are reprinted here. For the complete fitting database see
       the Duct Fitting Database (ASHRAE 1994). >>

Deux consequences, toutes deux a connaitre avant d'employer ce catalogue :

  1. il ne couvre PAS l'ensemble des singularites du metier -- il soutient
     les Examples 8 et 9 du chapitre, plus quelques raccords courants ;
  2. la base complete a laquelle la 2001 renvoie est datee **1994**, et non
     2016 comme le porte la cle `ashrae_dfdb_2016` du registre. Les deux
     millesimes existent probablement (la 2021 renvoyant a une edition plus
     recente), mais RIEN dans l'exemplaire 2001 ne mentionne 2016.

FIABILITE : UN BLOC DOUTEUX NE SERT JAMAIS DE VALEUR
-----------------------------------------------------
L'extraction automatique NE FAIT PAS FOI. Dix blocs sur 86 sont marques
`reliable = False` apres diagnostic un par un -- axes confondus, tableaux
agreges, valeurs dupliquees entre deux codes. `coefficient()` REFUSE de les
servir en levant `UnreliableFittingError`.

C'est le garde-fou n.1 de la story : la recopie de tables est son risque
principal, et une valeur fausse est INVISIBLE en aval. Mieux vaut une erreur
explicite qu'un coefficient plausible et faux.

BORNAGE, JAMAIS EXTRAPOLATION
------------------------------
Hors des bornes d'un axe, la valeur est **bornee a l'extremite** et le
signalement remonte dans le resultat (`clamped`). Elle n'est JAMAIS
extrapolee : les tables du chapitre ne sont pas des correlations, et
prolonger une tendance au-dela du domaine publie fabriquerait un chiffre que
la source n'a jamais ecrit.

INTERPOLATION PAR VALEUR D'AXE
-------------------------------
L'interpolation se fait sur la VALEUR de l'axe (diametre, rapport de
surfaces, rapport de debits), jamais sur le RANG de la colonne. Les axes du
chapitre ne sont pas regulierement espaces -- `D` va de 75 a 250 mm par pas
inegaux -- et interpoler par rang donnerait un resultat plausible et faux.

TABLES A DEUX ENTREES : ADRESSAGE PAR NOM D'AXE (ajout de la story 80-4)
------------------------------------------------------------------------
80-3 livrait les `table2d` dans la DONNEE mais laissait `coefficient()` lever
`NotImplementedError` dessus, au motif que la semantique des axes varie d'une
famille a l'autre. 80-4 leve la restriction POUR LES TABLES A DEUX AXES
NOMMES uniquement, et de la seule facon qui ne puisse pas se tromper en
silence : l'appelant doit fournir ses deux axes PAR LEUR NOM.

    coefficient('CR3-1', r_over_W=1.0, H_over_W=1.0)   ->  0.21

Un appel qui omet un axe, ou qui en nomme un qui n'existe pas, leve une
`TypeError` qui ENUMERE les noms attendus. Il n'y a donc aucun ordre
implicite a deviner -- ce qui repond au piege identifie sur les entetes du
chapitre, dont l'ORDRE D'IMPRESSION n'est pas constant : `CR3-1` imprime
<< H/W >> puis << r/W >>, `CR3-3` imprime << r /W >> puis << H/W >>, et dans
les DEUX cas les lignes sont des r/W. Verifie sur les deux blocs.

Les jonctions a TROIS entrees (As/Ac + Ab/Ac + Qb/Qc) restent hors service :
elles relevent de 80-5.

Convention Python : ce module ne branche AUCUN composant. Il livre une
donnee et son accesseur ; le branchement est l'objet de 80-4, 80-5 et 80-7.
"""

import io
import json
import os


_CATALOGUE = None

_CHEMIN = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       'ashrae_fittings.json')


class UnknownFittingError(KeyError):
    """Code de singularite absent du catalogue.

    ⚠️ L'absence n'est PAS un signal que la singularite n'existe pas : ce
    catalogue est un EXTRAIT du chapitre 34, lui-meme un extrait de la Duct
    Fitting Database. Un code cite ailleurs et absent d'ici doit etre
    marque << non detenu >>, jamais invente.
    """


# Valeur SENTINELLE du chapitre 34 : elle signifie << ferme, resistance
# infinie >>, pas un coefficient de 99999. Story 80-7.
_SENTINELLE_FERMEE = 99999.0


class ClosedFittingError(ValueError):
    """La singularite est FERMEE : aucun debit, resistance infinie.

    Ajout de la story 80-7. Le chapitre 34 imprime la valeur 99999 dans ses
    tables de registres pour marquer la fermeture complete. Ce N'EST PAS un
    coefficient : l'ingerer comme tel produit `dp = 99999 . pv`, un nombre
    d'apparence normale et vide de sens.

    Deux blocs la portent, et le second n'etait pas attendu :

      * `CR9-1` (papillon rectangulaire) a theta = 90 deg, sur ses 4 lignes ;
      * `CD9-1` (papillon rond) a `D/Do = 1.0`, a theta = 85 ET 90 deg.

    `CD9-1` reste fini a 90 degres tant que `D/Do < 1` -- le papillon est
    plus petit que le conduit, il subsiste une couronne de fuite, d'ou 1.04
    a `D/Do = 0.5` et 15.00 a 0.8. Quand le papillon fait la largeur du
    conduit, la fermeture est etanche et la sentinelle apparait.

    🔴 L'INTERPOLATION AGGRAVE LE PROBLEME. Entre `D/Do = 0.9` (100.0) et
    `1.0` (99999) a theta = 90 deg, une requete a 0.95 rendrait environ
    50 000 : une valeur qu'aucune table n'a publiee et qui ne signifie rien.
    Une maille dont UNE borne est la sentinelle n'est donc pas interpolable.
    """


class OutOfTableError(ValueError):
    """Requete hors du domaine REELLEMENT tabule, sur un axe non bornable.

    Ajout de la story 80-5. Deux regles de bornage coexistent dans le
    chapitre 34, et elles sont OPPOSEES -- chacune justifiee par la forme de
    sa table, pas par une preference :

      * axes GEOMETRIQUES (D, r/D, H/W, Ab/Ac...) : la table est
        asymptotique, borner a l'extremite est defendable. `CD3-1` plafonne
        a 0.11 des 200 mm ; rendre 0.11 a 400 mm est plausible et signale.

      * axes de RAPPORT DE DEBIT (Qb/Qc, Qs/Qc) : la table est HYPERBOLIQUE
        pres de zero. `SD5-1 / Cb` vaut 0.38 a Qb/Qc = 0.9 et **73.59** a
        0.1. Borner y produirait une erreur d'un ORDRE DE GRANDEUR. Hors
        domaine, on refuse.

    Le meme refus s'applique aux TROUS de fin de ligne. Les tables de
    jonction sont triangulaires : elles s'arretent quand le rapport de debit
    depasse largement le rapport de sections (vitesse de voie irrealiste).
    `SD5-1 / Cb` a `Ab/Ac = 0.1` n'est tabule qu'a Qb/Qc = 0.1, 0.2, 0.3 --
    les six colonnes suivantes sont VIDES. Une requete a 0.7 n'est pas
    interpolable : la servir bornee a 0.48 serait une valeur inventee.
    """


class UnreliableFittingError(ValueError):
    """Le bloc existe mais son extraction est jugee NON FIABLE.

    Sous-classe de ValueError pour rester rattrapable, mais nomme la cause.
    Le motif precis du doute est porte par `unreliable_reason` et repris
    dans le message.
    """


def _charger():
    global _CATALOGUE
    if _CATALOGUE is None:
        with io.open(_CHEMIN, encoding='utf-8') as flux:
            _CATALOGUE = json.load(flux)
    return _CATALOGUE


def source_info():
    """Metadonnees de la source : edition, chapitre, pages, avertissements."""
    return dict(_charger()['_source'])


def extraction_info():
    """Metadonnees de l'extraction, dont le decompte de fiabilite."""
    return dict(_charger()['_extraction'])


def list_codes(reliable_only=False):
    """Codes ASHRAE du catalogue, tries.

    `reliable_only=True` ecarte les blocs dont l'extraction est douteuse.
    """
    fittings = _charger()['fittings']
    codes = sorted(fittings)
    if reliable_only:
        codes = [c for c in codes if fittings[c].get('reliable')]
    return codes


def get_fitting(code):
    """Bloc complet d'une singularite, y compris ses metadonnees.

    Leve `UnknownFittingError` si le code est absent. Ne leve PAS sur un
    bloc non fiable -- on doit pouvoir l'inspecter et lire son motif ; c'est
    `coefficient()` qui refuse de le servir.
    """
    fittings = _charger()['fittings']
    try:
        return fittings[code]
    except KeyError:
        raise UnknownFittingError(
            "code %r absent du catalogue ASHRAE 2001 ch.34. ATTENTION : ce "
            "catalogue est un EXTRAIT (il soutient les Examples 8 et 9 du "
            "chapitre) -- une absence ne prouve pas que la singularite "
            "n'existe pas. Ne pas inventer sa valeur." % (code,)) from None


def citation(code):
    """Citation formelle d'une singularite : ouvrage, chapitre, table, page."""
    f = get_fitting(code)
    from ThermodynamicCycles.References import cite
    return cite(f['source'], chapter=f.get('chapter', ''),
                table=code, page=f.get('page', ''))


def is_reliable(code):
    """Vrai si l'extraction de ce bloc a passe les controles structurels."""
    return bool(get_fitting(code).get('reliable'))


def unreliable_reason(code):
    """Motif du doute, ou None si le bloc est fiable."""
    return get_fitting(code).get('unreliable_reason')


def _exiger_fiable(code, f):
    if not f.get('reliable'):
        raise UnreliableFittingError(
            "le bloc %r existe mais son extraction est NON FIABLE : %s. "
            "Aucune valeur n'en est servie : une valeur fausse serait "
            "invisible en aval. Relire la table dans le PDF (%s, p.%s) avant "
            "tout emploi."
            % (code, f.get('unreliable_reason', 'motif non renseigne'),
               f.get('source'), f.get('page')))


def _interpole_1d(x_axe, valeurs, x, allow_clamp=True, axis_name=None,
                  code=None):
    """Interpolation lineaire PAR VALEUR d'axe.

    Rend (valeur, clamped). Les axes du chapitre ne sont pas regulierement
    espaces : interpoler par rang de colonne donnerait un resultat plausible
    et faux.

    `allow_clamp=False` (axes de rapport de debit, ajout de la story 80-5) :
    hors du domaine REELLEMENT tabule -- trous de fin de ligne compris,
    puisque le filtrage des cellules vides raccourcit l'axe effectif -- la
    fonction leve `OutOfTableError` au lieu de borner. Motif chiffre dans la
    docstring de cette exception.
    """
    paires = [(float(a), v) for a, v in zip(x_axe, valeurs) if v is not None]
    if not paires:
        raise UnreliableFittingError("table sans aucune valeur exploitable")
    paires.sort(key=lambda p: p[0])
    xs = [p[0] for p in paires]
    ys = [float(p[1]) for p in paires]

    if x < xs[0] or x > xs[-1]:
        if not allow_clamp:
            raise OutOfTableError(
                "%s : %s = %g est hors du domaine tabule [%g ; %g]. Cet axe "
                "est un rapport de DEBIT : la table y est hyperbolique pres "
                "de zero, une valeur bornee serait fausse d'un ordre de "
                "grandeur. Aucune valeur n'est servie. Les colonnes "
                "manquantes d'une table de jonction sont des TROUS de fin de "
                "ligne, pas un domaine implicite."
                % (code or 'table', axis_name or 'axe', x, xs[0], xs[-1]))
        return (ys[0] if x < xs[0] else ys[-1]), True

    # Un NOEUD TABULE se rend tel quel, jamais par une interpolation de poids
    # 0 ou 1. Sinon `ys[i] + 1.0*(ys[i+1] - ys[i])` reintroduit l'erreur du
    # flottant : mesure sur SD5-1, la cellule imprimee 0.38 ressortait a
    # 0.3799999999999999. Une valeur de table doit se comparer a l'EGALITE.
    for i in range(len(xs)):
        if xs[i] == x:
            _exiger_ouvert(ys[i], axis_name, x, code)
            return ys[i], False
    for i in range(len(xs) - 1):
        if xs[i] < x < xs[i + 1]:
            # Une maille dont UNE borne est la sentinelle n'est pas
            # interpolable : le resultat serait une fraction de l'infini.
            _exiger_ouvert(ys[i], axis_name, xs[i], code)
            _exiger_ouvert(ys[i + 1], axis_name, xs[i + 1], code)
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i]), False
    return ys[-1], True


def _exiger_ouvert(valeur, axis_name, x, code):
    """Refuse de servir la sentinelle de fermeture comme un coefficient."""
    if valeur == _SENTINELLE_FERMEE:
        raise ClosedFittingError(
            "%s : la table porte la valeur sentinelle %g a %s = %g. Elle "
            "signifie << FERME, resistance infinie >>, ce n'est PAS un "
            "coefficient de perte. La servir donnerait dp = %g . pv, un "
            "nombre d'apparence normale et vide de sens. Aucun debit ne "
            "passe : c'est un ETAT, pas une valeur."
            % (code or 'table', _SENTINELLE_FERMEE, axis_name or 'axe', x,
               _SENTINELLE_FERMEE))


def _encadrants(xs, x, allow_clamp=True, axis_name=None, code=None):
    """Indices et poids des deux points qui ENCADRENT x sur un axe trie.

    Rend `([(i, poids), ...], clamped)`. Un seul couple si x tombe sur un
    noeud tabule ou s'il est borne.

    🔴 POURQUOI CETTE FONCTION EXISTE (story 80-5). Une table de jonction est
    TRIANGULAIRE : ses lignes n'ont pas toutes la meme longueur. Interpoler
    d'abord TOUTES les lignes sur l'axe des colonnes -- ce que faisait la
    version de 80-4, ecrite pour des tables rectangulaires pleines -- fait
    echouer une requete parfaitement valide, parce qu'une ligne COURTE qui
    n'entre pas dans le resultat est evaluee quand meme.

    Exemple mesure : `SD5-1 / Cb` a (`Ab/Ac = 0.5`, `Qb/Qc = 0.5`) est un
    noeud tabule valant 0.38, mais la ligne `Ab/Ac = 0.1` s'arrete a 0.3.
    On ne traite donc QUE les lignes retenues.
    """
    if x < xs[0] or x > xs[-1]:
        if not allow_clamp:
            raise OutOfTableError(
                "%s : %s = %g est hors du domaine tabule [%g ; %g]. Cet axe "
                "est un rapport de DEBIT : borner y serait faux d'un ordre de "
                "grandeur. Aucune valeur n'est servie."
                % (code or 'table', axis_name or 'axe', x, xs[0], xs[-1]))
        return [(0 if x < xs[0] else len(xs) - 1, 1.0)], True

    for i in range(len(xs)):
        if xs[i] == x:
            return [(i, 1.0)], False
    for i in range(len(xs) - 1):
        if xs[i] < x < xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return [(i, 1.0 - t), (i + 1, t)], False
    return [(len(xs) - 1, 1.0)], True


def _est_axe_de_debit(nom):
    """Vrai si cet axe est un rapport de DEBIT (Qb/Qc, Qs/Qc, Qb1/Qc).

    La distinction se LIT dans le nom imprime par le chapitre : les rapports
    de debit y commencent tous par Q, aucun rapport de section ni aucune
    grandeur geometrique ne le fait. Elle n'est donc pas devinee.

    C'est elle qui decide de la politique de bornage -- cf. OutOfTableError.
    """
    return bool(nom) and _nom_axe(nom).upper().startswith('Q')


def _nom_axe(libelle):
    """Normalise un libelle d'axe imprime en identifiant Python.

    Le chapitre imprime ses axes tels quels : << D, mm >>, << r/W >>,
    << r /W >> (avec l'espace parasite de `CR3-3`), << H/W >>, << theta >>.
    La normalisation les ramene a un nom d'argument stable, de sorte que
    l'appelant nomme l'axe qu'il fournit au lieu d'en deviner la position.

        'D, mm'  -> 'D'        'r/W'  -> 'r_over_W'
        'r/D'    -> 'r_over_D'  'r /W' -> 'r_over_W'
        'H/W'    -> 'H_over_W'  'L/W'  -> 'L_over_W'
        'theta'  -> 'theta'
    """
    if libelle is None:
        return None
    nom = libelle.strip()
    for grec in (u'θ', u'Θ'):
        nom = nom.replace(grec, 'theta')
    if ',' in nom:                      # 'D, mm' -> 'D' : l'unite n'est pas un nom
        nom = nom.split(',')[0]
    nom = nom.replace(' ', '')          # 'r /W' de CR3-3
    nom = nom.replace('/', '_over_')
    return nom


def axis_names(code, quantity=None):
    """Noms d'axes normalises attendus par `coefficient()` pour ce fitting.

    Rend une liste vide pour une valeur constante. Permet a un appelant de
    decouvrir les axes plutot que de les supposer.
    """
    f = get_fitting(code)
    if f.get('form') == 'constant':
        return []
    table = _table_choisie(f, quantity)
    if table is None:
        return []
    if table.get('form') == 'table1d':
        return [_nom_axe(table.get('param'))]
    if table.get('form') == 'table2d':
        return [_nom_axe(table.get('row_param')),
                _nom_axe(table.get('col_param'))]
    if table.get('form') == 'junction':
        return [_nom_axe(table.get('outer_param')),
                _nom_axe(table.get('inner_param')),
                _nom_axe(table.get('col_param'))]
    return []


def _interpole_2d(table, x_ligne, x_colonne, code=None):
    """Interpolation BILINEAIRE par valeur d'axe, bornee aux deux extremites.

    Rend (valeur, clamped). Procede en deux temps : interpolation sur l'axe
    des colonnes a l'interieur de chaque ligne encadrante, puis entre les
    deux resultats sur l'axe des lignes. Les cellules vides sont ecartees
    ligne par ligne -- une table du chapitre peut etre trouee sans etre
    inexploitable.

    NOTE SUR `clamped` : le drapeau est CONSERVATEUR. Il est leve des qu'UNE
    ligne quelconque a du borner sur l'axe des colonnes, meme si la ligne
    finalement retenue ne l'a pas fait -- ce qui n'arrive que sur une table
    trouee, ou l'axe effectif d'une ligne est plus court que les autres.
    Sur-signaler un bornage est sans consequence ; en manquer un rendrait
    une valeur hors domaine sans le dire.
    """
    colonnes = table['columns']
    lignes = [r for r in table['rows'] if r.get('row') is not None]
    if not lignes:
        raise UnreliableFittingError('table2d sans aucune ligne exploitable')

    lignes = sorted(lignes, key=lambda r: float(r['row']))
    axe_lignes = [float(r['row']) for r in lignes]

    # Politique de bornage PAR AXE (story 80-5) : un axe de rapport de debit
    # refuse le bornage, un axe geometrique l'autorise. Les deux coexistent
    # dans une meme table de jonction -- SD5-1 est Ab/Ac (bornable) x Qb/Qc
    # (non bornable).
    clamp_col = not _est_axe_de_debit(table.get('col_param'))
    clamp_ligne = not _est_axe_de_debit(table.get('row_param'))

    retenues, borne = _encadrants(axe_lignes, x_ligne, allow_clamp=clamp_ligne,
                                  axis_name=table.get('row_param'), code=code)
    valeur = 0.0
    for i, poids in retenues:
        v, borne_col = _interpole_1d(colonnes, lignes[i]['values'], x_colonne,
                                     allow_clamp=clamp_col,
                                     axis_name=table.get('col_param'),
                                     code=code)
        borne = borne or borne_col
        valeur += poids * v
    return valeur, borne


def _interpole_junction(table, x_outer, x_inner, x_colonne, code=None):
    """Interpolation TRILINEAIRE d'une table de jonction.

    Une jonction est tabulee sur trois entrees : `As/Ac` (bloc exterieur),
    `Ab/Ac` (ligne interieure) et `Qb/Qc` ou `Qs/Qc` (colonne). Les lignes du
    JSON portent leurs deux indices, `as_ac` et `ab_ac`.

    Procede en trois temps, du plus interne au plus externe : colonne dans
    chaque ligne, puis `Ab/Ac` dans chaque bloc `As/Ac`, puis `As/Ac`. Le
    refus de bornage de l'axe de debit s'applique DES LE PREMIER temps : une
    requete hors domaine echoue au lieu de se propager.

    Rend (valeur, clamped).
    """
    colonnes = table['columns']
    clamp_col = not _est_axe_de_debit(table.get('col_param'))

    blocs = {}
    for r in table['rows']:
        if r.get('as_ac') is None or r.get('ab_ac') is None:
            continue
        blocs.setdefault(float(r['as_ac']), []).append(r)
    if not blocs:
        raise UnreliableFittingError(
            "table de jonction %r sans ligne indexee (as_ac / ab_ac)" % (code,))

    axe_outer = sorted(blocs)
    blocs_retenus, borne = _encadrants(
        axe_outer, x_outer, axis_name=table.get('outer_param'), code=code)

    valeur = 0.0
    for j, poids_outer in blocs_retenus:
        lignes = sorted(blocs[axe_outer[j]], key=lambda r: float(r['ab_ac']))
        axe_inner = [float(r['ab_ac']) for r in lignes]
        retenues, b = _encadrants(axe_inner, x_inner,
                                  axis_name=table.get('inner_param'), code=code)
        borne = borne or b
        partiel = 0.0
        for i, poids_inner in retenues:
            v, b = _interpole_1d(colonnes, lignes[i]['values'], x_colonne,
                                 allow_clamp=clamp_col,
                                 axis_name=table.get('col_param'), code=code)
            borne = borne or b
            partiel += poids_inner * v
        valeur += poids_outer * partiel
    return valeur, borne


def _table_choisie(f, quantity):
    """Selectionne la table par sa GRANDEUR nommee, jamais par position.

    Une jonction publie plusieurs grandeurs (`Cb` pour la branche, `Cs` pour
    le passage droit). Les confondre est le premier poste d'erreur d'un
    reseau ramifie : la selection est donc EXPLICITE des qu'il y a plus
    d'une table.
    """
    tables = f.get('tables') or []
    if not tables:
        return None
    if quantity is not None:
        for t in tables:
            if t.get('quantity') == quantity:
                return t
        disponibles = [t.get('quantity') for t in tables]
        raise KeyError(
            "grandeur %r absente de ce fitting. Disponibles : %s"
            % (quantity, disponibles))
    if len(tables) > 1:
        raise ValueError(
            "ce fitting publie %d grandeurs (%s) : preciser quantity=. Les "
            "confondre fausserait le calcul d'un reseau ramifie."
            % (len(tables), [t.get('quantity') for t in tables]))
    return tables[0]


def coefficient(code, quantity=None, **variables):
    """Coefficient de perte C0 d'une singularite.

    Les variables d'entree sont passees PAR NOM (`D=180`, `ab_ac=0.4`...),
    jamais par position : les tables du chapitre n'ont pas toutes les memes
    axes, et un appel positionnel se tromperait en silence a la premiere
    table a deux entrees.

    Rend un dictionnaire :
        value    coefficient interpole
        clamped  True si au moins un axe a ete borne a son extremite
        code, quantity, page, citation

    Leve `UnreliableFittingError` sur un bloc douteux -- voir la docstring
    du module.
    """
    f = get_fitting(code)
    _exiger_fiable(code, f)

    if f.get('form') == 'constant':
        return {'value': float(f['value']), 'clamped': False, 'code': code,
                'quantity': None, 'page': f.get('page'),
                'citation': str(citation(code))}

    table = _table_choisie(f, quantity)
    if table is None:
        raise UnreliableFittingError(
            "le bloc %r n'a ni valeur constante ni table exploitable" % (code,))

    forme = table.get('form')
    if forme == 'table1d':
        if len(variables) != 1:
            raise TypeError(
                "table1d : fournir exactement UNE variable nommee (axe %r), "
                "recu %r" % (table.get('param'), sorted(variables)))
        x = float(list(variables.values())[0])
        valeur, borne = _interpole_1d(table['x'], table['co'], x)
        return {'value': valeur, 'clamped': borne, 'code': code,
                'quantity': table.get('quantity'), 'page': f.get('page'),
                'citation': str(citation(code))}

    if forme == 'table2d':
        attendus = [_nom_axe(table.get('row_param')),
                    _nom_axe(table.get('col_param'))]
        if sorted(variables) != sorted(attendus):
            raise TypeError(
                "table2d : fournir EXACTEMENT les deux axes nommes %r "
                "(recu %r). Les axes se nomment, ils ne se devinent pas : "
                "l'ordre d'impression des entetes du chapitre 34 n'est pas "
                "constant d'un fitting a l'autre."
                % (attendus, sorted(variables)))
        x_ligne = float(variables[attendus[0]])
        x_colonne = float(variables[attendus[1]])
        valeur, borne = _interpole_2d(table, x_ligne, x_colonne, code=code)
        return {'value': valeur, 'clamped': borne, 'code': code,
                'quantity': table.get('quantity'), 'page': f.get('page'),
                'citation': str(citation(code))}

    if forme == 'junction':
        attendus = [_nom_axe(table.get('outer_param')),
                    _nom_axe(table.get('inner_param')),
                    _nom_axe(table.get('col_param'))]
        if sorted(variables) != sorted(attendus):
            raise TypeError(
                "jonction : fournir EXACTEMENT les trois axes nommes %r "
                "(recu %r). Confondre deux axes d'une jonction est le premier "
                "poste d'erreur d'un reseau ramifie et ne leve aucune erreur "
                "arithmetique : les axes se nomment." % (attendus, sorted(variables)))
        valeur, borne = _interpole_junction(
            table, float(variables[attendus[0]]), float(variables[attendus[1]]),
            float(variables[attendus[2]]), code=code)
        return {'value': valeur, 'clamped': borne, 'code': code,
                'quantity': table.get('quantity'), 'page': f.get('page'),
                'citation': str(citation(code))}

    raise NotImplementedError(
        "forme %r non servie par cet accesseur." % (forme,))
