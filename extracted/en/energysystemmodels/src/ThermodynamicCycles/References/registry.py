"""Registre des sources bibliographiques primaires.

Objectif : qu'une valeur produite par la bibliotheque puisse toujours dire d'ou
elle vient. Un coefficient sans citation ne doit pas devenir une valeur par
defaut.

Usage :

    from ThermodynamicCycles.References import cite, get_source

    c = cite('ashrae_fundamentals_2001', chapter=34, table='CD3-1', page='34.29')
    print(c)
    # ASHRAE Handbook-Fundamentals (2001), ch.34, table CD3-1, p.34.29

Les chemins des ouvrages sont indicatifs : la bibliotheque ne distribue aucun
document, elle se contente de nommer sa source.
"""

import os

from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Une reference, pas un emplacement
# ---------------------------------------------------------------------------
# Decision de Zoheir du 24/12/2026 : le registre CITE des references (auteur,
# titre, edition, annee, ISBN, DOI) et ne nomme plus aucun fichier ni dossier.
# Jusque-la chaque source portait `path=_p(dossier, fichier)` : ranger ou
# renommer un ouvrage dans la bibliotheque cassait la citation, et un livre
# cite ne pouvait plus etre range.
#
# Le lien cle -> fichier vit desormais dans la bibliotheque, qui sait ou sont
# ses fichiers : `application/donnees/esm_emplacements.json`, tenu a jour par
# son outil a chaque rangement. `Source.path` le lit a la demande ; sans
# bibliotheque sur la machine il vaut '' et la citation reste entiere.
_RACINES_CANDIDATES = (
    r'A:\OneDrive\Bibliographie',
    os.path.expanduser(r'~\OneDrive\Bibliographie'),
)
_INDEX_EMPLACEMENTS = ('application', 'donnees', 'esm_emplacements.json')
_emplacements_lus = {}


def racine_bibliotheque():
    """Racine de la bibliotheque : ESM_BIBLIO_ROOT, sinon la premiere existante.

    Ne leve jamais : la bibliotheque n'est pas requise pour importer le module.
    Un ouvrage absent du disque reste citable -- le registre NOMME sa source,
    il ne la distribue pas.
    """
    valeur = os.environ.get('ESM_BIBLIO_ROOT')
    if valeur:
        return valeur
    for candidate in _RACINES_CANDIDATES:
        if os.path.isdir(candidate):
            return candidate
    return _RACINES_CANDIDATES[0]


def emplacement(key):
    """Fichier local de la source `key`, ou '' : lu dans l'index de la bibliotheque.

    Ce n'est pas une citation : c'est une commodite pour ouvrir l'ouvrage sur
    la machine qui detient la bibliotheque. L'index est relu s'il a change.
    """
    racine = racine_bibliotheque()
    fichier = os.path.join(racine, *_INDEX_EMPLACEMENTS)
    try:
        date = os.path.getmtime(fichier)
    except OSError:
        return ''
    if _emplacements_lus.get('cle') != (fichier, date):
        import json
        try:
            with open(fichier, encoding='utf-8') as flux:
                _emplacements_lus['index'] = json.load(flux)
        except (OSError, ValueError):
            return ''
        _emplacements_lus['cle'] = (fichier, date)
    relatif = _emplacements_lus['index'].get(key) or ''
    if not relatif:
        return ''
    return relatif if os.path.isabs(relatif) else os.path.normpath(os.path.join(racine, relatif))


class UnknownSourceError(KeyError):
    """Levee lorsqu'une cle de source n'existe pas dans le registre."""


@dataclass(frozen=True)
class Source:
    """Un ouvrage de reference."""

    key: str
    title: str
    author: str
    edition: str
    year: int
    isbn: str = ''
    doi: str = ''
    available: bool = True
    notes: str = ''

    @property
    def path(self):
        """Fichier local de l'ouvrage ('' s'il n'est pas sur cette machine). Voir `emplacement`."""
        return emplacement(self.key)

    def reference(self):
        """Reference bibliographique : auteur, titre, edition, annee, ISBN, DOI. Aucun emplacement."""
        parts = [f"{self.author}. {self.title}. {self.edition}, {self.year}."]
        if self.isbn:
            parts.append(f"ISBN {self.isbn}.")
        if self.doi:
            parts.append(f"https://doi.org/{self.doi}")
        return ' '.join(parts)

    def __str__(self):
        return f"{self.title} ({self.edition})"


@dataclass(frozen=True)
class Citation:
    """Renvoi precis a l'interieur d'un ouvrage."""

    source: Source
    chapter: str = ''
    section: str = ''
    table: str = ''
    page: str = ''
    note: str = ''

    def __str__(self):
        parts = [str(self.source)]
        if self.chapter:
            parts.append(f"ch.{self.chapter}")
        if self.section:
            parts.append(self.section)
        if self.table:
            parts.append(f"table {self.table}")
        if self.page:
            parts.append(f"p.{self.page}")
        text = ', '.join(parts)
        if self.note:
            text = f"{text} [{self.note}]"
        return text

    def as_dict(self):
        return {
            'source': self.source.key,
            'title': self.source.title,
            'edition': self.source.edition,
            'chapter': self.chapter,
            'section': self.section,
            'table': self.table,
            'page': self.page,
            'note': self.note,
            'available': self.source.available,
        }


_SOURCES = {
    'sun_2012_frozen': Source(
        key='sun_2012_frozen', title='Handbook of Frozen Food Processing and Packaging (2nd ed.)',
        author='D.-W. Sun (dir.)', edition='CRC Press', year=2012,
        isbn='9781439836057',
        notes='DÉTENU, lu p. 131 à 141 (VB142) : durées de congélation, Examples 6.1 à 6.5.',
    ),
    'smith_2011_food': Source(
        key='smith_2011_food', title='Introduction to Food Process Engineering (2nd ed.)',
        author='P. G. Smith', edition='Springer', year=2011,
        isbn='9781441976611', doi='10.1007/978-1-4419-7662-8',
        notes='DÉTENU, lu p. 286 à 290 (VB142) : Examples 11.2 à 11.4.',
    ),
    'fellows_2000': Source(
        key='fellows_2000', title='Food Processing Technology: Principles and Practice (2nd ed.)',
        author='P. J. Fellows', edition='Woodhead / CRC Press', year=2000,
        isbn='1855735334',
        notes='DÉTENU, lu p. 422 à 425 (VB142) : Sample problem 21.1.',
    ),
    'wilhelm_2004': Source(
        key='wilhelm_2004', title='Food & Process Engineering Technology',
        author='L. R. Wilhelm, D. A. Suter, G. H. Brusewitz', edition='ASAE', year=2004,
        isbn='1892769433',
        notes='DÉTENU, lu p. 202 à 204 (VB142) : Example 8.5.',
    ),
    'lewis_1996': Source(
        key='lewis_1996', title='Physical Properties of Foods and Food Processing Systems',
        author='M. J. Lewis', edition='Woodhead Publishing', year=1996,
        isbn='9781855732728',
        notes='DÉTENU, lu p. 311 et 312 (VB142) : équation de Plank.',
    ),
    'bala_2017': Source(
        key='bala_2017', title='Drying and Storage of Cereal Grains (2nd ed.)',
        author='B. K. Bala', edition='Wiley Blackwell', year=2017,
        isbn='9781119124238', doi='10.1002/9781119124207',
        notes='DÉTENU, lu p. 150 à 156 (VB145) : séchage en couche épaisse, Examples 7.1 et 7.2.',
    ),
    'tan_2014': Source(
        key='tan_2014', title='Air Pollution and Greenhouse Gases',
        author='Z. Tan', edition='Springer', year=2014,
        isbn='9789812872111', doi='10.1007/978-981-287-212-8',
        notes='DÉTENU, lu p. 126 à 131 (VB145) : lit de charbon actif, Example 5.3.',
    ),
    'desmons_2009': Source(
        key='desmons_2009', title='Aide-mémoire de génie climatique (2e éd.)',
        author='J. Desmons', edition='Dunod', year=2009,
        isbn='9782100546244',
        notes='DÉTENU, lu p. 344 à 362 (VB145) : stockage latent par nodules, § 11.6 à 11.8.',
    ),
    'menon_2004': Source(
        key='menon_2004', title='Piping Calculations Manual',
        author='E. S. Menon', edition='McGraw-Hill', year=2004,
        isbn='9780071440905',
        notes='DÉTENU, lu p. 423 à 433 (VB144) : Panhandle A et B, Weymouth, Z CNGA. Example 7.22 : Weymouth imprimé avec G^0,961.',
    ),
    'babu_2015': Source(
        key='babu_2015', title='Fundamentals of Gas Dynamics',
        author='V. Babu', edition='2e éd., Wiley', year=2015,
        isbn='9781118973394',
        notes='DÉTENU, lu p. 77 et 78 (VB144) : écoulement de Fanno, Example 5.1.',
    ),
    'mcquay_ag31_011': Source(
        key='mcquay_ag31_011', title='Refrigerant Piping Design Guide',
        author='McQuay International', edition='Application Guide AG 31-011 (sans date ; cite des ouvrages de 2006)', year=0,
        notes='DÉTENU, lu p. 10, 20 à 28, 49 et 52 à 56 (VB144) : cuivre type L, tables 7, 8, 10 et 11.',
    ),
    'wang_2009': Source(
        key='wang_2009', title='Energy Efficiency and Management in Food Processing Facilities',
        author='L. Wang', edition='CRC Press', year=2009,
        isbn='9781420063387',
        notes="DÉTENU, lu p. 111 et 112 (VB144). Constante 7,3587 de l'éq. 5.2 : rapport de densité au col compté deux fois.",
    ),
    'thumann_mehta_2001': Source(
        key='thumann_mehta_2001', title='Handbook of Energy Engineering (5th ed.)',
        author='A. Thumann, D. P. Mehta', edition='Fairmont Press', year=2001,
        isbn='0881733474',
        notes="DÉTENU, lu page 423 du fichier (VB144). Example 15.8 : rapport de densité omis dans le débit d'orifice.",
    ),
    'turner_2005': Source(
        key='turner_2005', title='Energy Management Handbook (5th ed.)',
        author='W. C. Turner', edition='Fairmont Press', year=2005,
        isbn='9780881734607',
        notes='DÉTENU, lu p. 114 à 116 (VB154) : récupération de chaleur sur la purge, abaque 5.17.',
    ),
    'venkatarathnam_2008': Source(
        key='venkatarathnam_2008', title='Cryogenic Mixed Refrigerant Processes',
        author='G. Venkatarathnam', edition='Springer', year=2008,
        isbn='9780387785134', doi='10.1007/978-0-387-78514-1',
        notes='DÉTENU, lu p. 28, 35, 40 à 44 (VB146) : cycles de Linde et de Kapitza.',
    ),
    'dincer_kanoglu_2010': Source(
        key='dincer_kanoglu_2010', title='Refrigeration Systems and Applications (2nd ed.)',
        author='I. Dinçer, M. Kanoğlu', edition='Wiley', year=2010,
        isbn='9780470747407',
        notes='DÉTENU, lu p. 231 (VB146) : liquéfaction de six gaz, tableaux 5.1 et 5.2.',
    ),
    'kerry_2007': Source(
        key='kerry_2007', title='Industrial Gas Handbook: Gas Separation and Purification',
        author='F. G. Kerry', edition='CRC Press', year=2007,
        isbn='0849390052',
        notes='DÉTENU, pages 54 et 58 à 60 du fichier (VB146) : bilans de Linde et de Claude.',
    ),
    'flynn_2005': Source(
        key='flynn_2005', title='Cryogenic Engineering, Second Edition, Revised and Expanded',
        author='T. M. Flynn', edition='Marcel Dekker', year=2005,
        isbn='0824753674',
        notes='DÉTENU, lu p. 390 à 397 (VB146) : Examples 6.3 et 6.5.',
    ),
    'stichlmair_1989': Source(
        key='stichlmair_1989', title='General model for prediction of pressure drop and capacity of countercurrent gas/liquid packed columns',
        author='J. Stichlmair, J. L. Bravo, J. R. Fair', edition='Gas Separation & Purification 3, p. 19-28', year=1989,
        doi='10.1016/0950-4214(89)80016-7',
        notes='DÉTENU, lu p. 19 à 28 (VB146) : table 1 des garnissages, annexe A.',
    ),
    'trambouze_1999_t4': Source(
        key='trambouze_1999_t4', title='Le Raffinage du pétrole, tome 4 : Matériels et équipements',
        author='P. Trambouze', edition='Technip', year=1999,
        isbn='9782710807414',
        notes='DÉTENU, lu p. 60 à 67, 79 et 80 (VB146) : garnissage Intalox métal.',
    ),
    'cussler_2009': Source(
        key='cussler_2009', title='Diffusion: Mass Transfer in Fluid Systems (3rd edition)',
        author='E. L. Cussler', edition='Cambridge University Press', year=2009,
        isbn='9780521871211',
        notes="DÉTENU, lu p. 313 à 326 (VB146). Example 10.4-1 p. 324 : erreur d'unités du livre, à ne pas utiliser.",
    ),
    'korovessi_linninger_2006': Source(
        key='korovessi_linninger_2006', title='Batch Processes',
        author='E. Korovessi, A. A. Linninger', edition='CRC Press', year=2006,
        isbn='0824725220',
        notes='DÉTENU, lu p. 113 à 117 (VB146). Example 5.1 : résultat imprimé contraire à son équation.',
    ),
    'peters_timmerhaus_west_2003_corrige': Source(
        key='peters_timmerhaus_west_2003_corrige', title='Solutions Manual to accompany Plant Design and Economics for Chemical Engineers, Fifth Edition',
        author='M. S. Peters, K. D. Timmerhaus, R. E. West', edition='McGraw-Hill', year=2003,
        notes='DÉTENU, lu p. 15:7 (VB146) : exercice 15-4.',
    ),
    'ashrae_fundamentals_2021': Source(
        key='ashrae_fundamentals_2021',
        title='ASHRAE Handbook-Fundamentals',
        author='ASHRAE',
        edition='2021 SI',
        year=2021,
        isbn='9781947192904',
        notes=(
            "Reference METHODOLOGIQUE de la bibliotheque. Duct Design = ch.21 "
            "(p.605-636), Pipe Design = ch.22 (p.637-675), Psychrometrics = ch.1, "
            "Fluid Flow = ch.3, Heat Transfer = ch.4, Combustion = ch.28. "
            "Cette edition ne publie PLUS les tables de coefficients de "
            "singularite : elle renvoie a la Duct Fitting Database (2016)."
        ),
    ),
    'cre_2019_086': Source(
        key='cre_2019_086',
        title="Délibération 2019-086 : grille ATRD de GRDF au 01/07/2019",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2019,
        notes="DÉTENU, lu p. 7 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2020_010': Source(
        key='cre_2020_010',
        title="Délibération 2020-010 : tarif ATRD6 de GRDF (version anglaise)",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2020,
        notes="DÉTENU, lu p. 56 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2020_110': Source(
        key='cre_2020_110',
        title="Délibération 2020-110 : grille ATRD de GRDF au 01/07/2020",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2020,
        notes="DÉTENU, lu p. 7 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2021_119': Source(
        key='cre_2021_119',
        title="Délibération 2021-119 : grille ATRD de GRDF au 01/07/2021",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2021,
        notes="DÉTENU, lu p. 7-8 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2021_156': Source(
        key='cre_2021_156',
        title="Délibération 2021-156 : coefficient de proportionnalité de la CTA",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2021,
        notes="DÉTENU, lu p. 2 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2022_126': Source(
        key='cre_2022_126',
        title="Délibération 2022-126 : grille ATRD de GRDF au 01/07/2022",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2022,
        notes="DÉTENU, lu p. 7-8 ; répartition au nombre de jours (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2022_131': Source(
        key='cre_2022_131',
        title="Délibération 2022-131 : coefficient de proportionnalité de la CTA",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2022,
        notes="DÉTENU, lu p. 2 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2023_122': Source(
        key='cre_2023_122',
        title="Délibération 2023-122 : coefficient de proportionnalité de la CTA",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2023,
        notes="DÉTENU, lu p. 2 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2023_123': Source(
        key='cre_2023_123',
        title="Délibération 2023-123 : grille ATRD de GRDF au 01/07/2023",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2023,
        notes="DÉTENU, lu p. 7-8 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2024_40': Source(
        key='cre_2024_40',
        title="Délibération 2024-40 : tarif ATRD7 de GRDF (version anglaise)",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2024,
        notes="DÉTENU, lu p. 70 : terme de débit normalisé (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2024_82': Source(
        key='cre_2024_82',
        title="Délibération 2024-82 : coefficient de proportionnalité de la CTA",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2024,
        notes="DÉTENU, lu p. 2 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2025_78': Source(
        key='cre_2025_78',
        title="Délibération 2025-78 : tarif TURPE 7 HTA-BT",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2025,
        notes="DÉTENU, lu p. 115-119 et 152 : plages horaires (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2025_119': Source(
        key='cre_2025_119',
        title="Délibération 2025-119 : coefficient de proportionnalité de la CTA",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2025,
        notes="DÉTENU, lu p. 2 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2025_122': Source(
        key='cre_2025_122',
        title="Délibération 2025-122 : grille ATRD de GRDF au 01/07/2025",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2025,
        notes="DÉTENU, lu p. 10-11 : tranches T4, densité TP, répartition au nombre de jours (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2025_270': Source(
        key='cre_2025_270',
        title="Délibération 2025-270 : projet de tarif ATRT8 au 01/04/2026",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2025,
        notes="DÉTENU, lu p. 39-40 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2026_49': Source(
        key='cre_2026_49',
        title="Délibération 2026-49 : coefficients A",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2026,
        notes="DÉTENU, lu p. 4-5 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2026_63': Source(
        key='cre_2026_63',
        title="Délibération 2026-63 : terme tarifaire de stockage",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2026,
        notes="DÉTENU, lu p. 6 : historique 2020-2026 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2026_96': Source(
        key='cre_2026_96',
        title="Délibération 2026-96 : grille ATRD de GRDF au 01/07/2026",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2026,
        notes="DÉTENU, lu p. 19-20 (VB19, VB73, VB21, 23/12/2026).",
    ),
    'cre_2026_98': Source(
        key='cre_2026_98',
        title="Délibération 2026-98 : coefficient de proportionnalité de la CTA",
        author='Commission de régulation de l\'énergie',
        edition='CRE',
        year=2026,
        notes="DÉTENU, lu p. 2 : 72,71 %, projet d'arrêté (VB19, VB73, VB21, 23/12/2026).",
    ),
    'meteo_france_2005_dju': Source(
        key='meteo_france_2005_dju',
        title='Fiche methode Degres Jours',
        author='Meteo-France, Direction de la Climatologie',
        edition='version 1.1 du 30/03/2005',
        year=2005,
        notes=(
            "Deux pages, couche texte lisible. P. 2 : methode « Professionnels "
            "de l'energie », deficits et excedents. Aucun exemple chiffre."
        ),
    ),
    'dodge_2008': Source(
        key='dodge_2008',
        title='The Concise Encyclopedia of Statistics',
        author='Y. Dodge',
        edition='Springer, 2008',
        year=2008,
        isbn='9780387317427',
        notes=(
            'Pages lues : 460-461 (ciments, quatre variables ; Y11 imprime 83,9, '
            'les resultats correspondent a 83,8), 493-496 (regression simple, '
            'regle sur |t|, regression par l origine a n - 1 degres de liberte).'
        ),
    ),
    'cornillon_matzner_lober_2011': Source(
        key='cornillon_matzner_lober_2011',
        title='Regression avec R',
        author='P.-A. Cornillon, E. Matzner-Lober',
        edition='Springer, 2011',
        year=2011,
        isbn='9782817801834',
        notes='Page lue : 20 (eq. 1.7, intervalle de confiance d une prevision).',
    ),
    'kakac_2020': Source(
        key='kakac_2020',
        title='Heat Exchangers: Selection, Rating, and Thermal Design',
        author='S. Kakaç, H. Liu, A. Pramuanjaroenkij',
        edition='4e ed., CRC Press, Boca Raton',
        year=2020,
        isbn='9781138601864',
        notes=(
            'Ch. 8 p. 266-273 : condensation autour de tubes horizontaux, '
            'eq. (8.2) Nusselt, (8.8), (8.10) Kern et (8.12) Eissenberg ; '
            'Ex. 8.1 et 8.3 rejoues par HEX/CondensationCalandre (VB37). '
            'OFFSET DE PAGINATION : page PDF = page livre + 19.'
        ),
    ),
    'skogestad_2003': Source(
        key='skogestad_2003',
        title='Simple analytic rules for model reduction and PID controller tuning',
        author='S. Skogestad',
        edition='Journal of Process Control 13, 291-309',
        year=2003,
        doi='10.1016/s0959-1524(02)00062-8',
        notes=(
            'Reglages SIMC, eq. (29)-(31), et marges, tableau 2 p. 297 ; '
            'IAE et TV de cinq procedes a retard, tableau 3 p. 298 (cas 1, 2 et 5 '
            'rejoues par Signals.PIDController, VA115).'
        ),
    ),
    'crosby_tp_v300_1997': Source(
        key='crosby_tp_v300_1997',
        title='Pressure Relief Valve Engineering Handbook (TP-V300)',
        author='Crosby Valve Inc.',
        edition='mai 1997',
        year=1997,
        notes=('Soupapes de sûreté : p. 6-3 à 6-10 (exemples SI), 7-3 à 7-11 '
               '(facteurs), 7-26 (gaz), 7-30 et 7-31 (orifices).'),
    ),
    'smith_zappe_2004': Source(
        key='smith_zappe_2004',
        title='Valve Selection Handbook',
        author='P. Smith, R. W. Zappe',
        edition='5e',
        year=2004,
        isbn='0750677171',
        notes=('Ch. 7, p. 269 à 284 : dimensionnement des soupapes, éq. 7-1 à '
               '7-18 (page PDF = page imprimée + 14).'),
    ),
    'ec_bref_ene_2009': Source(
        key='ec_bref_ene_2009',
        title='Reference Document on Best Available Techniques for Energy Efficiency',
        author='Commission européenne',
        edition='2009',
        year=2009,
        notes=('Annexe 7.2, p. 339 et 340 (PDF 371 et 372) : laminage de vapeur '
               '40 -> 8 kg/cm2, 319 degC. Pertes de Siegert : eq. 3.4, table 3.3, '
               'p. 125 (PDF 157).'),
    ),
    'huang_1999': Source(
        key='huang_1999',
        title='A 1-D analysis of ejector performance',
        author='B.J. Huang, J.M. Chang, C.P. Wang, V.A. Petrenko',
        edition='Int. J. Refrigeration 22 354-364',
        year=1999,
        doi='10.1016/s0140-7007(99)00004-3',
        notes='Tables 3 et 4 p. 360 : 39 essais R141b ; coefficients p. 359. Utilise par Ejector (VB132).',
    ),
    'winandy_scroll_2002': Source(
        key='winandy_scroll_2002',
        title='Experimental analysis and simplified modelling of a hermetic scroll refrigeration compressor',
        author='E. Winandy, C. Saavedra O., J. Lebrun',
        edition='Applied Thermal Engineering 22 107-120',
        year=2002,
        doi='10.1016/s1359-4311(01)00083-7',
        notes='Table 1 p. 110 : 28 essais R22 ; parametres p. 117. Utilise par VolumetricCompressor et Compressor (VB132).',
    ),
    'ulleberg_2003': Source(
        key='ulleberg_2003',
        title='Modeling of advanced alkaline electrolyzers: a system simulation approach',
        author='O. Ulleberg',
        edition='Int. J. Hydrogen Energy 28 21-33',
        year=2003,
        doi='10.1016/s0360-3199(02)00033-2',
        notes='Table 2 p. 32 : t1 = -1,002 imprime, coquille (-0,1002 redonne la Fig. 13). Utilise par Electrolyzer (VB132).',
    ),
    'amphlett_1995': Source(
        key='amphlett_1995',
        title='Performance Modeling of the Ballard Mark IV Solid Polymer Electrolyte Fuel Cell: II. Empirical Model Development',
        author='J.C. Amphlett, R.M. Baumert, R.F. Mann, B.A. Peppley, P.R. Roberge, T.J. Harris',
        edition='J. Electrochem. Soc. 142(1) 9-15',
        year=1995,
        doi='10.1149/1.2043959',
        notes='Table II p. 11 : 28 essais. Utilise par FuelCell, coherence seulement (VB132).',
    ),
    'jarungthammachote_2007': Source(
        key='jarungthammachote_2007',
        title='Thermodynamic equilibrium model and second law analysis of a downdraft waste gasifier',
        author='S. Jarungthammachote, A. Dutta',
        edition='Energy 32 1660-1669',
        year=2007,
        doi='10.1016/j.energy.2007.01.010',
        notes='DOI 10.1016/j.energy.2007.01.010. Dechets p. 1666-1667. Utilise par Gasifier (VB132).',
    ),
    'zainal_2001': Source(
        key='zainal_2001',
        title='Prediction of performance of a downdraft gasifier using equilibrium modeling for different biomass materials',
        author='Z.A. Zainal, R. Ali, C.H. Lean, K.N. Seetharamu',
        edition='Energy Conversion and Management 42 1499-1515',
        year=2001,
        doi='10.1016/s0196-8904(00)00078-9',
        notes='Table 5 p. 1513 ; la composition imprimee ne ferme pas ses bilans. Utilise par Gasifier (VB132).',
    ),
    'el_dessouky_1998': Source(
        key='el_dessouky_1998',
        title='Process synthesis: The multi-stage flash desalination system',
        author='H. El-Dessouky, I. Alatiqi, H. Ettouney',
        edition='Desalination 115 155-179',
        year=1998,
        doi='10.1016/s0011-9164(98)00035-6',
        notes='Eq. (16) et cas a 23 etages p. 165 ; etage unique p. 161-163. Utilise par MSF (VB132).',
    ),
    'todini_rossman_2013': Source(
        key='todini_rossman_2013',
        title='Unified Framework for Deriving Simultaneous Equation Algorithms for Water Distribution Networks',
        author='E. Todini, L.A. Rossman',
        edition='J. Hydraulic Engineering 139 511-526',
        year=2013,
        doi='10.1061/(asce)hy.1943-7900.0000703',
        notes='DOI 10.1061/(ASCE)HY.1943-7900.0000703. Tables 4-5 p. 520. Utilise par HydraulicNetwork (VB132).',
    ),
    'petrides_1995': Source(
        key='petrides_1995',
        title='Computer-Aided Process Analysis and Economic Evaluation for Biosynthetic Human Insulin Production - A Case Study',
        author='D. Petrides, E. Sapidou, J. Calandranis',
        edition='Biotechnology and Bioengineering 48 529-541',
        year=1995,
        doi='10.1002/bit.260480516',
        notes='Table VIII p. 539. Utilise par ProjectEconomics (VB132).',
    ),
    'iragorry_2004': Source(
        key='iragorry_2004',
        title='A Critical Review of Properties and Models for Frost Formation Analysis',
        author='J. Iragorry, Y.-X. Tao, S. Jia',
        edition='HVAC&R Research 10(4)',
        year=2004,
        doi='10.1080/10789669.2004.10391111',
        notes='DOI 10.1080/10789669.2004.10391111. Table 2 p. 401 (0,277) et eq. (7) p. 407 (0,227) se contredisent (VB122).',
    ),
    'hayashi_1977': Source(
        key='hayashi_1977',
        title='Study of Frost Properties Correlating With Frost Formation Types',
        author='Y. Hayashi, A. Aoki, S. Adachi, K. Hori',
        edition='J. Heat Transfer 99 239-245',
        year=1977,
        doi='10.1115/1.3450675',
        notes='Masse volumique : courbes seulement (Fig. 5 a 7 p. 242), aucune formule (VB122).',
    ),
    'han_2008': Source(
        key='han_2008',
        title='Concise Hydraulics',
        author='D. Han',
        edition='1re éd., Bookboon',
        year=2008,
        isbn='9788776813963',
        notes="Crépine d'aspiration K = 20, 14 L/s dans 10 cm : 3,24 m d'eau (p. 177).",
    ),
    'hollingshead_2011': Source(
        key='hollingshead_2011',
        title=('Discharge coefficient performance of Venturi, standard concentric orifice plate, V-cone and wedge '
               'flow meters at low Reynolds numbers'),
        author='C. L. Hollingshead, M. C. Johnson, S. L. Barfuss, R. E. Spall',
        edition='Journal of Petroleum Science and Engineering 78 (2011) 559-566',
        year=2011,
        doi='10.1016/j.petrol.2011.08.008',
        notes='Tables 4 à 7 p. 564 : C(Re) de Re = 1 à 5e7 ; exemple du coin p. 565 (2,475 L/s).',
    ),
    'higman_2003': Source(
        key='higman_2003',
        title='Gasification',
        author='C. Higman, M. van der Burgt',
        edition='Gulf Professional Publishing (Elsevier)',
        year=2003,
        isbn='0750677074',
        notes='Lit de ZnO : 20 % en masse de 350 à 400 °C, environ 50 t/an pour 100 ppmv (p. 312) ; table 7-5 p. 253.',
    ),
    'ganapathy_1991': Source(
        key='ganapathy_1991', year=1991, author='V. Ganapathy', edition='The Fairmont Press',
        title='Waste Heat Boiler Deskbook',
        isbn='0881731226',
        notes="PDF = page + 21. Ch. 4 p. 210-232 : éq. 4-11 à 4-24 ; exemple 1 p. 215 et 219, exemple 2 p. 232, exemple 3 p. 239."),
    'shigley_2024': Source(
        key='shigley_2024', year=2024, author='R. G. Budynas, J. K. Nisbett', edition='McGraw Hill, 2024 Release',
        title="Shigley's Mechanical Engineering Design",
        isbn='9781266929892',
        notes="PDF = page + 25. Roue et vis : éq. 15-38, 15-49 à 15-55, exemple 15-3 p. 837-839 ; pertes d'engrènement p. 956."),
    'ti_d3550': Source(
        key='ti_d3550', year=2002, author='F. Bernot', edition="Techniques de l'Ingénieur, D 3 550",
        title='Alternateurs synchrones de grande puissance (partie 1)',
        notes="Tableau 1 p. 2 : puissances nominales ; p. 4 : xd = 2,55 de la machine 2."),
    'ti_d3551': Source(
        key='ti_d3551', year=2003, author='F. Bernot, J.-F. Heuillard', edition="Techniques de l'Ingénieur, D 3 551",
        title='Alternateurs synchrones de grande puissance (partie 2)',
        notes="Tableau 5 p. 20 : courants d'excitation à vide et nominal."),
    'ti_d3552': Source(
        key='ti_d3552', year=2003, author='F. Bernot, J.-F. Heuillard', edition="Techniques de l'Ingénieur, D 3 552",
        title='Alternateurs synchrones de grande puissance (partie 3)',
        notes="Tableau 1 p. 2 : bilan des pertes ; éq. 24 et figure 4 p. 8 : rendement selon la charge et le cos phi ; 1 431 t/h d'eau p. 8."),
    'ti_bm5624': Source(
        key='ti_bm5624', year=2003, author='G. Henriot', edition="Techniques de l'Ingénieur, BM 5 624",
        title='Engrenages : usinage, rendements, trains planétaires',
        notes="p. 16 : rendement d'un engrènement 0,98 à 0,995, produit des rendements pour plusieurs trains."),
    'de_oliveira_2013': Source(
        key='de_oliveira_2013', title='Exergy: Production, Cost and Renewability', author='S. de Oliveira Jr.',
        edition='Springer, Green Energy and Technology', year=2013,
        isbn='9781447141648', doi='10.1007/978-1-4471-4165-5',
        notes="Tables 2.6 et 2.7 p. 46 et 47 (PDF 58 et 59) : cogénération vapeur, 8 états."),
    'sankaranarayanan_2010': Source(
        key='sankaranarayanan_2010',
        title='Efficiency and Sustainability in the Energy and Chemical Industries: Scientific Principles and Case Studies',
        author='K. Sankaranarayanan, H. J. van der Kooi, J. de Swaan Arons', edition='2nd ed., CRC Press', year=2010,
        isbn='9781439814710',
        notes="Tables 9.6 et 9.7 p. 134 et 135 (PDF 159 et 160). Points 3 et 4 de la table 9.6 incohérents ; fumées 0,043 imprimé pour 0,0241."),
    'borel_favrat_2011': Source(
        key='borel_favrat_2011', title="Thermodynamique et énergétique, 1 : De l'énergie à l'exergie",
        author='L. Borel, D. Favrat', edition='Nouvelle édition, Presses polytechniques et universitaires romandes', year=2011,
        isbn='9782880745455',
        notes="Scan sans couche texte. Tableaux 14.7 et 14.8 p. 749 à 751 (PDF 756 à 758)."),
    'thirumaleshwar_2014_exergy': Source(
        key='thirumaleshwar_2014_exergy', title='Basic Thermodynamics: Software Solutions, Part IV',
        author='M. Thirumaleshwar', edition='1st ed., Bookboon', year=2014,
        isbn='9788740307047',
        notes="Prob. 8.11 p. 58 à 61, Prob. 8.26 p. 140 à 145. T0 = 25 + 273 K."),
    'winterbone_1997': Source(
        key='winterbone_1997', title='Advanced Thermodynamics for Engineers', author='D. E. Winterbone',
        edition='Arnold', year=1997,
        isbn='034067699X',
        notes="Examples 4 et 5 p. 22 à 25 (PDF 39 à 42)."),
    'demirel_2016': Source(
        key='demirel_2016', title='Energy: Production, Conversion, Storage, Conservation, and Coupling',
        author='Y. Demirel', edition='2nd ed., Springer', year=2016,
        isbn='9783319296487', doi='10.1007/978-3-319-29650-0',
        notes="Example 5.2 p. 160 (PDF 184)."),
    'dincer_2003': Source(
        key='dincer_2003', title='Refrigeration Systems and Applications', author='I. Dincer', edition='Wiley', year=2003,
        isbn='0471623512',
        notes="Example 4.2 p. 250 (PDF 263). s3 = 1,851 faux : condenseur à irréversibilité négative."),
    'kotas_1980': Source(
        key='kotas_1980', title='Exergy Concepts for Thermal Plant (first of two papers)', author='T. J. Kotas',
        edition='article, p. 105 et suivantes', year=1980,
        doi='10.1016/0142-727x(80)90028-4',
        notes="Example 1 p. 111 (PDF 7) : exergie chimique standard du méthane 836 420 kJ/kmol."),
    'ashrae_district_cooling_guide_2013': Source(
        key='ashrae_district_cooling_guide_2013', title='District Cooling Guide', author='ASHRAE', edition='2013', year=2013,
        isbn='9781936504428',
        notes="Ch. 4, p. 4.23 à 4.41 (PDF 122 à 140) : température du sol (éq. 4.6 à 4.9), conduites enterrées, Examples 4.2 à 4.7."),
    'ashrae_hvac_systems_equipment_2016': Source(
        key='ashrae_hvac_systems_equipment_2016', title='ASHRAE Handbook-HVAC Systems and Equipment', author='ASHRAE',
        edition='2016 I-P', year=2016,
        isbn='9781939200266',
        notes="Ch. 12, p. 12.18 à 12.21 (PDF 226 à 229) : Examples 2, 3, 5, 6, tables 10 et 11."),
    'thirumaleshwar_2013_conduction_2': Source(
        key='thirumaleshwar_2013_conduction_2', title='Software Solutions to Problems on Heat Transfer - Conduction - Part II',
        author='M. Thirumaleshwar', edition='Bookboon', year=2013,
        isbn='9788740305449',
        notes="Prob. 1H.2, p. 389-390 : conduite enterrée."),
    'creg_algerie_2016_hta_mp': Source(
        key='creg_algerie_2016_hta_mp',
        title="Tarifs de l'électricité et du gaz en Algérie : haute tension A et moyenne pression",
        author="Commission de régulation de l'électricité et du gaz (Algérie)",
        edition='CREG',
        year=2016,
        notes="DÉTENU, lu p. 2-12 (VB150, VB156, 23/12/2026). Cite la décision D/11-13/CD (paliers de PMD), non lue.",
    ),
    'beggs_2002': Source(key='beggs_2002', title='Energy: Management, Supply and Conservation', author='C. Beggs', edition='Butterworth-Heinemann', year=2002, isbn='0750650966', notes="§ 4.5-4.6 p. 63-71 : droite de référence et CUSUM, Example 4.4 et Table 4.9 p. 68-70 (44 mois). L'écart d'avril 1990 est imprimé 225 au lieu de 2 225 ; le CUSUM imprimé est juste. Example 12.3 p. PDF 236-237 : registre ou vitesse réduite (repris en 14.3 de l'édition 2009)."),
    'baukal_2000': Source(
        key='baukal_2000', year=2000, author='C. E. Baukal', edition='CRC Press', title='Heat Transfer in Industrial Combustion',
        isbn='0849316995',
        notes="§ 3.3.2 (pages 100 à 106 du fichier) : relations de Leckner, table 3.3 ; les exemples 3.8 et 3.9 oublient pH2O dans PE."),
    'mullinger_jenkins_2014': Source(
        key='mullinger_jenkins_2014', year=2014, author='P. Mullinger, B. Jenkins', edition='2e éd., Butterworth-Heinemann',
        title='Industrial and Process Furnaces: Principles, Design and Operation',
        isbn='9780080993775',
        notes="§ 6.2.1 p. 218-226 : foyer bien mélangé ; exemple 6.1 : 28,11 MW imprimé au charbon, 28,48 par sa propre formule."),
    'trinks_2004': Source(
        key='trinks_2004', year=2004, author='W. Trinks, M. H. Mawhinney, R. A. Shannon, R. J. Reed, J. R. Garvey',
        edition='6e éd., Wiley', title='Industrial Furnaces',
        isbn='0471387061',
        notes="Exemples 5.1 p. 201 et 7.1 p. 316 : chaleur disponible avec et sans air préchauffé."),
    'el_dessouky_2002': Source(
        key='el_dessouky_2002',
        title='Fundamentals of Salt Water Desalination',
        author='H. T. El-Dessouky, H. M. Ettouney',
        edition='Elsevier',
        year=2002,
        isbn='0444508104',
        notes='Ch. 7 : 75,84 kPa par 1000 ppm (p. 415), cas résolu simple étage (p. 430).',
    ),
    'ashrae_fundamentals_2001': Source(
        key='ashrae_fundamentals_2001',
        title='ASHRAE Handbook-Fundamentals',
        author='ASHRAE',
        edition='2001',
        year=2001,
        notes=(
            "Reference du CATALOGUE de coefficients de singularite : derniere "
            "edition detenue qui imprime les tables (ch.34, p.34.29-34.68). "
            "Numerotation ancienne : Duct Design = ch.34, Pipe Sizing = ch.35."
        ),
    ),
        'ashrae_hvac_systems_equipment_2024': Source(
        key='ashrae_hvac_systems_equipment_2024',
        title='ASHRAE Handbook-Heating, Ventilating, and Air Conditioning',
        author='ASHRAE',
        edition='2024 SI',
        year=2024,
        isbn='9781955516846',
        notes=(
            "Source primaire des systemes hydroniques. Ch.13 Hydronic Heating and "
            "Cooling System Design, p. imprimee 13.8 (compound pumping) : common pipe "
            "(decoupling line, neutral bridge) d'environ 10 diametres, meme DN que la "
            "plus grosse source (chiller/boiler), sans vanne ; si une bouteille sert de "
            "bypass, des chapeaux (baffles) empechent le court-circuit ; eq. (16) du "
            "melange t_load = ts - (F1/F2)(ts - tr). Verifie sur l'exemplaire detenu "
            "(pages PDF 281 et 282)."
        ),
    ),
    'ashrae_refrigeration_2018': Source(
        key='ashrae_refrigeration_2018',
        title='ASHRAE Handbook-Refrigeration',
        author='ASHRAE',
        edition='2018 SI',
        year=2018,
        isbn='9781939200983',
        notes=(
            'DETENU (03/12/2026, fourni par Zoheir) : 800 pages, couche texte '
            'lisible. C est le volume ASHRAE Refrigeration qui manquait a '
            'BIBLIOGRAPHIE_REFERENCES.md. Chapitres verifies ouverts : ch.1 '
            'Halocarbon Refrigeration Systems (p.1.1 et suivantes ; tableaux '
            '6 a 12 : capacite des lignes d aspiration, de refoulement et de '
            'liquide), ch.3 Carbon Dioxide Refrigeration Systems (p.3.1). '
            'Edition 2022 egalement livree dans le meme dossier (787 pages). '
            'A LIRE : exemples resolus et tableaux de proprietes pas encore '
            'releves ; ne rien citer de ce volume tant que la page n est pas '
            'lue.'
        ),
    ),
    'gibbs_1987': Source(
        key='gibbs_1987',
        title=('Boiler fuel savings by heat recovery and reduced standby '
               'losses'),
        author='B. M. Gibbs',
        edition='Heat Recovery Systems 7(2), p. 151-157',
        year=1987,
        doi='10.1016/0890-4332(87)90079-2',
        notes=(
            "DETENU, lu (7 pages, texte intact). MODELE DE REFROIDISSEMENT, "
            "eq. (2) et (3) p. 155 : q(t) = q1 exp(-t/tau) + qs, puis "
            "Q1(t) = q1 tau (1 - exp(-t/tau)) + qs t. Eq. (4) : au-dela de "
            "10 tau, Q1 ~ qs t. CAS PUBLIE p. 156 : rendement 80 %, tau = 1 "
            "min, purge 0,5 min, q1 = 4,5 % et qs = 1,5 % du nominal. "
            "Economies publiees : 6 a 16 %, confirmees par essais."
        ),
    ),
    'nrel_2006_steam_tip_16': Source(
        key='nrel_2006_steam_tip_16',
        title='Minimize Boiler Short Cycling Losses (Steam Tip Sheet #16)',
        author='National Renewable Energy Laboratory (NREL)',
        edition='DOE/GO-102006-2261, Industrial Technologies Program',
        year=2006,
        doi='10.2172/875599',
        notes=(
            "DETENU, lu (2 pages), DOI 10.2172/875599. CYCLE : firing interval, "
            "post-purge, idle, pre-purge, retour au fonctionnement. Cause : "
            "chaudiere SURDIMENSIONNEE (capacite choisie sur les pertes "
            "maximales, sans credit des apports internes). MECANISME : la "
            "purge force l'air a travers la chaudiere, qui cede sa chaleur. "
            "Pertes fixes : 1 % a pleine charge devient 2 % a demi-charge et "
            "4 % au quart. Exemple : 1500 hp a 72,7 % remplacee par 600 hp a "
            "78,8 %, soit 7,7 % d'economie."
        ),
    ),
    'fabricius_2015': Source(
        key='fabricius_2015',
        title='Impact of Startup Purge Credit on Combined Cycle Plant Operation',
        author='A. Fabricius, D. Moelling, M. Taylor',
        edition='ASME Power 2015, DOI 10.1115/power2015-49101',
        year=2015,
        doi='10.1115/power2015-49101',
        notes=(
            "DETENU, lu (8 pages). REGLE DE BALAYAGE p. 1 : AU MOINS CINQ "
            "RENOUVELLEMENTS de volume ET DUREE >= 5 min ; en pratique 5 a "
            "18 min. NORME : NFPA 85, edition 2011 (Combustion Turbine Purge "
            "Credit). CAS PUBLIE p. 2 : purge de 16 min sur HRSG a tambour "
            "triple pression, entree de 450 a 250 degF, sous la saturation du "
            "surchauffeur HP."
        ),
    ),
    'trott_welch_2000': Source(
        key='trott_welch_2000',
        title='Refrigeration and Air-Conditioning',
        author='A. R. Trott, T. Welch',
        edition='3e',
        year=2000,
        isbn='075064219X',
        notes=("DETENU. § 24.7 et Ex. 24.8 p. 249-250 lus : droite de melange d'une batterie froide, facteur "
               "de contact et de bypass (CoolingCoil, CoolingCoil_Tc)."),
    ),
    'heselton_2005': Source(
        key='heselton_2005',
        title="Boiler Operator's Handbook",
        author='K. E. Heselton',
        edition='Fairmont Press',
        year=2005,
        isbn='0881734349',
        notes=("DETENU, p. 104-105 et 309-310 lues. CYCLAGE : sous la petite allure la chaudiere cycle entre "
               "les seuils du pressostat ; un differentiel plus large donne moins de demarrages. Aucun "
               "exemple chiffre."),
    ),
    'tognoli_2018': Source(
        key='tognoli_2018',
        title=('Dynamic modelling and optimal sizing of industrial fire-tube '
               'boilers for various demand profiles'),
        author='M. Tognoli, B. Najafi, F. Rinaldi',
        edition='Applied Thermal Engineering 132 (2018) 341-351',
        year=2018,
        doi='10.1016/j.applthermaleng.2017.12.082',
        notes=(
            "DETENU, lu (11 pages). MOTIF : chaudieres industrielles souvent "
            "SURDIMENSIONNEES et pilotees en TOUT-OU-RIEN ; tenir compte du "
            "profil de demande dans le dimensionnement apporte des economies "
            "significatives. Quatre profils, cinq configurations, PID regle "
            "par configuration, EFFICACITE CUMULEE calculee."
        ),
    ),
    'taimoor_2019': Source(
        key='taimoor_2019',
        title=('Comprehensive Dynamic Modeling, Simulation, and Validation for '
               'an Industrial Boiler Incident Investigation'),
        author='A. A. Taimoor et al.',
        edition='Process Safety Progress (2019), DOI 10.1002/prs.12040',
        year=2019,
        doi='10.1002/prs.12040',
        notes=(
            "DETENU, lu (18 pages). METHODE DE VERIFICATION incluant la "
            "SEQUENCE DE DEMARRAGE ET D'ARRET : regime etabli en dynamique, "
            "validation du regulateur par les procedures de demarrage/arret, "
            "puis confrontation aux DONNEES INDUSTRIELLES."
        ),
    ),

    'astrom_bell_1998': Source(
        key='astrom_bell_1998',
        title='Drum-Boiler Dynamics',
        author='K. J. Astrom, R. D. Bell',
        edition=('Technical Report TFRT-7577, Department of Automatic Control, '
                 'Lund Institute of Technology (version Automatica 36 (2000) '
                 '363-379)'),
        year=1998,
        notes=(
            "DETENUE (telechargee le 04/12/2026 depuis lucris.lub.lu.se). "
            "42 pages. ATTENTION : le PDF est un SCAN SANS COUCHE TEXTE ; le "
            "texte a ete obtenu par OCR (RapidOCR + PyMuPDF) et depose a cote : "
            "en-1998-astrom-bell-drum-boiler-dynamics-OCR.txt.\n"
            "CONTENU : modele non lineaire a quatre etats (Vwt, p, ar, Vsd) du "
            "tambour, des risers et des downcomers ; annexe A = parametres des "
            "deux centrales (P16-G16 suedoise 160 MW, Eraring 660 MW) et "
            "coefficients des ajustements quadratiques des tables de vapeur "
            "(a01..a16) ; annexe B = code Simulink complet (matrice E, vecteur "
            "b, niveaux, debits). Validation sur donnees de centrale.\n"
            "ECART OUVERT : le terme d av/dp de l annexe B est INCOMPLET apres "
            "OCR (caracteres perdus). Une implementation tentee le 04/12/2026 a "
            "ete RETIREE : le titre de vapeur derivait vers des valeurs "
            "negatives. A reprendre avec une version texte (Automatica) ou une "
            "relecture de l image des pages 39-40."
        ),
    ),
    'de_mello_1991': Source(
        key='de_mello_1991',
        title='Boiler models for system dynamic performance studies',
        author='F. P. de Mello',
        edition='IEEE Transactions on Power Systems, vol. 6, no. 1, p. 66-74',
        year=1991,
        doi='10.1109/59.131048',
        notes=(
            "DETENU, lu, couche texte intacte. Chaudiere a tambour 270 MW / "
            "2400 psi : bilans (1) masse, (2) volume, (3) energie, "
            "(11) proprietes saturees approchees (2306-2800 psi), (16-21) "
            "niveau de tambour. Nominal p. 69 : 480 lb/s a 2400 psi et "
            "1000 degF, V1 = 2850 pi3, VD = 950 pi3, DA = 270 pi2. Parametres "
            "p. 72 : stockage 180 s (10 % CD / 90 % CSH), K = 3,16, KT = 137, "
            "tau = 0,04, CM/KW = 7 s (CM = 0,7), KH = -0,55, h_fw = 560 BTU/lb.\n"
            "ECART OUVERT : les equations du modele SIMPLIFIE (figure 11) ne "
            "sont pas ecrites dans l article (schema seulement) ; le modele "
            "complet n a pas ete implemente."
        ),
    ),
    'wojtan_2016': Source(
        key='wojtan_2016',
        title='Pompes a chaleur de grandes puissances et a hautes temperatures',
        author='Wojtan (Friotherm AG)',
        edition='Presentation, Paris, 23 novembre 2016',
        year=2016,
        notes=('PAC Friotherm UNITOP 22/22 R1234ze de Graz (p. 32-33 : points FW1a, FW2a, FW5a '
               'bi-etages, NT1, NT2 mono-etages ; temperatures, debits, puissances, COP attendus '
               'et mesures). VB90.'),
    ),
    'carrier_2016_61xwh': Source(
        key='carrier_2016_61xwh',
        title='Pompes a chaleur haute temperature (presentation Carrier pour Veolia)',
        author='Carrier',
        edition='Presentation, 2016',
        year=2016,
        notes=('PAC 61XWH-ZE R1234ze(E), vis, jusqu a 85 C : p. 36 puissance calorifique de 6 tailles '
               '(LWT evap 5-35 x LWT cond 55-85 C, image basse resolution) ; p. 38 et 40 deux projets avec COP. VB91.'),
    ),
    'meunier_2010': Source(
        key='meunier_2010',
        title='Froid industriel',
        author='Meunier, Rivet, Terrier',
        edition='2e edition, Dunod, 2010',
        year=2010,
        isbn='9782100555659',
        notes=('Cycles frigorifiques de reference (tab. 4.1 p. 125-126), bi-etage, cascade, absorption. '
               'Page imprimee = page PDF - 14. Inventaire : sprint/meunier-2010-couverture.md (VB92).'),
    ),
    'meunier_2009': Source(
        key='meunier_2009',
        title="Aide-mémoire Thermodynamique de l'ingénieur - Énergétique, changement climatique",
        author='F. Meunier',
        edition='2e édition, Dunod',
        year=2009,
        isbn='9782100541775',
        notes=("Ch. 5 § 5.2 : cycle de Rankine 40/300 °C (tableau 5.1 p. 157, bilans p. 158 à 165) et cycle "
               "de Hirn surchauffé à 500 °C (tableau 5.2 p. 169). Page imprimée = page du fichier - 10. "
               "Erreurs relevées (VB175) : tableau 5.2, h du point 6 imprimée 1 967,50 pour 2 080,61 (texte, "
               "même page) et h du point 2 imprimée 167,12 pour 176,12 ; p. 160, h4 - h5 imprimé 998 kJ/kg "
               "pour 973,62 d'après le tableau 5.1. VB177 : tableau 5.3 p. 177 (cycle supercritique à "
               "trois détentes) et tableau 5.4 p. 180 (Hirn à contre-pression) rejoués ; rendements "
               "exergétiques p. 161-162, 170 et 182. Erreurs relevées : p. 179, rendement imprimé 0,537 "
               "pour 0,467 (3 073 écrit pour h9 = 3 703), d'où 0,74 et non 0,85 de rendement "
               "exergétique ; p. 182, facteur de Carnot de la source froide imprimé 0,23 pour 0,294 "
               "à 152 °C, d'où 0,73 et non 0,65."),
    ),
    'bernier_2000': Source(
        key='bernier_2000',
        title='Design et efficacité énergétique en mécanique du bâtiment',
        author='M. Bernier',
        edition='École Polytechnique de Montréal (notes du cours MEC4250)',
        year=2000,
        isbn='2553008643',
        notes=("Document numérisé SANS couche de texte : lecture sur image. Décalage NON constant : page "
               "imprimée = page du fichier - 11 au ch. 3, - 12 vers la p. 176, - 13 vers la p. 210 ; "
               "toujours relire le numéro imprimé sur la page. Ch. 3 : Exemple 3.10 p. 103-104 (courbe d'une pompe, roue de 175 mm à "
               "1 750 tr/min, relations 3.30a et 3.31a), Exemple 3.11 p. 104 (courbe à 1 017 tr/min), "
               "Exemple 3.13 p. 108-109 (point de fonctionnement sur Hm = 0,171 Q², puis 5 L/s par "
               "variation de vitesse), rejoués en VB176. Coquilles relevées p. 109 : « de 1.54 à 0.32 kW » "
               "pour 0,302 et « de 1750 à 1170 rpm » pour 1 017. VB177 : Tableau 3.6 p. 98 (rendements "
               "et facteur Fm des moteurs), Exemple 3.8 p. 99, relation 3.25 p. 100, Exemple 3.14 "
               "p. 109-111 (circuit ouvert, 1 129 tr/min ; rendement imprimé 0,696 quand la relation "
               "3.31a ne dépasse pas 0,6926), Exemple 3.17 p. 125 (vase d'expansion ; volume massique "
               "de l'eau à 4 °C imprimé 0,0009957 m3/kg pour 0,0010000, d'où un vase surdimensionné "
               "de 13 %)."),
    ),
    'le_guilly_2015': Source(
        key='le_guilly_2015',
        title="REX Energido Arras apres un an d'exploitation",
        author='Le Guilly (Veolia)',
        edition='Rapport, decembre 2015',
        year=2015,
        notes=(
            "DETENU, lu. Recuperation de chaleur sur eaux usees (EU) : echangeur "
            "spirale Alfa Laval ALSHE SW 625, boucle glycolee (EG), 2 PAC Carrier "
            "61WG 090 R410A, bassins de l Aquarena. Moyennes du 3 au 31 octobre "
            "2014 : p. 14 puissance thermique 166 kW, 117 MWh thermiques, 30 MWh "
            "electriques, COP 3,84 ; p. 16 EU entree 15,5 degC, sortie 12,5 degC, "
            "debit 26 m3/h ; p. 17 EG entree 9,5 degC, sortie 11,9 degC. Aucune "
            "serie horaire publiee (courbes seules). Concentration du glycol non "
            "lue dans ces pages."
        ),
    ),

'ashrae_hvac_systems_equipment_2008': Source(
        key='ashrae_hvac_systems_equipment_2008',
        title='ASHRAE Handbook-HVAC Systems and Equipment',
        author='ASHRAE',
        edition='2008 SI',
        year=2008,
        isbn='9781933742342',
        notes=(
            "Source primaire « équipements » du module AHU "
            "(BIBLIOGRAPHIE_REFERENCES.md). Ch.40 Evaporative Air-Cooling "
            "Equipment p.40.1-40.8 (pages PDF 674-681) : eq. (1) efficacite "
            "de saturation du direct, eq. (2) WBDE de l'indirect."
        ),
    ),
    'ashrae_dfdb_2016': Source(
        key='ashrae_dfdb_2016',
        title='ASHRAE Duct Fitting Database',
        author='ASHRAE',
        edition='2016',
        year=2016,
        available=False,
        notes=(
            "NON DETENUE. Produit logiciel distinct vers lequel l'edition 2021 "
            "du Handbook renvoie pour les coefficients de singularite. Un code "
            "de fitting cite par la 2021 mais absent des tables 2001 doit etre "
            "marque avec cette source et sa valeur NE DOIT PAS etre inventee."
        ),
    ),
    'ahri_540_2015': Source(
        key='ahri_540_2015',
        title=("Performance Rating of Positive Displacement Refrigerant Compressors "
               "and Compressor Units (version francaise)"),
        author='AHRI',
        edition='ANSI/AHRI Standard 540-2015 (SI/I-P)',
        year=2015,
        notes=("Polynome a dix coefficients eq. 1 (§ 5.2 p. 4), moindres carres "
               "§ 5.2.1, enveloppe Tableau 2 (SI) p. 6, criteres d'acceptation "
               "tableaux F1/F3/F4 et exemples F7.1/F7.2 p. 20-21, correction de "
               "surchauffe annexe D eq. D1 p. 16. Remplacee par AHRI 540-2020. "
               "Norme : pas de DOI."),
    ),
    'crane_tp410': Source(
        key='crane_tp410',
        title='Flow of Fluids Through Valves, Fittings and Pipe',
        author='Crane Co.',
        edition='Technical Paper No. 410, ed. 2009',
        year=2009,
        isbn='9781400527120',
        notes=(
            "Reference industrielle des K de vannes et raccords, f_T par diametre nominal. "
            "Unites US. f_T tabule p.A-27 (Sch 40, acier commercial propre, turbulence "
            "complete) ; les RUGOSITES ne sont PAS tabulees ici : la p.A-24 est un abaque "
            "log-log -- voir la cle rennels_2022. Corrige en 80-10 : l'annee declaree etait "
            "1988, l'exemplaire detenu porte (c)2010 pour l'edition 2009."
        ),
    ),
    'rennels_2022': Source(
        key='rennels_2022',
        title='Pipe Flow: A Practical and Comprehensive Guide',
        author='D. C. Rennels',
        edition='2e',
        year=2022,
        isbn='9781119756439',
        notes=(
            "Wiley, ISBN 978-1-119-75643-9. Ch.8 p.94 Table 8.1 : rugosites absolues de "
            "23 materiaux, en pouces, pieds ET millimetres -- source des rugosites de "
            "crane_data, Crane ne les tabulant pas. Ch.7 p.80 Table 7.1 : incertitudes "
            "3-sigma par type de composant. Ch.15 p.182 eq. 15.1 : K des coudes lisses "
            "(r/d >= 1, 0 a 180 deg). Fichier renomme le 05/12/2026 (il etait indexe "
            "'[xx]-0000-donald-c-rennels-inconnu.pdf')."
        ),
    ),
    'rennels_hudson_2012': Source(
        key='rennels_hudson_2012',
        title='Pipe Flow: A Practical and Comprehensive Guide',
        author='D. C. Rennels, H. M. Hudson',
        edition='1re',
        year=2012,
        isbn='9780470901021',
        notes=(
            "Wiley 2012, ISBN 978-0-470-90102-1 (page de copyright). 1re edition, "
            "scan sans couche texte (309 p.) : citer de preference la 2e edition "
            "(cle rennels_2022), dont le texte est extractible ; celle-ci sert a "
            "verifier une valeur reprise de l'edition 2012."
        ),
    ),
    'fisher_cvh_2001': Source(
        key='fisher_cvh_2001',
        title='Control Valve Handbook',
        author='Fisher Controls International / Emerson',
        edition='3e',
        year=2001,
        notes=(
            "Ch.5 << Control Valve Selection >> p.112-119 : procedure ISA de "
            "dimensionnement. p.112 table << Equation Constants >> (constantes N, "
            "pour un C exprime en Cv) ; p.113 Kv = 0,865 Cv et Av = 2,40e-5 Cv, "
            "facteur de geometrie Fp ; p.114-115 FF, FLP, q_max, dp_max et la "
            "distinction cavitation/flashing ; p.116-117 exemple resolu liquide "
            "en 3 iterations ; p.118-119 volet compressible (Fk, x, xT, Y, "
            "plancher 0,667). Couche texte propre. Source des valeurs de "
            "Hydraulic/control_valve.py (story 80-13)."
        ),
    ),
    'foo_2023_ceps': Source(
        key='foo_2023_ceps',
        title='Chemical Engineering Process Simulation',
        author='D. C. Y. Foo (ed.)',
        edition='2e (Elsevier), ISBN 978-0-323-90168-0',
        year=2023,
        isbn='9780323901680',
        notes=(
            "Ouvrage collectif : cas resolus par UniSim Design, Symmetry, "
            "SuperPro, Aspen Plus / HYSYS (VB86). Page du livre = page PDF - 25. "
            "Ex. 3.1 / Table 3.1 p. 66 (PR CH4/C2H6, kij) ; Fig. 6.6 p. 133 "
            "(debutaniseur, methode courte UniSim) ; Table 13.4 p. 290 (procede "
            "n-octane, Aspen HYSYS)."
        ),
    ),
    'peters_timmerhaus_1991': Source(
        key='peters_timmerhaus_1991',
        title='Plant Design and Economics for Chemical Engineers',
        author='M. S. Peters, K. D. Timmerhaus',
        edition='4th ed., McGraw-Hill, 1991',
        year=1991,
        isbn='0070496137',
        notes=(
            "Ch. 11 << Optimum design and design strategy >>, p. 363-365 : coût annuel "
            "d'une tuyauterie posée Cpipe = (1+F)·X·Di^n·KF (éq. 38), n = 1,5 pour l'acier "
            "Di >= 1 in et 1,0 en dessous ; valeurs << ordinary industrial conditions >> "
            "p. 365 : X = 0,74 $/ft (acier, 1 in), F = 1,4 (raccords et pose), KF = 0,20, "
            "prix de janvier 1990. Utilisé par PinchAnalysis.HEN.line_prices. "
            "Page imprimée = page PDF - 14."
        ),
    ),
    'turton_2018': Source(
        key='turton_2018',
        title='Analysis, Synthesis, and Design of Chemical Processes',
        author='R. Turton, J. A. Shaeiwitz, D. Bhattacharyya, W. B. Whiting',
        edition='5e (Prentice Hall / Pearson), ISBN 978-0-13-417740-3',
        year=2018,
        isbn='9780134177403',
        notes=(
            "Exemples resolus VB86 : ch. 8 couts des utilites (Ex. 8.5 froid R-152a, "
            "Ex. 8.6 vapeur HP/MP/LP), ch. 15 pincement (Ex. 15.2), ch. 19 conduites, "
            "pompes, NPSH (Ex. 19.4, 19.6, 19.17). Page imprimee = page PDF - 41."
        ),
    ),
    'luyben_chien_2010': Source(
        key='luyben_chien_2010',
        title='Design and Control of Distillation Systems for Separating Azeotropes',
        author='W. L. Luyben, I-L. Chien',
        edition='1re (Wiley-AIChE), ISBN 978-0-470-44862-5',
        year=2010,
        isbn='9780470448625',
        notes=(
            "Cas resolus par Aspen Plus RadFrac (VB86). Ch. 10 : distillation "
            "extractive IPA-eau au DMSO, NRTL Tables 10.1-10.2 p. 302 (coefficients "
            "de la Table 10.2 en K malgre l'en-tete en C), Fig. 10.14 p. 312. "
            "Page imprimee = page PDF - 19 au ch. 10."
        ),
    ),
    'haydary_2019': Source(
        key='haydary_2019',
        title='Chemical Process Design and Simulation: Aspen Plus and Aspen HYSYS Applications',
        author='J. Haydary',
        edition='1re (Wiley / AIChE)',
        year=2019,
        isbn='9781119089117',
        notes=(
            "Cas RESOLUS PAR ASPEN HYSYS et ASPEN PLUS (tableaux de resultats), "
            "valeurs de controle VB86. Example 6.1 p. 126-127 (PDF 160-161), "
            "Table 6.1 : flash HYSYS Peng-Robinson, C3/nC4/nC5/nC6 10/20/30/40 %, "
            "7 bar, V/F 0,2 -> 97,34 C. Table 6.2 : FLASH3 UNIQUAC (parametres "
            "estimes par UNIFAC, non publies)."
        ),
    ),
    'al_malah_2017': Source(
        key='al_malah_2017',
        title='Aspen Plus: Chemical Engineering Applications',
        author='K. I. M. Al-Malah',
        edition='1re (Wiley)',
        year=2017,
        isbn='9781119131236',
        notes=(
            "Cas RESOLUS PAR ASPEN PLUS (captures des resultats), valeurs de "
            "controle pour reproduire Aspen dans PyqtSimulator (VB86). Ch. 8 "
            "p. 229-247 (PDF 247-265) : eau 10 000 kg/h, 25 C, 2 atm, STEAMNBS ; "
            "vanne 1 Cv 103 a 50 %, F_L 0,83 (Fig. 8.17) ; tube 2,5 in sch. 40S, "
            "1 km, rugosite 4,572e-5 m, raccords visses (Fig. 8.7-8.8) ; "
            "resultats Fig. 8.13-8.18 et tableau de sensibilite Fig. 8.25. "
            "Ch. 10 : echangeur R-12 / ethylene glycol. Range en 600.11 "
            "par la loop bibliographie le 11/12/2026."
        ),
    ),
    'ansi_isa_75_01_01_2002': Source(
        key='ansi_isa_75_01_01_2002',
        title='Flow Equations for Sizing Control Valves',
        author='ANSI/ISA (IEC 60534-2-1 Mod)',
        edition='ANSI/ISA-75.01.01-2002',
        year=2002,
        notes=(
            "DETENUE MAIS IMAGE SEULE : 76 pages, aucune couche texte, filigrane "
            "IHS. available=True dit << detenu >>, PAS << lisible >>. "
            "SEULES 4 PAGES ONT ETE LUES (par rendu graphique, aucun moteur OCR "
            "n'etant installe) et sont donc citables : p.13 (symboles ; C = Flow "
            "coefficient (K_v, C_v), unite selon IEC 60534-1), p.17 (eq. 9 a 14b, "
            "critere de blocage x >= F_gamma.x_T, facteur 0,667), p.24 (eq. 35-36) "
            "et p.64 (Example 3, golden reproduit a 0,05 %, qui donne N9 = 2,46e1 "
            "a t_s = 0 C pour un C exprime en Kv). NE RIEN CITER D'AUTRE. "
            "Deux editions de retard : remplacee par -2007 puis -2012."
        ),
    ),
    'ansi_ashrae_111_2024': Source(
        key='ansi_ashrae_111_2024',
        title='Measurement, Testing, Adjusting and Balancing of Building HVAC Systems',
        author='ANSI/ASHRAE',
        edition='Standard 111-2024',
        year=2024,
        notes=(
            "⚠️ NE FOURNIT AUCUNE EQUATION : cadre une DEMARCHE de mesure, "
            "d'essai et d'equilibrage. Sa citation porte sur la methode, "
            "jamais sur une formule. Ce qu'elle apporte reellement : la "
            "tolerance de debit +/-10 % et le principe d'equilibrage "
            "proportionnel, deja exploites par la story 80-9."
        ),
    ),
    'ipmvp': Source(
        key='ipmvp',
        title=('International Performance Measurement and Verification '
               'Protocol'),
        author='EVO',
        edition='IPMVP',
        # year=0 : le millesime de l'exemplaire detenu n'a pas ete releve.
        year=0,
        notes=(
            "⚠️ NE FOURNIT AUCUNE EQUATION. Apporte les OPTIONS A/B/C/D de "
            "verification et la notion de PERIODE DE REFERENCE AJUSTEE -- un "
            "cadre de methode. Ne jamais ecrire qu'un calcul << vient de "
            "l'IPMVP >>."
        ),
    ),
    'nf_iso_50015': Source(
        key='nf_iso_50015',
        title=('Systemes de management de l\'energie - Mesure et verification '
               'de la performance energetique des organismes'),
        author='ISO / AFNOR',
        edition='NF ISO 50015:2015 (X 30-145)',
        year=2015,
        notes=(
            "Exigences de PLAN DE MESURAGE. Aucune equation. "
            "⚠️ LICENCE AFNOR NOMINATIVE : lecture interne uniquement, "
            "AUCUNE redistribution, et rien de son contenu ne part dans le "
            "wheel public -- contrairement aux tables de coefficients, dont "
            "l'embarquement a ete arbitre."
        ),
    ),
    'nf_en_17267': Source(
        key='nf_en_17267',
        title=('Plan de mesurage et de surveillance de la performance '
               'energetique - Conception et mise en oeuvre'),
        author='CEN / AFNOR',
        edition='NF EN 17267:2019 (X 30-147)',
        year=2019,
        notes=(
            "Exigences de plan de mesurage : ce sont elles qui donnent leur "
            "sens aux conditions d'ELIGIBILITE des fiches CEE (pas de "
            "collecte, historique, alarme, duree de vie) -- conditions que "
            "src/CEE/CEE.py ne verifie PAS, et qui restent hors code. "
            "Complement : FD X 30-148:2016. "
            "⚠️ LICENCE AFNOR NOMINATIVE (l'exemplaire detenu est estampille "
            "au nom d'un tiers) : lecture interne, aucune redistribution."
        ),
    ),
    'kemp_2007': Source(
        key='kemp_2007',
        title='Pinch Analysis and Process Integration',
        author='I. C. Kemp',
        edition='2e, Butterworth-Heinemann (IChemE User Guide)',
        year=2007,
        isbn='9780750682602',
        notes=(
            "415 p., couche texte exploitable. Reference du bloc de pincement "
            "CLASSIQUE de src/PinchAnalysis/ : intervalles de temperature "
            "decales, courbe composite grande, duties minimales, regles de "
            "placement des echangeurs de part et d'autre du pincement. "
            "⚠️ Ses prescriptions DIVERGENT de celles de yee_grossmann_1990, "
            "et ce n'est pas un defaut : voir la note de cette derniere cle."
        ),
    ),
    'yee_grossmann_1990': Source(
        key='yee_grossmann_1990',
        title=('Simultaneous optimization models for heat integration - II. '
               'Heat exchanger network synthesis'),
        author='T. F. Yee, I. E. Grossmann',
        edition='Computers chem. Engng 14(10):1165-1184',
        year=1990,
        doi='10.1016/0098-1354(90)85010-8',
        notes=(
            "Reference du bloc HEN_superstructure de src/PinchAnalysis/ "
            "(optimisation MINLP par superstructure etagee). "
            "Table 1 p.1171 : jeu de donnees de reference -- 4 flux, "
            "2 utilites, 2 coefficients d'echange, 2 fonctions de cout et "
            "epsilon ; les onze valeurs ont ete verifiees une a une. "
            "eq. (9) : approximation de la LMTD, attribuee par les auteurs a "
            "CHEN (1987) -- c'est exactement la forme employee par "
            "chen_lmtd(). "
            "🔴 p.1183 : les auteurs DEMONTRENT que les reseaux optimaux "
            "placent des echangeurs A TRAVERS le pincement, ce que "
            "l'heuristique du pincement classique (kemp_2007) interdit. Les "
            "deux blocs de PinchAnalysis divergent donc par CONSTRUCTION : "
            "ils repondent a deux questions differentes. Aligner l'un sur "
            "l'autre detruirait la validite de l'un des deux."
        ),
    ),
    'papoulias_grossmann_1983': Source(
        key='papoulias_grossmann_1983',
        title=('A structural optimization approach in process synthesis - II. '
               'Heat recovery networks'),
        author='S. A. Papoulias, I. E. Grossmann',
        edition='Computers & Chemical Engineering 7(6):707-721',
        year=1983,
        doi='10.1016/0098-1354(83)85023-6',
        notes=(
            "Source de PinchAnalysis.HEN.transshipment : modele de transbordement, "
            "(P1) LP utilites minimales, (RP1) appariements interdits, (P2) MILP "
            "nombre minimal d'unites par sous-reseau. Tables 1-3 p.715-717 : "
            "problemes 4SP1 (dTmin 10 C : 128 / 250 kW, 5 unites ; H2-C1 interdit : "
            "260 / 382 kW, 5 unites), 7SP4 (dTmin 20 F, combustible 8 390, eau "
            "6 618, pincement 430/410 F, 10 unites), 10SP1 (eau seule 1 877 kW, "
            "10 unites). Les quatre sont retrouves (test_papoulias_grossmann_1983.py). "
            "PDF a couche texte (OCR partiel des tables, valeurs recoupees par Q = FCp.dT)."
        ),
    ),
    'huang_2012': Source(
        key='huang_2012',
        title=('Heat exchanger network synthesis using a stagewise superstructure '
               'with non-isothermal mixing'),
        author='K. F. Huang, E. M. Al-mutairi, I. A. Karimi',
        edition='Chemical Engineering Science 73:30-43',
        year=2012,
        doi='10.1016/j.ces.2012.01.032',
        notes=(
            "Superstructure etagee a melange NON isotherme et bornes RELACHEES des "
            "branches (une branche chaude peut descendre sous la temperature finale "
            "de son parent) : option substream_bounds='huang2012' du sous-probleme "
            "de PinchAnalysis.HEN. Table 1 p.35 : donnees des Ex1-Ex5 (HEN/cases). "
            "Fig. 3-5 p.36 : reseaux publies, TAC 76 327 (Ex1), 95 643 (Ex2), "
            "128 169 (Ex3, K=3) ; Ex4 571 657 (K=5) ; Ex5 5 617 431 (K=5). "
            "Couts d'echangeur NON annualises (facteur 1)."
        ),
    ),
    'toffolo_2009': Source(
        key='toffolo_2009',
        title=('The synthesis of cost optimal heat exchanger networks with '
               'unconstrained topology'),
        author='A. Toffolo',
        edition='Applied Thermal Engineering 29(17-18):3518, doi:10.1016/j.applthermaleng.2009.06.009',
        year=2009,
        doi='10.1016/j.applthermaleng.2009.06.009',
        notes=(
            "Manuscrit accepte (HAL hal-00573477, 41 p.), pagination differente de "
            "la version editeur. Reseaux de topologie LIBRE (echangeurs en serie "
            "dans une branche), hors superstructure etagee. Tables 1-4 et Fig. 7-8 : "
            "4SP (82 363 $/an, 5 unites) et 6SP (573,2 k$/an, 8 unites) rechiffres "
            "par PinchAnalysis.HEN.network_tac (HEN/cases/toffolo2009_*.json). "
            "L'algorithme lui-meme (GA sur graphe + NLP sur les cycles independants) "
            "n'est PAS implemente."
        ),
    ),
    'rathjens_fieg_2019': Source(
        key='rathjens_fieg_2019',
        title='Cost-Optimal Heat Exchanger Network Synthesis Based on a Flexible Cost Functions Framework',
        author='M. Rathjens, G. Fieg',
        edition='Energies 12(5):784, doi:10.3390/en12050784',
        year=2019,
        # Sans chemin : PDF detenu HORS bibliotheque (depot Formation---Solveur-MINLP,
        # article/rathjens2019.pdf, 18 p.). Le registre NOMME sa source.
        notes=(
            "Benchmark AVEC IMPLANTATION de PinchAnalysis.HEN : 10SP1 (Table 1 p.7), "
            "coordonnees (Table 3 p.9, d'apres Pouransari & Marechal 2014), distance "
            "Manhattan aller-retour (Eq. 24), cout de tuyauterie par appariement "
            "L.(-0,174 W^2 + 17,773 W + 27,426), W = min des debits thermiques de la "
            "branche (Eq. 22), W de l'utilite froide pour un refroidisseur (Eq. 23), "
            "annualise sur un an. Ex1b : reseau Fig. 3a, TAC 68 476 $/an "
            "(cas HEN/cases/rathjens2019_10sp1.json, modele cost_model='rathjens2019')."
        ),
    ),
    'caballero_2021': Source(
        key='caballero_2021',
        title='A Novel Sequential Approach for the Design of Heat Exchanger Networks',
        author='J. A. Caballero, L. V. Pavao, C. B. B. Costa, M. A. S. S. Ravagnani',
        edition='Front. Chem. Eng. 3:733186, doi:10.3389/fceng.2021.733186',
        year=2021,
        # Sans chemin : PDF detenu HORS bibliotheque (Formation---Solveur-MINLP,
        # article/fceng-03-733186-1.pdf).
        notes=(
            "Table 1 : 15 problemes de reference de la litterature HEN. Exemple 6 (H4 C5, "
            "Linnhoff & Ahmad 1990 = cas yang2025_ex3) : 2 891 064 $/an, meilleur connu "
            "avant lui 2 892 924 (Rathjens & Fieg 2020). Comparaison de litterature du cas."
        ),
    ),
    'na_2015': Source(
        key='na_2015',
        title='Simultaneous synthesis of a heat exchanger network with multiple utilities using utility substages',
        author='J. Na, J. Jung, C. Park, C. Han',
        edition='Comput. Chem. Eng. 79:70-79, doi:10.1016/j.compchemeng.2015.04.005',
        year=2015,
        # Sans chemin : PDF detenu HORS bibliotheque (Formation---Solveur-MINLP, article/na2015.pdf).
        notes="Table 4 : comparaison de litterature des cas yang2025_ex1 (96 076) et yang2025_ex2 (1 120 619).",
    ),
    'zamora_2020': Source(
        key='zamora_2020',
        title='Optimization and utilities relocation approach for the improvement of heat exchanger network designs',
        author='J. M. Zamora, M. G. Hidalgo-Munoz, L. E. Pedroza-Robles, R. I. Nunez-Serna',
        edition='Chem. Eng. Res. Des. 156:209-225, doi:10.1016/j.cherd.2020.01.024',
        year=2020,
        # Sans chemin : PDF detenu HORS bibliotheque (Formation---Solveur-MINLP, article/zamora2020.pdf).
        notes="Exemple 3 (H4 C5, Linnhoff & Ahmad 1990) : 2 892 406,66 $/an, comparaison du cas yang2025_ex3.",
    ),
    'souza_2016': Source(
        key='souza_2016',
        title='Synthesis of heat exchanger network considering pressure drop and layout of equipment exchanging heat',
        author='R. D. Souza, S. Khanam, B. Mohanty',
        edition='Energy 101:484-495, doi:10.1016/j.energy.2016.02.040',
        year=2016,
        # Sans chemin : PDF detenu HORS bibliotheque (Formation---Solveur-MINLP,
        # article/souza2016.pdf).
        notes=(
            "Benchmark AVEC IMPLANTATION de PinchAnalysis.HEN (cas souza2016_4sp, "
            "cost_model='souza2016') : Tables 1-3 (donnees), 4-6 (implantation, "
            "collecteur d'utilites a 15 m), 7 (distance Manhattan et cout de tuyau par "
            "echangeur), 8 (facteurs d'ecoulement), 14 et 16 (configuration A : TAC "
            "468 249 $). Perte de charge dans les echangeurs (Eq. 1-4) non codee."
        ),
    ),
    'pouransari_marechal_2014': Source(
        key='pouransari_marechal_2014',
        title=('Heat exchanger network design of large-scale industrial site with '
               'layout inspired constraints'),
        author='N. Pouransari, F. Marechal',
        edition='Computers & Chemical Engineering 71:426-445, doi:10.1016/j.compchemeng.2014.09.012',
        year=2014,
        # Sans chemin : PDF detenu HORS bibliotheque (Formation---Solveur-MINLP,
        # article/pouransari2014.pdf).
        notes=("Coordonnees cartesiennes arbitraires ajoutees au 10SP1, reprises par "
               "Rathjens & Fieg 2019 (Table 3)."),
    ),
    'yang_2025': Source(
        key='yang_2025',
        title=('A hybrid algorithm framework for heat exchanger networks '
               'synthesis considering the optimal locations of multiple utilities'),
        author='L. Yang, Z. Yang, N. Akram, C. Chang, W. Mo, W. Shen, N. Zhang, R. Smith',
        edition='Chemical Engineering Science 301:120732, doi:10.1016/j.ces.2024.120732',
        year=2025,
        # Sans chemin : PDF detenu HORS bibliotheque (15 p., resultats extraits le
        # 30/05/2026 dans docs/yang-2025-results-extracted.md du depot
        # Formation---Solveur-MINLP). Le registre NOMME sa source.
        notes=(
            "Methode de reference de PinchAnalysis.HEN.solve_yang2025 : "
            "superstructure etagee ETENDUE (utilites intermediaires), GA sur la "
            "topologie encodee en HEV + sous-probleme non isotherme (IPOPT), "
            "ensembles de faisabilite HCP/HCU/HUC (Eqs 1-3), TAC Eq. 42 en "
            "moyenne de Chen, aires PUBLIEES en LMTD exacte (Eq. 43). "
            "Cas embarques (HEN/cases) : Table 3 (Ex1, 96 041 $/an), Table 5 et "
            "Fig. 6 (Ex2, 1 116 852 $/an -- retrouve a 1 116 853,1 par le "
            "reseau publie, test_hen_yang2025_layout.py), Table 7 (Ex3), Ex4 "
            "(1 392 699 $/an). Les appariements chaud-froid ne sont pas "
            "tabules : reconstruits depuis les grilles des Fig. 5-8."
        ),
    ),
    'hadid_bouyahiaoui_2026_layout': Source(
        key='hadid_bouyahiaoui_2026_layout',
        title=("Synthese de reseaux d'echangeurs de chaleur tenant compte de "
               "l'implantation (article en redaction)"),
        author='Z. Hadid, Z. Bouyahiaoui',
        edition='manuscrit, depot Formation---Solveur-MINLP, article/Article-2026-layout',
        year=2026,
        notes=(
            "Methode de PinchAnalysis.HEN.solve_layout_aware : cadre de yang_2025 "
            "dont le fitness du GA recoit le cout d'implantation -- longueur "
            "2(|dx|+|dy|+|dz|) (Manhattan aller-retour), DN a vitesse cible, "
            "pompage (Darcy-Weisbach + Colebrook), deperditions des lignes. "
            "Controle de reduction : implantation nulle => optimum de Yang. "
            "Non publie : a mettre a jour (revue, DOI) a la parution."
        ),
    ),
    'ti_b4313': Source(
        key='ti_b4313',
        title=('Pompes centrifuges, helico-centrifuges et axiales : '
               'cavitation'),
        author='J.-F. Lapray',
        edition="Techniques de l'Ingenieur, traite Genie mecanique, B 4 313",
        year=1994,
        notes=(
            "20 p., PDF NATIF d'editeur (FrameMaker+SGML) a couche texte "
            "propre. p.4 : << Les courbes de cavitation d'une pompe ne "
            "peuvent etre obtenues [...] qu'exclusivement par la voie "
            "experimentale >> -- le NPSH requis est une DONNEE CONSTRUCTEUR, "
            "jamais un calcul. p.3 : la designation << (NPSH)req >> est dite "
            "IMPROPRE, et huit criteres distincts de definition du NPSH sont "
            "recenses ; ce que publient les catalogues est le (NPSH)_C, a 3 % "
            "de chute de hauteur totale d'elevation. "
            "NUANCE RELEVEE PAR LA BOUCLE OCR : l'article donne bien une "
            "correlation d'ESTIMATION du (NPSH)_C = (c1^2 + lambda_d.w1^2)/2g "
            "avec lambda_d de 0,16 a 0,21, mais valable seulement << dans la "
            "zone du debit de calcul de l'entree de la roue >>. NON "
            "implementee par 80-16 : le garde-fou de la story interdit de "
            "produire un NPSH requis, et le (NPSH)_C EST ce que les "
            "catalogues appellent ainsi."
        ),
    ),
    'wang_cluett_2000': Source(
        key='wang_cluett_2000',
        title='From Plant Data to Process Control: Ideas for process identification and PID design',
        author='L. Wang, W. R. Cluett',
        edition='Taylor & Francis, Londres (Systems and Control Series)',
        year=2000,
        isbn='0748407014',
        notes=(
            "ch.8 §8.2 p.204, eq. (8.5)-(8.6) : moindres carres recursifs "
            "(d'apres Goodwin & Sin 1984) pour estimer en ligne les parametres "
            "d'un modele de procede a partir des donnees entree/sortie. "
            "L'ouvrage NE donne PAS de facteur d'oubli : la ponderation "
            "exponentielle de `Signals.AdaptivePIDController` est un reglage "
            "declare, pas une valeur citee. Source de l'estimateur en ligne "
            "du PID adaptatif ; la loi de recalage des gains vient d'ASHRAE "
            "Fundamentals 2021 ch.7."
        ),
    ),
    'petitjean_2000_balancing': Source(
        key='petitjean_2000_balancing',
        title='Balancing of Distribution Systems (TA Hydronics Manual No. 2)',
        author='R. Petitjean',
        edition='2e ed., Tour & Andersson Hydronics AB, Ljung',
        year=2000,
        # Sans chemin : manuel constructeur en diffusion libre, detenu hors
        # bibliotheque (72 p., PDF natif lu le 12/11/2026). Le registre NOMME
        # sa source, il ne la distribue pas.
        notes=(
            "p.13 << What is optimum balancing? >> : l'optimum est obtenu "
            "quand les vannes d'equilibrage des terminaux prennent la plus "
            "petite perte de charge possible (<< at least 3 kPa to allow "
            "precise flow measurement >>), tout l'exces etant pris par la "
            "Partner valve, qui revele le surdimensionnement de la pompe. "
            "p.19 §5.3 : dp_R = max(3 kPa, perte de la vanne grande ouverte "
            "au debit de calcul) ; Kv = 5,8 x q (m3/h) pour 3 kPa. "
            "p.26-30 ch.6 : methode << TA Balance >> programmee dans "
            "l'instrument CBI -- mesures de debit et de pression differentielle "
            "vanne fermee, puis calcul des reglages ; le circuit defavorise "
            "(index circuit) recoit la perte minimale. p.29 : avec une pompe "
            "a vitesse variable, la vanne principale n'est pas necessaire. "
            "Source de `Hydraulic.TAValveOptim`. Le manuel ne donne PAS "
            "l'algorithme interne de l'instrument, seulement sa procedure et "
            "son critere."
        ),
    ),
    'fridmann_1999_equilibrage': Source(
        key='fridmann_1999_equilibrage',
        title='Equilibrage des reseaux de distribution',
        author='P. Fridmann',
        edition="Techniques de l'Ingenieur, traite Genie energetique, BE 9 200",
        year=1999,
        notes=(
            "31 p., PDF natif d'editeur, couche texte propre (formules "
            "degradees a l'extraction). Lu le 12/11/2026. "
            "p.19, encadre << Methode de reglage reference discret >> : "
            "rapport de debit Rd = debit mesure / debit theorique necessaire "
            "(eq. 33) ; la colonne defavorisee est celle du plus petit Rd, "
            "elle reste en ouverture MAXIMALE et sert de reference ; chaque "
            "autre colonne est reglee au MEME rapport de debit. Colonnes "
            "equilibrees si les Rd sont egaux a +/- 5 % du rapport moyen ; "
            "si le rapport moyen (eq. 34, somme des debits mesures / somme "
            "des debits souhaites) est < 0,9 ou > 1,10, ajuster la pompe "
            "et/ou l'organe de tete. p.21-22 §2.3.5.3 : variante ou l'organe "
            "de tete maintient Rd = 1 dans la colonne de reference ; "
            "impossible quand << l'installation mal dimensionnee ne permet "
            "plus d'obtenir un rapport de debit unitaire dans la colonne "
            "defavorisee (organe de tete grand ouvert) >>. "
            "Source du critere `proportional` de `Hydraulic.TAValveOptim`."
        ),
    ),
    'ksb_etanorm_1311_45': Source(
        key='ksb_etanorm_1311_45',
        title=('Courbier 50 Hz -- Etanorm, Etanorm SYT, Etanorm V, Etabloc, '
               'Etabloc SYT, Etanorm-R, Etanorm-RSY'),
        author='KSB SE & Co. KGaA',
        edition='livret de courbes 1311.45/12-FR, Frankenthal',
        year=2025,
        # Sans chemin : catalogue constructeur en diffusion libre, detenu
        # hors bibliotheque. Le registre NOMME sa source, il ne la distribue
        # pas (le document interdit d'ailleurs sa reproduction, p.2).
        notes=(
            "208 p., PDF NATIF : les courbes sont des TRACES VECTORIELS, "
            "releves par leurs coordonnees et non a l'oeil (10/11/2026). "
            "p.4 << Generalites >> : courbes selon ISO 9906 classe 3B ; les "
            "valeurs NPSH << correspondent a une chute de 3 % de la hauteur "
            "manometrique >> -- c'est le (NPSH)_C de TI B 4 313, confirme par "
            "un constructeur ; elles ne sont PAS fournies en dessous de "
            "0,3 x Qopt ; hauteurs et puissances valables pour "
            "rho = 1,0 kg/dm3 et une viscosite <= 20 mm2/s. "
            "p.93 : Etanorm 150-125-315, n = 1450 t/min, feuille "
            "K1311.454/52/2 -- six diametres de roue (270 a 334 mm), UNE "
            "seule courbe NPSH pour les six, tracee de 34,5 a 351,6 m3/h. "
            "Controle du releve : le rendement recalcule rho.g.Q.H/P sur la "
            "roue de 334 mm culmine a 84,66 % pour 84,6 % imprime. "
            "⚠️ Les tolerances de la classe 3B ne sont PAS reprises : "
            "ISO 9906 n'est pas detenue (voir 'iso_9906')."
        ),
    ),
    'ti_b4402': Source(
        key='ti_b4402',
        title='Caracteristiques et similitude des turbomachines hydrauliques',
        author='A. L. Jaumotte, P. Decock et al.',
        edition="Techniques de l'Ingenieur, traite Genie mecanique, B 4 402",
        year=1991,
        notes=(
            "PDF natif d'editeur, couche texte propre. p.7 : theoreme de "
            "Rateau -- a ouverture constante, q_V ~ omega, E ~ omega^2, "
            "P_i ~ omega^3, ouverture et rendement interne INVARIANTS. Deux "
            "precisions de la source : c'est la RECIPROQUE qui constitue le "
            "theoreme (on part de l'ouverture constante), et il est EMPIRIQUE "
            "-- << ne peut etre demontre sans le secours de l'experience >>. "
            "p.7 aussi : un changement de fluide ne modifie ni q_V, ni E, ni "
            "eta_i, et agit sur la SEULE puissance interne, proportionnellement "
            "a rho. "
            "p.11 section 7.3 : LA CAVITATION INVALIDE LES LOIS DE SIMILITUDE "
            "-- borne d'emploi decisive, qui couple cavitation et transposition. "
            "p.11 section 8.1 : deux notions portent le nom de vitesse "
            "specifique ; les auteurs qualifient l'usage du nombre de tours "
            "specifique de << tradition regrettable >> et recommandent le "
            "coefficient sans dimension."
        ),
    ),
    'kotas_1995': Source(
        key='kotas_1995',
        title='The Exergy Method of Thermal Plant Analysis',
        author='T. J. Kotas',
        edition='Krieger (reimpression 1995), 1re ed. Butterworths 1985',
        year=1995,
        isbn='0894649418',
        notes=(
            "352 p. SOURCE PRIMAIRE du module ThermodynamicCycles/Exergy/. "
            "⚠️ SCAN SANS COUCHE TEXTE, en 2 pages livre par page PDF : "
            "aucune extraction automatique n'est possible, tout ce qui suit "
            "a ete relu VISUELLEMENT sur rendu d'image. "
            "Correspondance : page PDF n = pages livre (66 + 2(n-44)) et "
            "(67 + 2(n-44)). "
            "p.38-39 (ch.2.4) : exergie physique. eq.(2.9) "
            "eps_ph = (h - T0.s) - (h0 - T0.s0) ; eq.(2.10) fonction exergie "
            "beta = h - T0.s ; eq.(2.12) une DIFFERENCE d'exergie physique "
            "ne fait intervenir que T0 -- P0 ne fixe que le zero. "
            "p.38 : l'etat frontiere entre exergie physique et exergie "
            "CHIMIQUE est l'etat ambiant (T0, P0) ; les deux se calculent "
            "separement. "
            "p.63 (ch.3.2) : bilan de region de controle en regime permanent "
            "eq.(3.9) E_i + E_Q = E_e + W_x + I ; eq.(3.12) "
            "E_Q = somme[Q_r.(T_r - T0)/T_r]. Precision decisive pour le "
            "perimetre du module : pour les procedes physiques SANS echange "
            "de matiere avec l'ambiance, l'exergie chimique et le terme "
            "(h0 - T0.s0) S'ELIMINENT du bilan. "
            "p.72-73 (ch.3.4) : rendement rationnel. eq.(3.35) "
            "somme(dE_IN) = somme(dE_OUT) + I ; eq.(3.36) I >= 0 ; "
            "eq.(3.38) psi = somme(dE_OUT)/somme(dE_IN) ; eq.(3.39) "
            "psi = 1 - I/somme(dE_IN). "
            "🔴 p.73 : psi N'EST PAS DEDUCTIBLE DU BILAN. Les transferts "
            "doivent etre repartis entre la sortie << desired output >> et "
            "l'entree << necessary input >>, ce qui depend de l'INTENTION du "
            "concepteur. Kotas ajoute qu'aucun terme du bilan ne peut rester "
            "hors de l'une ou l'autre. C'est pourquoi ControlRegion EXIGE "
            "set_product() et refuse de deviner. "
            "🔴 p.112 : un procede PUREMENT DISSIPATIF (laminage de reglage, "
            "perte de charge) n'a PAS de rendement rationnel. Le meme "
            "laminage sous l'ambiance, produisant un effet frigorifique, en "
            "a un et tres eleve (jusqu'a 98 % selon Brodyanskii). Le "
            "rendement depend donc de l'usage, pas de l'organe. "
            "p.74 : eq.(3.41) defaut d'efficacite delta_i = I_i/somme(dE_IN) "
            "-- le denominateur est le combustible de TOUTE l'installation, "
            "pas du composant ; eq.(3.42) 1 = psi + somme(delta_i), base de "
            "la representation picturale ; eq.(3.43) irreversibilites "
            "relatives I_i/I, recommandees pour les installations << which "
            "have no useful output expressible in terms of exergy, eg a "
            "drying plant >>. "
            "p.109 (note de bas de page) : decomposition eps = eps_dT + "
            "eps_dP. eps_dT est NULLE en tout point de l'isotherme T0 et "
            "eps_dP est CONSTANTE sur une isobare -- les deux proprietes qui "
            "definissent la scission et que les tests verifient. "
            "p.115 (ch.4.2) : compresseur adiabatique -- eq.(4.44) "
            "psi = (eps_2 - eps_1)/w_c ; eq.(4.46) "
            "psi = 1 - T0.(s2 - s1)/(h2 - h1) ; eq.(4.48) i = T0.(s2 - s1). "
            "eq.(4.46) est la forme fermee sur laquelle le test valide la "
            "machinerie generique de ControlRegion. "
            "p.62-63 : exemple chiffre publie (vapeur 10 bar, 200->300 degC, "
            "m = 0,1 kg, T0 = 290 K) donnant I = 2,02 kJ pour T_r = 620 K et "
            "3,20 kJ pour T_r = 700 K -- jeu de validation de exergy_of_heat "
            "et de Gouy-Stodola."
        ),
    ),
    'lallemand_2007': Source(
        key='lallemand_2007',
        title='Energie, exergie, economie, thermo-economie',
        author='A. Lallemand',
        edition=('Journees Internationales de Thermique, Albi, 28-30 aout '
                 '2007 ; HAL-00189701'),
        year=2007,
        notes=(
            "31 p., PDF natif, couche texte propre. Contrepartie FRANCOPHONE "
            "de kotas_1995 : meme appareil, vocabulaire francais, ce qui "
            "fixe la terminologie des docstrings du module Exergy "
            "(exergie flux / exergie matiere, milieu ambiant, diagramme de "
            "Sankey). "
            "section 2.1 : definition retenue de l'exergie -- << mesure du "
            "potentiel de production (ou de reception) d'un travail maximal "
            "(ou minimal) par le supersysteme [...] qui permettra a cette "
            "quantite de matiere d'etre ramenee de son etat initial a un "
            "etat d'equilibre inerte avec le milieu ambiant >>. "
            "section 2.2 : les energies << nobles >> (mecanique, electrique) "
            "sont INTEGRALEMENT de l'exergie ; l'energie thermique ne l'est "
            "jamais, faute de source froide a temperature absolue nulle. "
            "C'est la justification du traitement asymetrique travail/chaleur "
            "dans ControlRegion (add_work_* sans facteur, add_heat avec "
            "facteur de Carnot). "
            "Traite aussi cogeneration, machines frigorifiques, turbines a "
            "gaz et optimisation exergo-economique -- NON implementes."
        ),
    ),
    'ti_b4220': Source(
        key='ti_b4220',
        title='Compresseurs volumetriques',
        author='T. Destoop',
        edition="Techniques de l'Ingenieur, traite Genie mecanique, B 4 220",
        year=1989,
        notes=(
            "29 p., PDF natif d'editeur (FrameMaker+SGML), couche texte "
            "propre mais FORMULES DEGRADEES a l'extraction : elles ont ete "
            "relues et re-derivees, pas copiees. "
            "SOURCE DU MODELE DE Compressor/VolumetricCompressor.py. "
            "section 2.1 << Fonction compression >>, fig. 24 : cycle "
            "theorique d'une machine A TAUX DE COMPRESSION FIXE. Le rapport "
            "de volume interne Rv = V1/V2 est << un rapport fixe pour une "
            "construction donnee >> ; la pression de fin de compression "
            "interne p2 = p1.Rv^k est donc DONNEE PAR CONSTRUCTION et non "
            "par le reseau aval. Travail indique : "
            "Wi = integrale(-p dV) + pr.V2 - p1.V1, soit apres substitution "
            "Wi = p1.V1/(k-1) . [Rv^(k-1) + (k-1).Rc/Rv - k] avec Rc = pr/p1. "
            "Travail de reference : Wi* = k.p1.V1/(k-1) . [Rc^((k-1)/k) - 1]. "
            "fig. 25 : eta_th = Wi*/Wi passe par un maximum EGAL A 1 pour "
            "Rc = Rv^k, et est STRICTEMENT INFERIEUR A 1 ailleurs. "
            "🔴 CONSEQUENCE POUR LA BIBLIOTHEQUE : la perte par "
            "sous/surcompression n'est pas un defaut de fabrication, c'est "
            "une perte de CONSTRUCTION qui varie avec le point de "
            "fonctionnement. Un rendement isentropique constant ne peut pas "
            "la representer. C'est pourquoi le composant expose Rv, P_i et "
            "eta_th separement de epsilon_s. "
            "NUANCE : la formule fermee ci-dessus suppose k constant (gaz "
            "parfait). Le composant ne l'emploie PAS telle quelle : il "
            "inverse (s, v) sur l'equation d'etat reelle, ce qui redonne "
            "exactement le meme resultat pour un gaz parfait mais reste "
            "valable pour un frigorigene, ou k varie le long de la "
            "compression. La formule de Destoop sert de verification. "
            "section 2.2.3 : une machine A CLAPETS est dite << a taux de "
            "compression variable >> et s'auto-adapte au reseau -- c'est le "
            "cas Rv=None du composant, et la seule configuration ou le "
            "modele isentropique direct d'origine etait justifie."
        ),
    ),
    'atlas_copco_2015': Source(
        key='atlas_copco_2015',
        title='Compressed Air Manual',
        author='Atlas Copco Airpower NV',
        edition='8th edition',
        year=2015,
        isbn='9789081535809',
        notes=(
            "DETENU, 146 p., couche texte lisible (pages imprimees = PDF - 2). "
            "SOURCE DES SECHEURS D'AIR (ThermodynamicCycles/AirDryer, 22/12/2026). "
            "p.44 § 2.4.1 : 200 l/s a 7 bar, air a 20 C et 80 % -> ~10 l/h d'eau ; "
            "PDP +2 C a 7 bar = -23 C a pression atmospherique. "
            "p.46 § 2.4.1.2 : secheur frigorifique, PDP +2 a +10 C, rechauffage par "
            "echange air entrant/air sortant. p.48 § 2.4.1.5 : adsorption, PDP typique "
            "-40 C ; purge sans chauffage 15-20 % de la capacite nominale a 7 bar(e), "
            "purge chauffee ~8 % et 25 % d'energie en moins, soufflante 40 % en moins. "
            "p.49 : secheur HOC a tambour, 120 W pour 1000 l/s. p.73 fig. 3:10 : "
            "classes de point de rosee de l'ISO 8573-1:2010 (norme non detenue, table "
            "reproduite). § 5 p.114-118 : exemple de dimensionnement (compresseur "
            "162 kW pour 450 l/s, secheur 5,1 kW et 14,1 kW rejetes, perte de charge "
            "0,09 bar ; § 5.4.1 p.118 : 7,6 g/s de condensats)."
        ),
    ),
    'stosic_2005': Source(
        key='stosic_2005',
        title=('Screw Compressors: Mathematical Modelling '
               'and Performance Calculation'),
        author='N. Stosic, I. K. Smith, A. Kovacevic',
        edition='Springer, ISBN 3-540-24275-9',
        year=2005,
        isbn='9783540242758',
        notes=(
            "144 p., PDF natif, couche texte propre. Reference du "
            "COMPORTEMENT REEL d'un compresseur a vis ; sert de garde-fou a "
            "Compressor/VolumetricCompressor.py, PAS de source de formule "
            "fermee -- l'ouvrage resout un modele 1D differentiel "
            "(Runge-Kutta 4) sur l'angle de rotation, hors de portee d'un "
            "modele de composant en regime permanent. "
            "ch.3.1.3 p.54 : cinq chemins de fuite distincts sont "
            "identifies (lignes d'etancheite de tete avant/arriere, "
            "frontale, interlobe, plus l'aire de blow-hole) ; le debit de "
            "fuite suit m = A.sqrt((p2^2-p1^2)/(a^2.(zeta+2.ln(p2/p1)))). "
            "ch.3.2 p.60 : << les effets des fuites, de l'echange thermique "
            "et de la retention de gaz sont TOUS inclus dans le coefficient "
            "de rendement volumetrique >>. "
            "🔴 C'est la justification EXPLICITE de laisser epsilon_v en "
            "donnee d'entree : le calculer demanderait la geometrie des jeux "
            "(longueur de ligne d'etancheite, largeur de jeu, zeta), qui "
            "n'appartient pas a un modele de composant. Le fabriquer serait "
            "produire un coefficient sans source. "
            "ch.3.4 p.70 et ch.4 p.82 : le rapport volumetrique interne est "
            "un PARAMETRE D'OPTIMISATION du carter ; valeurs optimisees "
            "publiees pour un 102 mm : Rv = 2,2 en air sec (7560 tr/min) et "
            "Rv = 4,1 en injection d'huile (4020 tr/min) -- ordres de "
            "grandeur utiles pour parametrer le composant. "
            "ch.1.3 p.10 : plage d'emploi -- rapport de pression jusqu'a 3,5 "
            "par etage a sec et 15 en injection d'huile, rendement "
            "volumetrique > 90 % en air injecte d'huile."
        ),
    ),
    'hanlon_2001': Source(
        key='hanlon_2001',
        title='Compressor Handbook',
        author='P. C. Hanlon (ed.), D. Woollatt, F. Heidrich',
        edition='McGraw-Hill',
        year=2001,
        isbn='0070260052',
        notes=(
            "755 p. Confirmation INDEPENDANTE du mecanisme modelise par "
            "ti_b4220, en mots plutot qu'en equations. "
            "ch.2.1.1 p.2.1 : les machines a lumieres fixes << are designed "
            "to operate at a fixed volume ratio [...] As the ratio varies "
            "from this value, the compressor efficiency will be less than "
            "the optimum >>. Distingue aussi les machines a clapets ou a "
            "tiroir, << optimized at any pressure ratio >>. "
            "ch.2.3.1 p.2.23-2.24 : lumiere trop precoce -> le gaz aval "
            "reflue dans la rainure et degrade le RENDEMENT VOLUMETRIQUE ; "
            "lumiere trop tardive -> surcompression, qui << wastes power >> "
            "et se lit sur le RENDEMENT ISENTROPIQUE. Les deux effets sont "
            "donc portes par deux grandeurs differentes. "
            "ch.2.3.2 p.2.24 : machine injectee -- P = m_gaz.dh_gaz + "
            "m_huile.dh_huile ; l'injection reduit le volume utile (donc le "
            "debit) mais rapproche la compression de l'isotherme. NON "
            "implemente : le composant est adiabatique et sec."
        ),
    ),
    'karassik_2008': Source(
        key='karassik_2008',
        title='Pump Handbook',
        author='I. J. Karassik et al.',
        edition='4e, McGraw-Hill',
        year=2008,
        notes=(
            "p.158 : les hypotheses des lois d'affinite appliquees au ROGNAGE "
            "DE ROUE sont << rarely if ever fulfilled in practice >>. Variation "
            "de vitesse et rognage sont deux transformations DISTINCTES : le "
            "theoreme de Rateau de B 4 402 porte sur une machine a vitesse "
            "variable et ne dit rien du rognage. "
            "⚠️ OCR DEGRADE : toute valeur reprise de cet ouvrage doit etre "
            "relue VISUELLEMENT sur un rendu de page, jamais extraite de la "
            "couche texte -- meme situation materielle que Crane (cf. 80-12, "
            "substitution systematique 5 -> S)."
        ),
    ),
    'hadid_2012': Source(
        key='hadid_2012',
        title=("Gazeification du GNL par cycle de Brayton associe a une "
               "boucle caloportrice et une pompe a chaleur"),
        author='Z. Hadid',
        edition=('These de doctorat, Ecole Nationale Superieure des Mines '
                 'de Paris (MINES ParisTech)'),
        year=2012,
        available=True,
        notes=(
            "DETENUE : these complete (172 pages) en acces libre sur HAL "
            "tel-01674498, https://pastel.hal.science/tel-01674498v1, copie "
            "locale dans la bibliotheque (rayon 300.41, rangee le 05/12/2026). "
            "Lue le 03/12/2026.\n"
            "VALIDATIONS PUBLIEES DANS LA THESE : (1) croissance de givre sur "
            "PLAQUE PLANE, ch.2 section 5.2.4 p.86-87, figures 2.18 a 2.21, "
            "confrontee aux mesures experimentales de Sahin (1994) et aux "
            "modeles de Cheng & Cheng (2001), Jones & Parker (1975), Sherif et "
            "al. (1993) ; plaque d'aluminium de 1,27 cm d'epaisseur, 50,6 x "
            "30,4 cm. (2) VALIDATION EXPERIMENTALE D'ECHANGEUR avec givrage, "
            "maquettes M01P3 a M04P3, 60 essais (Tableau 2.2) : flux sensible "
            "+-8 %, masse de givre +-15 %, flux total +-12 %. "
            "CORRELATIONS NOUVELLES issues de ces essais : Briggs-Young recalee "
            "givrage (eq. 2.91), fonction de Lewis recalee (eq. 2.90), facteur "
            "de sursaturation (eq. 2.89), Vampola modifiee (eq. 2.92), Nusselt "
            "interne (eq. 2.87/2.88), diametre hydraulique Vampola (eq. 2.79), "
            "Briggs-Young sec (eq. 2.83), Robinson-Briggs (eq. 2.84/2.85). "
            "Aerorefrigerants : les echangeurs etudies sont ceux des "
            "vaporiseurs de GNL en condition de givrage."
        ),
    ),
    'hadid_formation_traitement_air': Source(
        key='hadid_formation_traitement_air',
        title="Traitement d'air - bonnes pratiques (support de formation)",
        author='Z. Hadid',
        edition='support de formation, 43 diapositives',
        year=0,
        notes=(
            "SOURCE SECONDAIRE des classes de filtres : les normes elles-memes "
            "(EN 779:2012, ISO 16890, EN 1822) ne sont pas detenues. "
            "p.28 : correspondance EN 779-2012 (G2 a F9) <-> ISO 16890 "
            "(Grossier, ePM10, ePM2,5, ePM1), plages d'efficacite. "
            "p.29 : classification EN 1822 E10 a U17, valeurs integrales et "
            "locales MPPS (efficacite, penetration, coefficient d'epuration). "
            "p.30 : frequences de changement indicatives ; p.31 : dP limite "
            "constructeur 'max 2x dP nominal'. "
            "ECART DOCUMENTE, NON CORRIGE : U17 local, efficacite imprimee "
            "99,999975 % alors que penetration 0,0001 % et coefficient "
            "1 000 000 donnent 99,9999 % -- la penetration et le coefficient, "
            "coherents entre eux, font foi. Annee non imprimee."
        ),
    ),
    'perry_2008': Source(
        key='perry_2008',
        title="Perry's Chemical Engineers' Handbook",
        author='D. W. Green, R. H. Perry',
        edition='8e, McGraw-Hill',
        year=2008,
        isbn='9780071422949', doi='10.1036/0071422943',
        notes=(
            "Sect. 6 Fluid and Particle Dynamics. p.6-22 : un ecoulement est "
            "compressible quand la masse volumique varie de plus de 5 a 10 % ; "
            "le juger sur le nombre de Mach seul est une erreur courante. "
            "p.6-26/6-27 : perte de charge diphasique gaz-liquide de Lockhart "
            "et Martinelli, eq. 6-131 a 6-133, cas turbulent-turbulent "
            "approche par eq. 6-134 (Y_L = 1 + 20/X + 1/X^2) ; precision "
            "d'environ 50 %, diametres jusqu'a environ 0,1 m. p.6-28 : aucune "
            "correlation diphasique pour les singularites (renvoi a "
            "Chenoweth et Martin 1955, non detenu). ISBN 0-07-159313-6."
        ),
    ),
    'chisholm_1985': Source(
        key='chisholm_1985',
        title='Two-Phase Flow in Heat Exchangers and Pipelines',
        author='D. Chisholm',
        edition='Heat Transfer Engineering 6(2), 48-57 (Donald Q. Kern Lecture)',
        year=1985,
        doi='10.1080/01457638508939624',
        notes=(
            "Article (pas le livre de 1983). p.48 eq. 5 : ecoulement homogene = "
            "rapport de vitesses K = 1. p.49 eq. 6 : multiplicateur normalise "
            "psi = (Dp - DpLo)/(DpGo - DpLo) ; eq. 11 : pour un processus "
            "independant du Reynolds, psi = B x (1 - x) + x^2 (B = 1 : homogene). "
            "B des coudes et vannes NON tabules ici (livre de 1983 non detenu) ; "
            "B fournis pour la calandre (flux croise, fenetres) et les tubes. "
            "DOI 10.1080/01457638508939624."
        ),
    ),
    'gungor_winterton_1986': Source(
        key='gungor_winterton_1986',
        title='A general correlation for flow boiling in tubes and annuli',
        author='K. E. Gungor, R. H. S. Winterton',
        edition='Int. J. Heat Mass Transfer 29(3) 351-358',
        year=1986,
        doi='10.1016/0017-9310(86)90205-x',
        notes='DOI 10.1016/0017-9310(86)90205-X. Ebullition convective : h = E h_l + S h_pool, eq. (2), (3), (8) a (12) ; facteurs Froude pour tube horizontal Fr_L < 0,05.',
    ),
    'kandlikar_1990': Source(
        key='kandlikar_1990',
        title='A General Correlation for Saturated Two-Phase Flow Boiling Heat Transfer Inside Horizontal and Vertical Tubes',
        author='S. G. Kandlikar',
        edition='J. Heat Transfer 112(1) 219-228',
        year=1990,
        doi='10.1115/1.2910348',
        notes='DOI 10.1115/1.2910348. Regions convective et nucleee, constantes et facteur fluide-surface F_fl tabules.',
    ),
    'shah_1979': Source(
        key='shah_1979',
        title='A general correlation for heat transfer during film condensation inside pipes',
        author='M. M. Shah',
        edition='Int. J. Heat Mass Transfer 22(4) 547-556',
        year=1979,
        doi='10.1016/0017-9310(79)90058-9',
        notes='DOI 10.1016/0017-9310(79)90058-9.',
    ),
    'shah_2009': Source(
        key='shah_2009',
        title='An Improved and Extended General Correlation for Heat Transfer During Condensation in Plain Tubes',
        author='M. M. Shah',
        edition='HVAC&R Research 15(5) 889-913',
        year=2009,
        doi='10.1080/10789669.2009.10390871',
        notes='DOI 10.1080/10789669.2009.10390871.',
    ),
    'cavallini_2006': Source(
        key='cavallini_2006',
        title='Condensation in Horizontal Smooth Tubes: A New Heat Transfer Model for Heat Exchanger Design',
        author='A. Cavallini et al.',
        edition='Heat Transfer Engineering 27(8) 31-38',
        year=2006,
        doi='10.1080/01457630600793970',
        notes='DOI 10.1080/01457630600793970.',
    ),
    'dobson_chato_1998': Source(
        key='dobson_chato_1998',
        title='Condensation in Smooth Horizontal Tubes',
        author='M. K. Dobson, J. C. Chato',
        edition='J. Heat Transfer 120(1) 193-213',
        year=1998,
        doi='10.1115/1.2830043',
        notes='DOI 10.1115/1.2830043. Donnees tabulees.',
    ),
    'cooper_1984': Source(
        key='cooper_1984',
        title='Heat Flow Rates in Saturated Nucleate Pool Boiling - A Wide-Ranging Examination Using Reduced Properties',
        author='M. G. Cooper',
        edition='Advances in Heat Transfer 16, 157-239',
        year=1984,
        doi='10.1016/s0065-2717(08)70205-3',
        notes='DOI 10.1016/S0065-2717(08)70205-3 (chapitre).',
    ),
    'rouhani_axelsson_1970': Source(
        key='rouhani_axelsson_1970',
        title='Calculation of void volume fraction in the subcooled and quality boiling regions',
        author='S. Z. Rouhani, E. Axelsson',
        edition='Int. J. Heat Mass Transfer 13(2) 383-393',
        year=1970,
        doi='10.1016/0017-9310(70)90114-6',
        notes='DOI 10.1016/0017-9310(70)90114-6.',
    ),
    'muller_steinhagen_heck_1986': Source(
        key='muller_steinhagen_heck_1986',
        title='A simple friction pressure drop correlation for two-phase flow in pipes',
        author='H. Muller-Steinhagen, K. Heck',
        edition='Chem. Eng. Process. 20(6) 297-308',
        year=1986,
        doi='10.1016/0255-2701(86)80008-3',
        notes='DOI 10.1016/0255-2701(86)80008-3.',
    ),
    'chisholm_1967': Source(
        key='chisholm_1967',
        title='A theoretical basis for the Lockhart-Martinelli correlation for two-phase flow',
        author='D. Chisholm',
        edition='Int. J. Heat Mass Transfer 10(12) 1767-1778',
        year=1967,
        doi='10.1016/0017-9310(67)90047-6',
        notes='DOI 10.1016/0017-9310(67)90047-6. Parametre C.',
    ),
    'kim_mudawar_2012': Source(
        key='kim_mudawar_2012',
        title='Universal approach to predicting two-phase frictional pressure drop for adiabatic and condensing mini/micro-channel flows',
        author='S.-M. Kim, I. Mudawar',
        edition='Int. J. Heat Mass Transfer 55(11-12) 3246-3261',
        year=2012,
        doi='10.1016/j.ijheatmasstransfer.2012.02.047',
        notes='DOI 10.1016/j.ijheatmasstransfer.2012.02.047.',
    ),
    'kim_mudawar_2013': Source(
        key='kim_mudawar_2013',
        title='Universal approach to predicting saturated flow boiling heat transfer in mini/micro-channels - Part II. Two-phase heat transfer coefficient',
        author='S.-M. Kim, I. Mudawar',
        edition='Int. J. Heat Mass Transfer 64, 1239-1256',
        year=2013,
        doi='10.1016/j.ijheatmasstransfer.2013.04.014',
        notes='DOI 10.1016/j.ijheatmasstransfer.2013.04.014 (imprime dans le PDF).',
    ),
    'martin_1996': Source(
        key='martin_1996',
        title='A theoretical approach to predict the performance of chevron-type plate heat exchangers',
        author='H. Martin',
        edition='Chem. Eng. Process. 35(4) 301-310',
        year=1996,
        doi='10.1016/0255-2701(95)04129-x',
        notes='DOI 10.1016/0255-2701(95)04129-X. Contient un exemple chiffre.',
    ),
    'yan_lin_1999': Source(
        key='yan_lin_1999',
        title='Evaporation Heat Transfer and Pressure Drop of Refrigerant R-134a in a Plate Heat Exchanger',
        author='Y.-Y. Yan, T.-F. Lin',
        edition='J. Heat Transfer 121(1) 118-127',
        year=1999,
        doi='10.1115/1.2825924',
        notes='DOI 10.1115/1.2825924.',
    ),
    'amalfi_2016': Source(
        key='amalfi_2016',
        title='Flow boiling and frictional pressure gradients in plate heat exchangers. Part 2: Comparison of literature methods to database and new prediction methods',
        author='R. L. Amalfi, F. Vakili-Farahani, J. R. Thome',
        edition='Int. J. Refrigeration 61, 185-203',
        year=2016,
        doi='10.1016/j.ijrefrig.2015.07.009',
        notes='DOI 10.1016/j.ijrefrig.2015.07.009 (partie 2 seule ; partie 1 non detenue).',
    ),
    'wang_xu_2006': Source(
        key='wang_xu_2006',
        title=('Simplified building model for transient thermal performance '
               'estimation using GA-based parameter identification'),
        author='S. Wang, X. Xu',
        edition=('International Journal of Thermal Sciences 45, 419-432, '
                 'doi:10.1016/j.ijthermalsci.2005.06.009'),
        year=2006,
        doi='10.1016/j.ijthermalsci.2005.06.009',
        notes=(
            "Reponse frequentielle des parois et reduction en 3R2C "
            "(HeatTransfer.CompositeWall). Le tableau 2 annonce R totale "
            "0,5455 pour des couches qui somment a 0,5464 (confirme par les "
            "CTF du tableau 1)."
        ),
    ),
    'energyplus_26_2_eng_ref': Source(
        key='energyplus_26_2_eng_ref',
        title='EnergyPlus Version 26.2.0 Documentation, Engineering Reference',
        author='U.S. Department of Energy',
        edition='EnergyPlus 26.2.0, distribue avec le logiciel',
        year=2026,
        notes=(
            "Vitrage simplifie (section 7.7.4, p.300-305, d'apres Arasteh, "
            "Kohler & Griffith 2009) et repartition interieure du solaire "
            "(sections 5.4.8 et 5.4.9, eq. 5.73-5.75, p.227-229)."
        ),
    ),
    'wang_1999_louver': Source(
        key='wang_1999_louver',
        title='Heat transfer and friction correlation for compact louvered fin-and-tube heat exchangers',
        author='C.-C. Wang et al.',
        edition='Int. J. Heat Mass Transfer 42(11) 1945-1956',
        year=1999,
        doi='10.1016/s0017-9310(98)00302-0',
        notes="DOI 10.1016/S0017-9310(98)00302-0. ATTENTION : couche texte du PDF mal encodee (police), chiffres a relire sur l'image.",
    ),
    'wang_2000_plain': Source(
        key='wang_2000_plain',
        title='Heat transfer and friction characteristics of plain fin-and-tube heat exchangers, part II: Correlation',
        author='C.-C. Wang, K.-Y. Chi, C.-J. Chang',
        edition='Int. J. Heat Mass Transfer 43(15) 2693-2700',
        year=2000,
        doi='10.1016/s0017-9310(99)00333-6',
        notes='DOI 10.1016/S0017-9310(99)00333-6.',
    ),
    'jin_2013': Source(
        key='jin_2013',
        title='Parametric study and field synergy principle analysis of H-type finned tube bank with 10 rows',
        author='Y. Jin, G.-H. Tang, Y.-L. He, W.-Q. Tao',
        edition='Int. J. Heat Mass Transfer',
        year=2013,
        doi='10.1016/j.ijheatmasstransfer.2012.11.043',
        notes='DOI 10.1016/j.ijheatmasstransfer.2012.11.043 (imprime dans le PDF).',
    ),
    'winandy_2002': Source(
        key='winandy_2002',
        title='Simplified modelling of an open-type reciprocating compressor',
        author='E. Winandy, C. Saavedra O., J. Lebrun',
        edition='Int. J. Therm. Sci. 41(2) 183-192',
        year=2002,
        doi='10.1016/s1290-0729(01)01296-0',
        notes='DOI 10.1016/S1290-0729(01)01296-0.',
    ),
    'lemort_2009': Source(
        key='lemort_2009',
        title='Testing and modeling a scroll expander integrated into an Organic Rankine Cycle',
        author='V. Lemort, S. Quoilin, C. Cuevas, J. Lebrun',
        edition='Applied Thermal Engineering 29(14-15) 3094-3102',
        year=2009,
        doi='10.1016/j.applthermaleng.2009.04.013',
        notes='DOI 10.1016/j.applthermaleng.2009.04.013 (imprime dans le PDF).',
    ),
    'kim_pettersen_bullard_2004': Source(
        key='kim_pettersen_bullard_2004',
        title='Fundamental process and system design issues in CO2 vapor compression systems',
        author='M.-H. Kim, J. Pettersen, C. W. Bullard',
        edition='Prog. Energy Combust. Sci. 30(2) 119-174',
        year=2004,
        doi='10.1016/j.pecs.2003.09.002',
        notes='DOI 10.1016/j.pecs.2003.09.002.',
    ),
    'liao_2000': Source(
        key='liao_2000',
        title='A correlation of optimal heat rejection pressures in transcritical carbon dioxide cycles',
        author='S. M. Liao, T. S. Zhao, A. Jakobsen',
        edition='Applied Thermal Engineering 20(9) 831-841',
        year=2000,
        doi='10.1016/s1359-4311(99)00070-8',
        notes='DOI 10.1016/S1359-4311(99)00070-8.',
    ),
    'imi_ta_fiches': Source(
        key='imi_ta_fiches',
        title=('Fiches techniques IMI TA / IMI Hydronic (STAD, STAF, STAF-SG, '
               'STAP, STAM, STAP-R)'),
        author='IMI Hydronic Engineering',
        edition='fiches constructeur',
        # year=0 : millesime inconnu, fiches non detenues.
        year=0,
        available=False,
        notes=(
            "NON DETENUES (bibliotheque cherchee le 08/12/2026). "
            "Hydraulic/TA_Valve.kv_values : les tables STAD et STAF citent "
            "STAD_PN25_FR_FR_low.pdf et STAF_STAF-SG_EN_MAIN.pdf, introuvables ; "
            "les Kv max STAP, STAM et STAP-R ne citent aucune fiche et suivent "
            "la serie de Renard R5 : a confirmer. Aucune nouvelle valeur ne "
            "doit en etre tiree tant que les fiches ne sont pas detenues."
        ),
    ),
    'iso_9906': Source(
        key='iso_9906',
        title=('ISO 9906 - Pompes rotodynamiques - Essais de performance '
               'hydraulique'),
        author='ISO',
        edition='ISO 9906',
        # year=0 : le millesime n'est PAS connu. L'ouvrage n'etant pas detenu,
        # l'affirmer serait exactement ce que available=False interdit.
        year=0,
        available=False,
        notes=(
            "NON DETENUE. Cadre normatif des essais de performance et des "
            "tolerances de garantie. Aucune valeur ne doit en etre citee ni "
            "deduite tant qu'elle n'est pas detenue -- en particulier aucune "
            "marge minimale de NPSH. B 4 313 renvoie par ailleurs a un "
            "Doc. B 4 315 (<< Pour en savoir plus >>) pour les normes "
            "applicables : egalement non detenu."
        ),
    ),
    'shah_sekulic_2003': Source(
        key='shah_sekulic_2003',
        title='Fundamentals of Heat Exchanger Design',
        author='R. K. Shah, D. P. Sekulic',
        edition='1re, John Wiley & Sons, Hoboken',
        year=2003,
        isbn='0471321710',
        notes=(
            "972 p. Table 3.3 p.128 : relations eps-NTU par arrangement, avec "
            "les limites C*=1 et les asymptotes NTU->inf -- source des "
            "correlations de HEX/TwoStreamSteadyHEX (story 80-17). Ch.13 "
            "<< Fouling and Corrosion >> 13.3.1 : composition en serie de la "
            "resistance d'encrassement ; Table 13.4 p.888 : R_f surfacique en "
            "m2.K/kW (valeurs TEMA et PHE). "
            "OFFSET DE PAGINATION : page PDF = page livre + 31. "
            "ERRATUM RELEVE Table 3.3, ligne Parallelflow, colonne C*=1 : "
            "l'ouvrage imprime eps = 1/2 [1-exp(-NTU)] la ou sa propre formule "
            "generale donne [1-exp(-2 NTU)]/2 -- le facteur 2 manque a "
            "l'exposant. Employer la formule GENERALE. "
            "MAL INDEXE AU CATALOGUE : le fichier est '[fr]-0000' alors que "
            "l'ouvrage est en ANGLAIS et date de 2003 -- introuvable par "
            "langue ou par annee ; 3e occurrence du motif apres crane_tp410 "
            "(1988 pour 2009) et idelchik (1966 pour 2008)."
        ),
    ),
    'idelchik': Source(
        key='idelchik',
        title='Handbook of Hydraulic Resistance',
        author="I. E. Idel'chik",
        edition='4e revue et augmentee, Begell House',
        year=2008,
        isbn='9781567002515',
        notes="Catalogue le plus complet de coefficients zeta, correlations parametrees.",
    ),
    'miller_ifs': Source(
        key='miller_ifs',
        title='Internal Flow Systems',
        author='D. S. Miller',
        edition='2e',
        year=1990,
        isbn='0947711775',
        available=False,
        notes=(
            "Reference des jonctions et coudes, mais le PDF detenu est un SCAN "
            "SANS COUCHE TEXTE : non exploitable par extraction. OCR requis."
        ),
    ),
    'cameron': Source(
        key='cameron',
        title='Cameron Hydraulic Data',
        author='Ingersoll-Rand',
        edition='Cameron',
        year=1988,
        notes="Donnees eau et vapeur, pertes de charge en tuyauterie, NPSH.",
    ),
    'gicquel_2011': Source(
        key='gicquel_2011',
        title='Energy Systems: A New Approach to Engineering Thermodynamics',
        author='R. Gicquel',
        edition='1re (CRC Press)',
        year=2011,
        isbn='9781466515383',
        notes="Edition complete (1 056 p.) : exemples Thermoptim absents de la 2e edition (ejecteur a section constante § 7.9.3, cycles a absorption, CO2, geothermie, nucleaire). ISBN de la version electronique.",
    ),
    'gicquel_2026': Source(
        key='gicquel_2026',
        title='Advanced Modeling of Thermodynamic Energy Components and Systems',
        author='R. Gicquel',
        edition='1re (CRC Press)',
        year=2026,
        isbn='9781032997865', doi='10.1201/9781003606017',
        notes="Modeles de complexite intermediaire, fonctionnement hors nominal (compresseurs, echangeurs, turbines) ; exemples Thermoptim.",
    ),
    'gicquel_2021': Source(
        key='gicquel_2021',
        title='Energy Systems: A New Approach to Engineering Thermodynamics',
        author='R. Gicquel',
        edition='2e (CRC Press)',
        year=2021,
        isbn='9780367726003', doi='10.1201/9781003175629',
        notes=(
            "Auteur de Thermoptim : architecture composants/ports la plus proche "
            "du projet. Rendement polytropique = rendement d'un etage elementaire "
            "(ch.8, Fig. 8.5, p.195-196 ; cas Thermoptim 165 bar / 560 degC -> "
            "0,023 bar : eta_is 0,85 <=> eta_poly 0,80501, p.196). CYCLE COMBINE "
            "a un niveau de pression, synoptique chiffre complet (ch.10, Fig. 10.5, "
            "p.269) : 550 kg/s d'air, 16 bar, 1120 degC, vapeur 74 kg/s 120 bar / "
            "520 degC / 0,03 bar, 226 475 kW utiles pour 466 080 kW, rendement "
            "0,4859. Le texte (580 degC, 169 degC) contredit la figure (559,44, "
            "164,77 degC) : la figure est coherente avec les bilans, elle fait foi."
        ),
    ),
    'moran_2003': Source(
        key='moran_2003',
        title='Introduction to Thermal Systems Engineering: Thermodynamics, Fluid Mechanics, and Heat Transfer',
        author='M. J. Moran, H. N. Shapiro, B. R. Munson, D. P. DeWitt',
        edition='1re',
        year=2003,
        isbn='0471204900',
        notes=(
            "PDF natif a couche texte (les formules perdent des signes a "
            "l'extraction : lire les valeurs sur la page). EXEMPLES RESOLUS DE "
            "CYCLES ASSEMBLES, ch.8-9 : Ex. 8.1 Rankine ideal 8,0 MPa / 0,008 MPa, "
            "100 MW (p.191-193) ; Ex. 8.2 meme cycle, turbine et pompe 85 % "
            "(p.196-197) ; Ex. 8.3 resurchauffe 480 / 440 degC a 0,7 MPa (p.199-201) ; "
            "Ex. 8.4 rechauffeur ouvert a 0,7 MPa, etages 85 % (p.204-206) ; Ex. 8.5 froid R-134a ideal 0 / 26 degC (p.212-213) ; "
            "Ex. 8.6 -10 degC / 9 bar (p.214-215) ; Ex. 8.7 compresseur 80 %, "
            "liquide a 30 degC (p.215-216) ; Ex. 9.3 Brayton air-standard "
            "100 kPa, 300 K, rapport 10, 1400 K, 5 m3/s (p.238-240) ; Ex. 9.4 "
            "meme cycle, compresseur et turbine 80 % (p.242-243) ; Ex. 9.5 "
            "regenerateur 80 % (p.245-246) ; Ex. 10.2 air humide chauffe de 10 a "
            "30 degC sous 1 bar (§ 10.5.2, p. 330-332 du PDF). Proprietes : tables vapeur et "
            "R-134a du livre (Tables T-2 a T-8, references d'enthalpie propres), "
            "air en gaz parfait a cp variable (Table T-9)."
        ),
    ),
    'atlas_copco_2015': Source(
        key='atlas_copco_2015',
        title='Compressed Air Manual',
        author='Atlas Copco Airpower NV',
        edition='8e',
        year=2015,
        isbn='9789081535809',
        notes=(
            "146 p. Ch. 5 exemple de dimensionnement d'une installation a "
            "7 bar(e) : § 5.3.3 p. 116 volume du reservoir (regulation "
            "charge/decharge, V = 0,25 qC p1 T0 / (fmax (pU - pL) T1)), § 5.4.1 "
            "p. 118 condensat (f1, f2, f3 = 7,6 g/s), § 5.6 p. 120 appel "
            "intermittent (V = q t / (p1 - p2)). Formules et valeurs en IMAGE."
        ),
    ),
    'taplin_2014': Source(
        key='taplin_2014',
        title='Boiler Plant and Distribution System Optimization Manual',
        author='H. R. Taplin',
        edition='3e',
        year=2014,
        isbn='0881737402',
        notes=(
            "308 p. Ch. 14 « Steam Traps » p. 256-268 : modes de defaillance "
            "(p. 258), Tableau 14.1 p. 265 (cout annuel de la vapeur perdue "
            "par un purgeur ouvert, 100 psi, 5 $/1000 lb, orifices 1/8, 1/4, "
            "1/2 in, estimations haute et basse -- tableau en IMAGE), taux de "
            "defaillance 5-50 % du parc et vie 4-5 ans (p. 265)."
        ),
    ),
    'cengel_2015': Source(
        key='cengel_2015',
        title='Heat and Mass Transfer: Fundamentals and Applications',
        author='Y. A. Cengel, A. J. Ghajar',
        edition='5e (SI)',
        year=2015,
        isbn='9780073398181',
        notes=(
            "991 p., PDF natif a couche texte propre. SOURCE DE LA CONVECTION "
            "NATURELLE (ch.9) : Table 9-1 p.542 -- plaque verticale eq. 9-21 "
            "(Churchill & Chu 1975, valable sur TOUT le domaine de Ra), plaque "
            "horizontale eq. 9-22/9-23 (face chaude vers le HAUT) et eq. 9-24 "
            "(vers le BAS), longueur caracteristique Lc = As/p (eq. 9-29). Cas "
            "resolu de reference : EXEMPLE 9-2 p.546-547, plaque 0,6x0,6 m a "
            "90 degC dans une piece a 30 degC, les trois orientations.\n"
            "ERRATUM RELEVE DANS L'EXEMPLAIRE DETENU (boucle it. 56) : la "
            "Table 9-1 imprime pour la plaque HORIZONTALE << Nu = 0,59 Ra^1/4 "
            ">> (eq. 9-22) et << Nu = 0,1 Ra^1/3 >> (eq. 9-23) -- c'est-a-dire "
            "une recopie de la ligne PLAQUE VERTICALE (eq. 9-19/9-20). "
            "L'ouvrage se dement lui-meme quinze pages plus loin : l'exemple "
            "9-2(b) p.547 resout la meme configuration avec << Nu = 0,54 "
            "Ra^1/4 >>, valeur classique. C'est donc la TABLE qui est fautive, "
            "pas l'exemple. Consequence chiffree : 0,59/0,54 = +9,3 % sur Nu. "
            "Ne pas citer la Table 9-1 pour la plaque horizontale sans cette "
            "reserve."
        ),
    ),
    'nf_en_1506': Source(
        key='nf_en_1506',
        title=(
            'NF EN 1506 - Ventilation des batiments - Conduits aerauliques '
            'circulaires en tole et accessoires - Dimensions'
        ),
        author='CEN / AFNOR',
        edition='NF EN 1506',
        # year=0 : l'annee d'edition n'est PAS connue. L'ouvrage n'etant pas
        # detenu, affirmer un millesime serait exactement ce que le drapeau
        # available=False interdit. Il sera renseigne a l'acquisition.
        year=0,
        available=False,
        notes=(
            "NON DETENUE (absente de __Normes__ et du catalogue local, verifie "
            "le 2026-08-09). Source NORMATIVE des series de diametres des "
            "conduits circulaires en tole. Les series embarquees dans "
            "Aeraulic/duct_sizes.py viennent du cours MFA Ch2 (p.3) recoupe par "
            "les series de Renard R10/R20 ; cette cle nomme la norme a acquerir "
            "et NE DOIT PAS servir a arbitrer la divergence 225/224 tant qu'elle "
            "n'est pas detenue."
        ),
    ),
    'mfa_ch2': Source(
        key='mfa_ch2',
        title="Mecanique des fluides - Ch.2 Distribution de l'air",
        author='M. Pithoud',
        edition='BTS FED 2, 2019/20',
        year=2019,
        notes=(
            "Cours francophone : diametres Diso/Dh/De, Colebrook, registre IRIS "
            "(loi Km/Kt), equilibrage, methodes de dimensionnement."
        ),
    ),
    'seader_2011': Source(
        key='seader_2011',
        title=('Separation Process Principles - Chemical and Biochemical '
               'Operations'),
        author='J. D. Seader, E. J. Henley, D. K. Roper',
        edition='3e, Wiley',
        year=2011,
        # ⚠️ Les accents FONT PARTIE du nom des dossiers (cf. CLAUDE.md :
        # sept chemins du registre echouaient pour les avoir perdus).
        isbn='9780470481837',
        notes=(
            "849 p., couche texte exploitable. Source PRIMAIRE des operations "
            "de separation multi-constituants : cascades a contre-courant "
            "(ch.5), flash et bilans (ch.4), distillation binaire (ch.7) et "
            "multi-constituants (ch.9-10), absorption/stripping, extraction "
            "liquide-liquide. "
            "§5.4.1 p.186-188 : methode de groupe de KREMSER -- eq. (5-38) "
            "facteur d'absorption A = L/KV, eq. (5-47)/(5-48) fraction non "
            "absorbee, eq. (5-50)/(5-51) fraction non strippee, eq. (5-54) "
            "vapeur sortante. Exemple 5.3 p.186-188 (absorption "
            "d'hydrocarbures par une huile, 6 etages, 400 psia) : jeu de "
            "donnees ET tableau de resultats publies, employes comme "
            "reference de KremserCascade. "
            "§1.7.2 p.24 : base de composition (mol%% pour un gaz, wt%% pour "
            "un liquide), deja citee par FluidPort/composition.py."
        ),
    ),
    'en12952_15_boiler_excel_solid_2019': Source(
        key='en12952_15_boiler_excel_solid_2019',
        title='Solid fuels boiler efficiency calculation according to EN12952-15 - Indirect method',
        author='(source interne, anonymisee)',
        edition='classeur Excel rev20190717 (« Solid fuel boiler efficiency - EN1295X -rev20190717.xlsm »)',
        year=2019,
        available=True,
        notes=(
            "REFERENCE INTERNE, ANONYMISEE : ce document n'est pas une source "
            "publiable et la documentation ne le cite PAS ; la reference "
            "publiee de la classe est la norme EN 12952-15 §4.2 (et la methode "
            "indirecte de EN 12953-11). Il reste au registre pour une seule "
            "raison : la cle `source` publiee dans le tableau de resultats, "
            "auquel les tests de non-regression sont asservis. Contenu utilise "
            "par Combustion/SolidFuel_Boiler_Efficiency_EN1295X.py : bilan "
            "matiere et energie, PCS/PCI selon NF ISO 1928 (HHV = LHV + 21832 H "
            "+ 2442,5 humidite), Cp des cendres 0,84 kJ/kg/K, chaleur latente "
            "2442,5 kJ/kg, imbrules 33000 kJ/kg, PCI du CO 12633 kJ/Nm3 ; "
            "constantes de rayonnement de EN 12952-15 / EN 12953-11. Les "
            "polynomes d'enthalpie des fumees du document ne sont PAS repris : "
            "le modele passe par CoolProp (HumidGasMixturePort), comme la "
            "chaudiere gaz."
        ),
    ),
    'en12952_15_boiler_excel_ng_2019': Source(
        key='en12952_15_boiler_excel_ng_2019',
        title=('Natural gas boiler efficiency calculation according to '
               'EN12952-15/EN12953-11 - Indirect method'),
        author='(source interne, anonymisee)',
        edition='classeur Excel rev20190717 (« Natural gas boiler efficiency EN1295X -rev20190717.xlsm »)',
        year=2019,
        available=True,
        notes=(
            "REFERENCE INTERNE, ANONYMISEE : non publiee, non citee par la "
            "documentation ; la reference publiee de la classe est EN 12952-15 / "
            "EN 12953-11. Conservee au registre pour la cle `source` du tableau "
            "de resultats. Confrontation du 27/10/2026 : le modele s'en ecartait "
            "(exces d'air sans le rapport Vf0/Va0, chaleur de l'air ignoree, "
            "condensation par loi de Magnus, rayonnement en kW et exposant 0,7 "
            "pour les tubes de fumees au lieu de 0,6). Realigne : rendements a "
            "6e-6 pres, verrouille par "
            "test/Combustion/test_NG_Boiler_Efficiency_EN1295X.py."
        ),
    ),
    'en12952_15_boiler_excel_fuel_oil_2019': Source(
        key='en12952_15_boiler_excel_fuel_oil_2019',
        title=('Fuel oil boiler efficiency calculation according to '
               'EN12952-15/EN12953-11 - Indirect method'),
        author='(source interne, anonymisee)',
        edition='classeur Excel rev20190718 (« Fuel Oil  boiler efficiency EN1295X-rev20190718.xlsm »)',
        year=2019,
        available=True,
        notes=(
            "REFERENCE INTERNE, ANONYMISEE : non publiee, non citee par la "
            "documentation ; la reference publiee de la classe est EN 12952-15 / "
            "EN 12953-11. Conservee au registre pour la cle `source` du tableau "
            "de resultats. Contenu utilise par Combustion/"
            "FuelOil_Boiler_Efficiency_EN1295X.py : meme methode que le modele "
            "combustible solide, sans humidite ni cendres ; HHV = LHV + 21832 H ; "
            "pertes par rayonnement 0,0113 Q^0,7 (tubes d'eau) et 0,0072 Q^0,6 "
            "(tubes de fumees), Q en MW. Ecart documente : en condensation, le "
            "sous-refroidissement du condensat est compte en perte PCS."
        ),
    ),
    'en_12952_15': Source(
        key='en_12952_15',
        title=('EN 12952-15 Chaudieres a tubes d\'eau et installations '
               'auxiliaires - Partie 15 : essais de reception'),
        author='CEN',
        edition='norme europeenne',
        year=2003,
        available=True,
        notes=(
            "DETENUE depuis le 2026-12-05 (91 pages, texte extractible ; le "
            "doublon « ..._Zone.pdf » a ete supprime le meme jour). Verifie sur le texte "
            "le 2026-12-05 : eq. (8.3-42) p. 40, Q_RC = C.Q_N^0,7 avec Q_N "
            "puissance thermique utile MAXIMALE en MW ; C = 0,0113 (fioul et "
            "gaz naturel), 0,0220 (houille), 0,0315 (lignite et lit fluidise). "
            "§ 8.3.2.3 eq. (8.3-17) : credits thermiques admis. Eq. (8.3-14G) : "
            "l'air comburant en PCS compte la latente de son humidite. "
            "§ 10.4.5.3 et tableau 10.4-3 : e2 = -0,017.x_CO2.(4 - 1/x_CO2sec) "
            "(le melange humide/sec du classeur EST celui de la norme) ; "
            "e_uAd = 0,045 (solide), 0,027 (fioul), 0,006 (gaz) ; e3 = 0,010 "
            "(solide), 0,004 (fioul), 0,005 (gaz). Tableau 4.2 : L_r 2442,5 ; "
            "cendres 0,84 ; imbrules houille 33,0 et charbon brun 27,2 MJ/kg."
        ),
    ),
    'en12953_11': Source(
        key='en12953_11',
        title=('EN 12953-11 Chaudieres a tubes de fumees - Partie 11 : '
               'essais de reception'),
        author='CEN',
        edition='norme europeenne',
        year=2003,
        available=True,
        notes=(
            "DETENUE depuis le 2026-12-05 (38 pages). Verifie sur le texte le "
            "2026-12-05 : eq. (8.5-4) p. 20, Q_RC = C.Q_E^0,6 -- EXPOSANT 0,6, "
            "et Q_E puissance thermique NOMINALE (l'autre norme prend la "
            "puissance utile maximale, avec l'exposant 0,7 : les deux ne sont "
            "pas interchangeables). C = 0,0072 (fioul et gaz naturel), 0,0144 "
            "(combustibles solides). § 8.4.3 : les credits thermiques doivent "
            "etre NEGLIGES en tubes de fumees. § 1 : la procedure ne couvre "
            "pas les chaudieres a condensation. § 8.5.3 : les pertes par CO "
            "peuvent etre negligees en conditions normales (les compter est "
            "prudent, pas fautif). Tableau 4.2-1 : imbrules de charbon brun "
            "27,2 MJ/kg (le classeur solide note 27000, soit -0,7 %)."
        ),
    ),
    'templeton_butler_2011': Source(
        key='templeton_butler_2011',
        title='An Introduction to Wastewater Treatment',
        author='M. R. Templeton, D. Butler',
        edition='Ventus Publishing / bookboon',
        year=2011,
        isbn='9788776818432',
        notes=(
            "80 p. Source de ThermodynamicCycles/WastewaterAeration : reaction "
            "de nitrification NH3 + 2 O2 -> NO3- + H+ + cellules (ch.6, §6.1, "
            "p.61), soit 2 mol d'O2 par mol de N nitrifie. Ni Metcalf & Eddy ni "
            "le BREF CWW ne sont detenus (verifie le 23/11/2026) : les "
            "coefficients de procede de l'aeration (a', b', Cm, SOTE, alpha, "
            "charge par EH) restent des ENTREES du modele, sans defaut."
        ),
    ),
    'towler_sinnott_2022': Source(
        key='towler_sinnott_2022',
        title=('Chemical Engineering Design: Principles, Practice and '
               'Economics of Plant and Process Design'),
        author='G. Towler, R. Sinnott',
        edition='3rd ed., Butterworth-Heinemann (ISBN 978-0-12-821179-3)',
        year=2022,
        isbn='9780128211793',
        notes=(
            "Source PRIMAIRE << Economie et dimensionnement >> designee par "
            "docs/BIBLIOGRAPHIE_REFERENCES.md. Source de Facture/"
            "ProjectEconomics. ch.9 << Economic evaluation of projects >> : "
            "eq.(9.15) temps de retour simple = investissement / flux annuel "
            "moyen ; eq.(9.19) valeur actuelle CF/(1+i)^n ; eq.(9.20) VAN "
            "(NPV) ; eq.(9.21) DCFROR (TRI, << IRR >>) = taux annulant la "
            "VAN, << trouve par essais successifs >> (p.319) ; eq.(9.26) "
            "facteur d'annuite ACCR = i(1+i)^n/((1+i)^n - 1). Valeurs "
            "publiees servant de jeu de validation : Example 9.4 p.320 (flux "
            "-100, 50, 43,70, 46,22, 43,53, 41,92, 41,92, 40,71, 39,50 x3 "
            "M$ ; VAN a 12 % = 146,40 M$ ; DCFROR = 44,35 %) ; Example 9.3 "
            "p.317 (1 250 000 $ pour 476 500 $/an : retour 2,62 ans) ; "
            "Table 9.3 p.323 (ACCR) ; Example 9.6 p.324 (ACCR 12 %, 5 ans = "
            "0,277). Pages = pagination imprimee (PDF : +2)."
        ),
    ),
    # --- Sources fournies par Zoheir le 01/12/2026 (copiees dans la
    # bibliotheque ; le contenu de chaque PDF a ete verifie a la reception).
    'vdi_heat_atlas_2010': Source(
        key='vdi_heat_atlas_2010',
        title='VDI Heat Atlas',
        author='VDI-GVC (ed.)',
        edition='2e ed. anglaise, Springer, Berlin Heidelberg',
        year=2010,
        isbn='9783540778769', doi='10.1007/978-3-540-77877-6',
        notes='DOI 10.1007/978-3-540-77877-6. 1 607 pages.',
    ),
    'holderbaum_gmehling_1991': Source(
        key='holderbaum_gmehling_1991',
        title='PSRK: A Group Contribution Equation of State Based on UNIFAC',
        author='T. Holderbaum, J. Gmehling',
        edition='Fluid Phase Equilibria 70, 251-265',
        year=1991,
        doi='10.1016/0378-3812(91)85038-v',
        notes='DOI 10.1016/0378-3812(91)85038-V.',
    ),
    'jaubert_mutelet_2004': Source(
        key='jaubert_mutelet_2004',
        title=('VLE predictions with the Peng-Robinson equation of state and '
               'temperature dependent kij calculated through a group '
               'contribution method'),
        author='J.-N. Jaubert, F. Mutelet',
        edition='Fluid Phase Equilibria 224, 285-304',
        year=2004,
        doi='10.1016/j.fluid.2004.06.059',
        notes='DOI 10.1016/j.fluid.2004.06.059 (methode PPR78).',
    ),
    'mirsadeghi_2013': Source(
        key='mirsadeghi_2013',
        title=('Review of external convective heat transfer coefficient '
               'models in building energy simulation programs: '
               'Implementation and uncertainty'),
        author='M. Mirsadeghi, D. Costola, B. Blocken, J. L. M. Hensen',
        edition='Applied Thermal Engineering 56, 134-151',
        year=2013,
        doi='10.1016/j.applthermaleng.2013.03.003',
        notes='DOI 10.1016/j.applthermaleng.2013.03.003.',
    ),
    'defraeye_2011': Source(
        key='defraeye_2011',
        title=('Convective heat transfer coefficients for exterior building '
               'surfaces: Existing correlations and CFD modelling'),
        author='T. Defraeye, B. Blocken, J. Carmeliet',
        edition='Energy Conversion and Management 52(1), 512-522',
        year=2011,
        doi='10.1016/j.enconman.2010.07.026',
        notes='DOI 10.1016/j.enconman.2010.07.026.',
    ),
    # --- Sources fournies par Zoheir le 01/12/2026 au soir : contenu du PDF
    # relu (titre, revue, annee), DOI resolu sur api.crossref.org.
    'renon_prausnitz_1968': Source(
        key='renon_prausnitz_1968',
        title='Local compositions in thermodynamic excess functions for liquid mixtures',
        author='H. Renon, J. Prausnitz',
        edition='AIChE Journal 14(1), 135-144',
        year=1968,
        doi='10.1002/aic.690140124',
        notes='DOI 10.1002/aic.690140124 (Crossref, verifie le 01/12/2026).',
    ),
    'abrams_prausnitz_1975': Source(
        key='abrams_prausnitz_1975',
        title='Statistical thermodynamics of liquid mixtures: A new expression for the excess Gibbs energy of partly or completely miscible systems',
        author='D. Abrams, J. Prausnitz',
        edition='AIChE Journal 21(1), 116-128',
        year=1975,
        doi='10.1002/aic.690210115',
        notes='DOI 10.1002/aic.690210115 (Crossref, verifie le 01/12/2026).',
    ),
    'fredenslund_1975': Source(
        key='fredenslund_1975',
        title='Group‐contribution estimation of activity coefficients in nonideal liquid mixtures',
        author='A. Fredenslund, R. Jones, J. Prausnitz',
        edition='AIChE Journal 21(6), 1086-1099',
        year=1975,
        doi='10.1002/aic.690210607',
        notes='DOI 10.1002/aic.690210607 (Crossref, verifie le 01/12/2026).',
    ),
    'wilson_1964': Source(
        key='wilson_1964',
        title='Vapor-Liquid Equilibrium. XI. A New Expression for the Excess Free Energy of Mixing',
        author='G. Wilson',
        edition='Journal of the American Chemical Society 86(2), 127-130',
        year=1964,
        doi='10.1021/ja01056a002',
        notes='DOI 10.1021/ja01056a002 (Crossref, verifie le 01/12/2026).',
    ),
    'soave_1972': Source(
        key='soave_1972',
        title='Equilibrium constants from a modified Redlich-Kwong equation of state',
        author='G. Soave',
        edition='Chemical Engineering Science 27(6), 1197-1203',
        year=1972,
        doi='10.1016/0009-2509(72)80096-4',
        notes='DOI 10.1016/0009-2509(72)80096-4 (Crossref, verifie le 01/12/2026).',
    ),
    'peng_robinson_1976': Source(
        key='peng_robinson_1976',
        title='A New Two-Constant Equation of State',
        author='D. Peng, D. Robinson',
        edition='Industrial & Engineering Chemistry Fundamentals 15(1), 59-64',
        year=1976,
        doi='10.1021/i160057a011',
        notes='DOI 10.1021/i160057a011 (Crossref, verifie le 01/12/2026).',
    ),
    'michelsen_1982_stabilite': Source(
        key='michelsen_1982_stabilite',
        title='The isothermal flash problem. Part I. Stability',
        author='M. Michelsen',
        edition='Fluid Phase Equilibria 9(1), 1-19',
        year=1982,
        doi='10.1016/0378-3812(82)85001-2',
        notes='DOI 10.1016/0378-3812(82)85001-2 (Crossref, verifie le 01/12/2026).',
    ),
    'michelsen_1982_partage': Source(
        key='michelsen_1982_partage',
        title='The isothermal flash problem. Part II. Phase-split calculation',
        author='M. Michelsen',
        edition='Fluid Phase Equilibria 9(1), 21-40',
        year=1982,
        doi='10.1016/0378-3812(82)85002-4',
        notes='DOI 10.1016/0378-3812(82)85002-4 (Crossref, verifie le 01/12/2026).',
    ),
    'pitzer_1973': Source(
        key='pitzer_1973',
        title='Thermodynamics of electrolytes. I. Theoretical basis and general equations',
        author='K. Pitzer',
        edition='The Journal of Physical Chemistry 77(2), 268-277',
        year=1973,
        doi='10.1021/j100621a026',
        notes='DOI 10.1021/j100621a026 (Crossref, verifie le 01/12/2026).',
    ),
    'chen_evans_1986': Source(
        key='chen_evans_1986',
        title='A local composition model for the excess Gibbs energy of aqueous electrolyte systems',
        author='C. Chen, L. Evans',
        edition='AIChE Journal 32(3), 444-454',
        year=1986,
        doi='10.1002/aic.690320311',
        notes='DOI 10.1002/aic.690320311 (Crossref, verifie le 01/12/2026).',
    ),
    'naphtali_sandholm_1971': Source(
        key='naphtali_sandholm_1971',
        title='Multicomponent separation calculations by linearization',
        author='L. Naphtali, D. Sandholm',
        edition='AIChE Journal 17(1), 148-153',
        year=1971,
        doi='10.1002/aic.690170130',
        notes='DOI 10.1002/aic.690170130 (Crossref, verifie le 01/12/2026).',
    ),
    'boston_sullivan_1974': Source(
        key='boston_sullivan_1974',
        title='A new class of solution methods for multicomponent, multistage separation processes',
        author='J. Boston, S. Sullivan',
        edition='The Canadian Journal of Chemical Engineering 52(1), 52-63',
        year=1974,
        doi='10.1002/cjce.5450520108',
        notes='DOI 10.1002/cjce.5450520108 (Crossref, verifie le 01/12/2026).',
    ),
    'fenske_1932': Source(
        key='fenske_1932',
        title='Fractionation of Straight-Run Pennsylvania Gasoline',
        author='M. Fenske',
        edition='Industrial & Engineering Chemistry 24(5), 482-485',
        year=1932,
        doi='10.1021/ie50269a003',
        notes='DOI 10.1021/ie50269a003 (Crossref, verifie le 01/12/2026).',
    ),
    'gilliland_1940': Source(
        key='gilliland_1940',
        title='Multicomponent Rectification Estimation of the Number of Theoretical Plates as a Function of the Reflux Ratio',
        author='E. Gilliland',
        edition='Industrial & Engineering Chemistry 32(9), 1220-1223',
        year=1940,
        doi='10.1021/ie50369a035',
        notes='DOI 10.1021/ie50369a035 (Crossref, verifie le 01/12/2026).',
    ),
    'white_johnson_dantzig_1958': Source(
        key='white_johnson_dantzig_1958',
        title='Chemical Equilibrium in Complex Mixtures',
        author='W. White, S. Johnson, G. Dantzig',
        edition='The Journal of Chemical Physics 28(5), 751-755',
        year=1958,
        doi='10.1063/1.1744264',
        notes='DOI 10.1063/1.1744264 (Crossref, verifie le 01/12/2026).',
    ),
    'zukauskas_1972': Source(
        key='zukauskas_1972',
        title='Heat Transfer from Tubes in Crossflow',
        author='A. Žukauskas',
        edition='Advances in Heat Transfer, 93-160',
        year=1972,
        doi='10.1016/s0065-2717(08)70038-8',
        notes='DOI 10.1016/S0065-2717(08)70038-8 (Crossref, verifie le 01/12/2026).',
    ),
    'varbanov_2004': Source(
        key='varbanov_2004',
        title='Modelling and Optimization of Utility Systems',
        author='P. Varbanov, S. Doyle, R. Smith',
        edition='Chemical Engineering Research and Design 82(5), 561-578',
        year=2004,
        doi='10.1205/026387604323142603',
        notes='DOI 10.1205/026387604323142603 (Crossref, verifie le 01/12/2026).',
    ),
    'mavromatis_kokossis_1998': Source(
        key='mavromatis_kokossis_1998',
        title='Conceptual optimisation of utility networks for operational variations—I. targets and level optimisation',
        author='S. Mavromatis, A. Kokossis',
        edition='Chemical Engineering Science 53(8), 1585-1608',
        year=1998,
        doi='10.1016/s0009-2509(97)00431-4',
        notes='DOI 10.1016/S0009-2509(97)00431-4 (Crossref, verifie le 01/12/2026).',
    ),
    'klemes_1997': Source(
        key='klemes_1997',
        title='Targeting and design methodology for reduction of fuel, power and CO2 on total sites',
        author='J. Klemeš, V. Dhole, K. Raissi, S. Perry, L. Puigjaner',
        edition='Applied Thermal Engineering 17(8-10), 993-1003',
        year=1997,
        doi='10.1016/s1359-4311(96)00087-7',
        notes='DOI 10.1016/S1359-4311(96)00087-7 (Crossref, verifie le 01/12/2026).',
    ),
    'linnhoff_hindmarsh_1983': Source(
        key='linnhoff_hindmarsh_1983',
        title='The pinch design method for heat exchanger networks',
        author='B. Linnhoff, E. Hindmarsh',
        edition='Chemical Engineering Science 38(5), 745-763',
        year=1983,
        doi='10.1016/0009-2509(83)80185-7',
        notes='DOI 10.1016/0009-2509(83)80185-7 (Crossref, verifie le 01/12/2026).',
    ),
    'saidur_2010': Source(
        key='saidur_2010',
        title='A review on compressed-air energy use and energy savings',
        author='R. Saidur, N. Rahim, M. Hasanuzzaman',
        edition='Renewable and Sustainable Energy Reviews 14(4), 1135-1153',
        year=2010,
        doi='10.1016/j.rser.2009.11.013',
        notes='DOI 10.1016/j.rser.2009.11.013 (Crossref, verifie le 01/12/2026).',
    ),
    'lago_2021': Source(
        key='lago_2021',
        title='Forecasting day-ahead electricity prices: A review of state-of-the-art algorithms, best practices and an open-access benchmark',
        author='J. Lago, G. Marcjasz, B. De Schutter, R. Weron',
        edition='Applied Energy 293, 116983 ; pagination de la version arXiv 2008.08004',
        year=2021,
        doi='10.1016/j.apenergy.2021.116983',
        notes='Modele LEAR : section 4.2, eq. 2 et 3, p. 9-10.',
    ),
    'koechlin_2025': Source(
        key='koechlin_2025',
        title='Day-Ahead Electricity Price Forecasting Using Merit-Order Curves Time Series',
        author='G. Koechlin, F. Bovera, P. Secchi',
        edition='arXiv 2512.17758v3',
        year=2025,
        doi='10.48550/arXiv.2512.17758',
        notes='Marche francais 2024 : table 7 p. 25 (naive, ARX, LEAR, courbes).',
    ),
    'arpagaus_2018': Source(
        key='arpagaus_2018',
        title='High temperature heat pumps: Market overview, state of the art, research status, refrigerants, and application potentials',
        author='C. Arpagaus, F. Bless, M. Uhlmann, J. Schiffmann, S. Bertsch',
        edition='Energy 152, 985-1010',
        year=2018,
        doi='10.1016/j.energy.2018.03.166',
        notes='DOI 10.1016/j.energy.2018.03.166 (Crossref, verifie le 01/12/2026).',
    ),
    'quoilin_2013': Source(
        key='quoilin_2013',
        title='Techno-economic survey of Organic Rankine Cycle (ORC) systems',
        author='S. Quoilin, M. Broek, S. Declaye, P. Dewallef, V. Lemort',
        edition='Renewable and Sustainable Energy Reviews 22, 168-186',
        year=2013,
        doi='10.1016/j.rser.2013.01.028',
        notes='DOI 10.1016/j.rser.2013.01.028 (Crossref, verifie le 01/12/2026).',
    ),
    'hart_pyomo_2011': Source(
        key='hart_pyomo_2011',
        title='Pyomo: modeling and solving mathematical programs in Python',
        author='W. Hart, J. Watson, D. Woodruff',
        edition='Mathematical Programming Computation 3(3), 219-260',
        year=2011,
        notes='DOI 10.1007/s12532-011-0026-8 (Crossref, verifie le 01/12/2026).',
    ),
    'lee_idaes_2021': Source(
        key='lee_idaes_2021',
        title='The <scp>IDAES</scp> process modeling framework and model library—Flexibility for process simulation and optimization',
        author='A. Lee, J. Ghouse, J. Eslick, C. Laird, J. Siirola, M. Zamarripa, D. Gunter, J. Shinn, A. Dowling, D. Bhattacharyya, L. Biegler, A. Burgard, D. Miller',
        edition='Journal of Advanced Manufacturing and Processing 3(3)',
        year=2021,
        doi='10.1002/amp2.10095',
        notes='DOI 10.1002/amp2.10095 (Crossref, verifie le 01/12/2026).',
    ),
    'waechter_biegler_2006': Source(
        key='waechter_biegler_2006',
        title='On the implementation of an interior-point filter line-search algorithm for large-scale nonlinear programming',
        author='A. Wächter, L. Biegler',
        edition='Mathematical Programming 106(1), 25-57',
        year=2005,
        notes='DOI 10.1007/s10107-004-0559-y (Crossref, verifie le 01/12/2026).',
    ),
    'pantelides_1988': Source(
        key='pantelides_1988',
        title='The Consistent Initialization of Differential-Algebraic Systems',
        author='C. Pantelides',
        edition='SIAM Journal on Scientific and Statistical Computing 9(2), 213-231',
        year=1988,
        doi='10.1137/0909014',
        notes='DOI 10.1137/0909014 (Crossref, verifie le 01/12/2026).',
    ),
    'hindmarsh_sundials_2005': Source(
        key='hindmarsh_sundials_2005',
        title='SUNDIALS',
        author='A. Hindmarsh, P. Brown, K. Grant, S. Lee, R. Serban, D. Shumaker, C. Woodward',
        edition='ACM Transactions on Mathematical Software 31(3), 363-396',
        year=2005,
        doi='10.1145/1089014.1089020',
        notes='DOI 10.1145/1089014.1089020 (Crossref, verifie le 01/12/2026).',
    ),
    'nocedal_wright_2006': Source(
        key='nocedal_wright_2006',
        title='Numerical Optimization',
        author='J. Nocedal, S. Wright',
        edition='Springer Series in Operations Research and Financial Engineering',
        year=2006,
        isbn='9780387303031',
        notes='DOI 10.1007/978-0-387-40065-5 (Crossref, verifie le 01/12/2026).',
    ),
    'gmehling_2019': Source(
        key='gmehling_2019',
        title='Chemical Thermodynamics for Process Simulation',
        author='J. Gmehling, M. Kleiber, B. Kolbe, J. Rarey',
        edition='Wiley',
        year=2019,
        isbn='9783527343256',
        notes="DOI 10.1002/9783527809479 (Crossref, verifie le 01/12/2026). 2e edition (page de titre) ; le fichier de bibliographie/ porte a tort '2012'.",
    ),
    'tema_8th_1999': Source(
        key='tema_8th_1999',
        title='Standards of the Tubular Exchanger Manufacturers Association',
        author='TEMA',
        edition='8e ed., Tubular Exchanger Manufacturers Association, Tarrytown NY',
        year=1999,
        notes="Sans DOI. 8e edition (1999) : la 10e (2019) n'est pas detenue.",
    ),
    'feidt_2010_be8940': Source(
        key='feidt_2010_be8940',
        title="Refrigerants atmospheriques -- Aerorefrigerants directs secs",
        author='R. Feidt',
        edition="Techniques de l'Ingenieur BE 8 940 v1",
        year=2010,
        notes="Methode de dimensionnement §3.3 (tableaux 3 a 6, eq. 8 a 27) et "
              "exemple resolu §3.3.10, tableaux 7 et 8, pp. BE 8 940-16/-17. "
              "Pas de DOI (collection Techniques de l'Ingenieur).",
    ),
    'jaber_webb_1989': Source(
        key='jaber_webb_1989',
        title='Design of Cooling Towers by the Effectiveness-NTU Method',
        author='H. Jaber, R. L. Webb',
        edition='Journal of Heat Transfer 111(4), 837-843',
        year=1989,
        doi='10.1115/1.3250794',
        notes='DOI 10.1115/1.3250794 (Crossref, verifie le 01/12/2026). '
              'Exemples p. 842 : dimensionnement 35->30 C, Twb 25 C, mw/ma 1 '
              '(KmA/mw 0,76 LMED / 0,74 e-NTU) ; fonctionnement KmA/mw 1,87 -> 25 C.',
    ),
    'merigoux_1999_bm4500': Source(
        key='merigoux_1999_bm4500',
        title='Ventilateurs. Compresseurs -- Notions fondamentales. Dimensionnement',
        author='J.-M. Mérigoux',
        edition="Techniques de l'Ingénieur, traité Génie mécanique, BM 4 500",
        year=1999,
        notes=("§ 3.4 « Exemple général » p. 28-29 : ventilation d'un banc "
               "d'essai (q_m 2,986 kg/s, rho 1,128, q_v 2,78 m3/s, 800 Pa, "
               "N 2 450 tr/min, P 3 kW, eta 0,73, transmission 5 %)."),
    ),
    'hofmann_schlabbach_just_2012': Source(
        key='hofmann_schlabbach_just_2012',
        title='Reactive Power Compensation -- A Practical Guide',
        author='W. Hofmann, J. Schlabbach, W. Just',
        edition='John Wiley & Sons, 2012',
        year=2012,
        isbn='9780470977187',
        notes=("Éq. (8.4) p. 77 : QC = P (tan phi_a - tan phi_d). Exemples chiffrés : "
               "ch. 8 Example 1 p. 83 (moteur 60 kW, 0,6 -> 0,9 : 51 kvar) ; "
               "§ 10.3 p. 118-119 (usine 385 kW, 0,65 -> 0,9, 0,4 kV : 855 A, "
               "264 kvar, 618 A) ; § 10.3.3 Example 3 p. 121. Validation de "
               "Electrical.MotorPFCompensation."),
    ),
    'infante_ferreira_1984': Source(
        key='infante_ferreira_1984',
        title=('Thermodynamic and physical property data equations for '
               'ammonia-lithium nitrate and ammonia-sodium thiocyanate solutions'),
        author='C. A. Infante Ferreira',
        edition='Solar Energy 32(2), p. 231-236',
        year=1984,
        doi='10.1016/s0038-092x(84)80040-7',
        notes=("NH3-LiNO3, X = fraction massique de NH3, T en °C, P en kPa : "
               "pression d'équilibre éq. (11) p. 232 ; chaleur massique éq. (16) "
               "p. 233 ; enthalpie de la solution éq. (17)-(18) p. 233 (zéro : NH3 "
               "liquide saturé à 0 °C et LiNO3 solide à 0 °C). Coefficients relus "
               "sur l'image des pages le 06/12/2026. Validation de "
               "AbsorptionChiller.WorkingPairs_NH3LiNO3 (modèle 'infante_ferreira_1984')."),
    ),
    'sun_1998': Source(
        key='sun_1998',
        title=('Comparison of the performances of NH3-H2O, NH3-LiNO3 and '
               'NH3-NaSCN absorption refrigeration systems'),
        author='D.-W. Sun',
        edition='Energy Conversion and Management 39(5/6), p. 357-368',
        year=1998,
        doi='10.1016/s0196-8904(97)00027-7',
        notes=("Cycle NH3-LiNO3 Tg = 100, Tc = 30, Ta = 25, Te = -5 °C, échangeur "
               "de solution 80 %, 1 kg/min de NH3 : Table 4 p. 362 (états), "
               "Table 5 p. 363 (Qg 29,7138, Qc 18,4611, Qe 18,5974, Qa 29,9067 kW, "
               "COP 0,6247). Enthalpies de NH3 pur sur la référence ASHRAE "
               "(Table 1, b0 = 198,79 kJ/kg à 0 °C), solution sur celle "
               "d'Infante Ferreira (0 à 0 °C) : références mêlées, Qg et Qa "
               "décalés de m1 · b0."),
    ),
    'patek_klomfar_1995': Source(
        key='patek_klomfar_1995',
        title=('Simple functions for fast calculations of selected thermodynamic '
               'properties of the ammonia-water system'),
        author='J. Pátek, J. Klomfar',
        edition='International Journal of Refrigeration 18(4), p. 228-234',
        year=1995,
        doi='10.1016/0140-7007(95)00006-w',
        notes=("NH3-H2O, fractions MOLAIRES d'ammoniac : T(p, x) éq. (6) Table 1, "
               "T(p, y) éq. (7) Table 2, y(p, x) éq. (8) Table 3, hl(T, x) éq. (9) "
               "Table 4, hg(T, y) éq. (10) Table 5 (p. 230-231, relues sur l'image "
               "des pages le 07/12/2026). Zéro d'enthalpie : eau liquide au point "
               "triple (p. 229). Précisions p. 232-234 : 0,5 K, 0,8 K, 1 ‰ en y "
               "(x > 0,2), 4 kJ/kg sur hl, 1 % sur hg - hl. Validation de "
               "AmmoniaWater et WorkingPairs.NH3H2OPair."),
    ),
    'tillner_roth_friend_1998': Source(
        key='tillner_roth_friend_1998',
        title=('A Helmholtz free energy formulation of the thermodynamic '
               'properties of the mixture {water + ammonia}'),
        author='R. Tillner-Roth, D. G. Friend',
        edition='Journal of Physical and Chemical Reference Data 27(1), p. 63-96',
        year=1998,
        doi='10.1063/1.556015',
        notes=("Table 4 « Saturation properties of {water+ammonia} » p. 78-85 : "
               "points de bulle et de rosée (p, ξ'', h', h'') en fraction MASSIQUE "
               "d'ammoniac ; NH3 liquide à 0,01 °C : h' = 343,19 kJ/kg, eau : 0. "
               "Valeurs de contrôle de Pátek & Klomfar 1995 (p. 79 et 82)."),
    ),
    'guillon_1991_b6071': Source(
        key='guillon_1991_b6071',
        title='Asservissements hydrauliques et électrohydrauliques',
        author='M. Guillon',
        edition="Techniques de l'Ingénieur, traité Génie mécanique, B 6 071",
        year=1991,
        notes=("§ 1.1.1 p. 3 : débit d'un distributeur Q = xi s e sqrt(2 dp / rho) ; "
               "§ 3.4 p. 20, exemple : vérin 10 cm2, 15 cm/s, 900 daN, 150 / 10 bar, "
               "servovalve de catalogue à 200 bar sans charge -> Q = 150 cm3/s, "
               "Qn = 150 sqrt(200/50) = 300 cm3/s. Validation de l'option de "
               "catalogue des distributeurs DCV_3_2, DCV_4_2, DCV_4_3_B (VA14)."),
    ),
    'sahin_1994': Source(
        key='sahin_1994',
        title=('An experimental study on the initiation and growth of frost '
               'formation on a horizontal plate'),
        author='A. Z. Sahin',
        edition='Experimental Heat Transfer 7(2), p. 101-119 (doi 10.1080/08916159408946475)',
        year=1994,
        doi='10.1080/08916159408946475',
        notes=("DETENU. Canal 254 x 12,7 mm, plaque d'aluminium froide en bas "
               "(p. 107). Fig. 3 p. 109 : hauteur de givre contre temps, air "
               "286 K, w = 0,0069, Re = 3 700, plaque 248 / 258 / 264 K ; valeurs "
               "lues sur l'image (+/- 0,1 mm). Validation partielle de "
               "Frost.CroissanceDuGivre (VA20)."),
    ),
    'colannino_2006': Source(
        key='colannino_2006',
        title='Modeling of Combustion Systems: A Practical Approach',
        author='J. Colannino',
        edition='CRC Press / Taylor & Francis',
        year=2006,
        isbn='0849333652',
        notes=("DETENU. Reaction 2.15 p. 136 (CH_psi, exces d'air eps, air 79/21) ; "
               "Example 2.3 p. 136, Table 2.2 : psi = 2,5, 15 % d'exces d'air -> O2 "
               "2,56 % humide, 2,95 % sec, H2O 13,1 % humide ; air 59,80 + 196,98 kg "
               "pour 14,54 kg de combustible. Validation de la stoechiometrie de "
               "GasTurbine.Combustor (VA22)."),
    ),
    'kalogirou_2014': Source(
        key='kalogirou_2014',
        title='Solar Energy Engineering: Processes and Systems',
        author='S. A. Kalogirou',
        edition='2e ed., Academic Press / Elsevier',
        year=2014,
        isbn='9780123972705',
        notes=("DETENU (1re ed. 2009, 2e ed. 2014 : page de copyright). Ch. 4, "
               "p. 226 (PDF 231) : eq. 4.11 eta = FR(ta)n - c1 (Ti-Ta)/Gt - c2 "
               "(Ti-Ta)^2/Gt ; ISO 9806-1:1994 admet Ti ou Tm, EN 12975-2:2006 Tm "
               "seulement. Example 4.2 p. 244-245 (PDF 249-250), Tables 4.3 et "
               "4.4 : capteur plan 2 m2, eta = 0,76 - 5,6 (Ti-Ta)/Gt, Ti 50 degC, "
               "K_theta horaire, 19 273,4 kJ/jour. Validation de "
               "SolarThermalCollector, option temperature_basis='inlet' (VA33)."),
    ),
    'biegler_grossmann_westerberg_1997': Source(
        key='biegler_grossmann_westerberg_1997',
        title='Systematic Methods of Chemical Process Design',
        author='L. T. Biegler, I. E. Grossmann, A. W. Westerberg',
        edition='Prentice Hall PTR (reimpression corrigee dec. 1999)',
        year=1997,
        isbn='0134924223',
        notes=("DETENU (PDF scanne, sans couche texte ; page = PDF - 13). "
               "Ch. 8, sec. 8.2.1 p. 245-249 : procede Williams-Otto, eq. 8.1-8.7 "
               "(reacteur CSTR isotherme 674 degR, k1-k3 eq. 8.3, decanteur, "
               "colonne, purge eta). Sec. 8.5.1 p. 285-287 : mode modulaire, "
               "coupure = alimentation du reacteur, substitution directe depuis "
               "FR = 2000 lb/h par constituant, 96 passes a 1e-4, valeur propre "
               "0,903 (Fig. 8.22) ; bilan matiere au point fixe p. 287. "
               "Validation de KernelSequentialSolver (VA38)."),
    ),
    'dewerdt_1984_a1755': Source(
        key='dewerdt_1984_a1755',
        title='Combustibles gazeux -- Gaz naturel',
        author='F. Dewerdt',
        edition="Techniques de l'Ingénieur, traité Génie énergétique, A 1 755",
        year=1984,
        notes=("Tableau 2 p. 3 (constantes ATG 1983 a 1,01325 bar et 273,15 K : "
               "Hi, Hs molaires, facteur de compressibilite Zi, densite) ; tableau 1 "
               "p. 3 (6 gaz distribues en France, PCS kWh/m3) ; exemple resolu p. 6 "
               "(PCS d'un gaz a 6 constituants : 46,9157 MJ/m3, Z = 0,99608). "
               "Validation de NG_Heating_Value (option reference='atg_1983_0C')."),
    ),
    'chiasson_2016': Source(
        key='chiasson_2016',
        title='Geothermal Heat Pump and Heat Engine Systems -- Theory and Practice',
        author='A. D. Chiasson',
        edition='Wiley-ASME Press',
        year=2016,
        isbn='9781118961940',
        notes=("Ch. 5 sondes : Ex. 5.1 p. 150-151 (100 m, 125 mm, k 2,0, rho cp "
               "2,5e6, Tg 15 C, Rb 0,1, -5 000 W : Tf 1,21 C a 50 h ; ts 44 ans, "
               "Tf -16,6 C en regime permanent), Ex. 5.2-5.3 p. 153-154 "
               "(superposition eq. 5.20 : 13,62 C ; 21,03 / 26,03 C). Validation "
               "de BoreholeHeatExchanger."),
    ),
    'simpson_marchi_2013': Source(
        key='simpson_marchi_2013',
        title=('Evaluating the approximation of the affinity laws and improving '
               'the efficiency estimate for variable speed pumping'),
        author='A. R. Simpson, A. Marchi',
        edition='Journal of Hydraulic Engineering (ASCE), manuscrit accepté, '
                'doi:10.1061/(ASCE)HY.1943-7900.0000776',
        year=2013,
        doi='10.1061/(asce)hy.1943-7900.0000776',
        notes=("Lois de similitude éq. (3a-c) p. 4 : Q ~ N, H ~ N², P ~ N³ à "
               "rendement constant. Limite p. 5 (Table 1) : rendement au BEP "
               "83,6 -> 83,5 % pour une grosse pompe (1 525 -> 1 182 tr/min), "
               "56 % prédit contre 52 % mesuré pour une petite pompe de 5,5 kW "
               "à 2 000 tr/min. Validation de FanPower.energy_kWh_variateur."),
    ),
    'gordon_ng_1994': Source(
        key='gordon_ng_1994',
        title='Thermodynamic modeling of reciprocating chillers',
        author='J. M. Gordon, K. C. Ng',
        edition='Journal of Applied Physics 75(6), 2769-2774',
        year=1994,
        doi='10.1063/1.356215',
        notes='DOI 10.1063/1.356215 (Crossref, verifie le 01/12/2026). Eq. 7 '
              'p. 2771 ; Table II p. 2772 (A0, A1, A2 de 30 groupes R-12).',
    ),
    'khonsari_booser_2008': Source(
        key='khonsari_booser_2008',
        title='Applied Tribology: Bearing Design and Lubrication',
        author='M. M. Khonsari, E. R. Booser',
        edition='2e ed., Wiley',
        year=2008,
        isbn='9780470057117',
        notes=("Huiles minerales (FluidPort.oil_properties, 22/12/2026). Ch.2 : "
               "eq. 2.3 de Walther (ASTM D341) p. 31 ; Exemple 2.2 p. 37-38 "
               "(huile turbine legere 31/5,4 cSt : nu65 = 12,794 cSt, "
               "rho65 = 0,836 g/cm3, mu = 10,7 mPa.s) ; Table 2.3 p. 26 "
               "(huiles representatives, densite a 15,6 degC) ; Table 2.6 p. 30 "
               "(classes ISO VG) ; eq. 2.16 p. 43 (dilatation 0,00063 /degC) ; "
               "eq. 2.21 et 2.22 p. 44 (cp et k des huiles de petrole) ; "
               "Exemple 2.3 p. 55-58 (circuit de graissage 200 gpm VG-32)."),
    ),
    'shell_tellus_s2m': Source(
        key='shell_tellus_s2m',
        title='Shell Tellus S2 M 32 / 46 / 68 -- Technical Data Sheet',
        author='Shell Lubricants',
        edition='TDS v3.6 (VG32, 30/12/2022), v3.1 (VG46, 06/10/2014), v2 (VG68)',
        year=2014,
        notes=("Huiles hydrauliques minerales ISO HM, 'Typical Physical "
               "Characteristics' p. 2 : nu0/nu40/nu100 (ASTM D445) et masse "
               "volumique a 15 degC (ISO 12185). VG32 : 338/32/5,4 cSt, "
               "0,875 kg/l ; VG46 : 580/46/6,7 cSt, 0,879 kg/l ; VG68 : "
               "1040/68/8,6 cSt, 0,886 kg/l. Les fiches VG32 et VG68 sont "
               "rangees a cote de celle-ci (meme dossier)."),
    ),
    'emadi_2005': Source(
        key='emadi_2005',
        title='Energy-Efficient Electric Motors',
        author='A. Emadi',
        edition='3rd ed., Revised and Expanded, Marcel Dekker, 2005',
        year=2005,
        isbn='0824757351',
        notes=("Pertes § 2.3 p. 35-42 ; Table 4.3 p. 104 (moteur 50 hp à cinq "
               "charges) ; Table 4.4 p. 105 ; Figure 7.49 p. 244 (rendement du "
               "variateur) ; Table 7.4 p. 265 (pompe 125 hp). Validation de "
               "Electrical.InductionMotor et Electrical.VariableSpeedDrive."),
    ),
    'hughes_drury_2013': Source(
        key='hughes_drury_2013',
        title='Electric Motors and Drives: Fundamentals, Types and Applications',
        author='A. Hughes, B. Drury',
        edition='4th ed., 2013',
        year=2013,
        isbn='9780080983325',
        notes=("Annexe 2, circuit équivalent ; exemple résolu A2.6 p. 401-404 "
               "(440 V, 60 Hz, 4 pôles, 60,46 kW, 86,9 %). Validation de "
               "Electrical.InductionMotorEquivalentCircuit."),
    ),
    'kern_1950': Source(
        key='kern_1950',
        title='Process Heat Transfer',
        author='D. Q. Kern',
        edition='McGraw-Hill, 1950',
        year=1950,
        isbn='0070853533',
        notes=("PDF SCANNE SANS TEXTE, deux pages imprimees par page PDF (PDF 320 "
               "= p. 630-631) : relire sur l'image. Ch. 18 p. 626-637 (chauffe "
               "discontinue, Example 18.1) ; ch. 20 p. 717-723 (cuves a double "
               "enveloppe et serpentins, Examples 20.1 et 20.2). Coquilles "
               "relevees : S = 0,266 p. 636 (son eq. 18.24 donne 0,2577) ; "
               "exposant 2/3 de l'eq. 20.4 p. 722 (0,62 chez towler_sinnott_2022 "
               "eq. 19.70f). Source de Tank.BatchVessel et BatchVesselDesign."),
    ),
    'ashrae_hvac_applications_2007': Source(
        key='ashrae_hvac_applications_2007',
        title='ASHRAE Handbook-HVAC Applications',
        author='ASHRAE',
        edition='2007 SI',
        year=2007,
        notes=(
            "Ch. 49 Service Water Heating : table 8 p. 49.14 (pointe cumulee "
            "par personne), Example 1 et table 9 p. 49.15, Example 6 p. 49.17 "
            "et 49.19, table 10 et eq. (14) p. 49.19 (pages PDF 771 a 776)."
        ),
    ),
    'roustan_2002_j3800': Source(
        key='roustan_2002_j3800',
        title='Agitation. Mélange - Concepts théoriques de base',
        author='M. Roustan, J.-C. Pharamond, A. Line',
        edition="Techniques de l'Ingénieur, J 3 800",
        year=2002,
        notes=("Eq. 9-32 p. 9-12 ; exemples resolus § 5.1-5.6 p. 16-17 ; extrapolation, "
               "tableau 10 p. 21. Source de Tank.Agitator et Tank.AgitatorDesign."),
    ),
    'roustan_2000_j3802': Source(
        key='roustan_2000_j3802',
        title="Agitation. Mélange - Caractéristiques des mobiles d'agitation",
        author='M. Roustan',
        edition="Techniques de l'Ingénieur, formulaire J 3 802",
        year=2000,
        notes="Tableau 3 p. 5-7 : nombres de puissance et de pompage en regime turbulent.",
    ),
    'spirax_sarco_2005': Source(
        key='spirax_sarco_2005',
        title='The Steam and Condensate Loop',
        author='Spirax Sarco',
        edition='2005',
        year=2005,
        notes='Bloc 4 (comptage) lu en image : texte du PDF illisible. Source de Metering.steam_metering.',
    ),
    'webster_1999': Source(
        key='webster_1999',
        title='The Measurement, Instrumentation and Sensors Handbook',
        author='J. G. Webster (éd.)',
        edition='CRC Press',
        year=1999,
        isbn='084932145X',
        notes='Ch. 4 (incertitude) et 28 (debitmetres) ; pages non numerotees.',
    ),
    'neuilly_1999': Source(
        key='neuilly_1999',
        title="Modélisation et calcul de l'incertitude d'un résultat de mesure",
        author='M. Neuilly',
        edition="Techniques de l'Ingénieur, PE 260",
        year=1999,
        notes='Eq. 16 a 18, exemples 8 et 10 p. 17-18.',
    ),
    'priel_1999': Source(
        key='priel_1999',
        title='Incertitudes de mesure et tolérances',
        author='M. Priel',
        edition="Techniques de l'Ingénieur, R 285",
        year=1999,
        notes='Tableau 2, facteur d elargissement k = 2.',
    ),
    'cengel_cimbala_2013_solutions': Source(
        key='cengel_cimbala_2013_solutions',
        title='Fluid Mechanics: Fundamentals and Applications, Solutions Manual',
        author='Y. A. Cengel, J. M. Cimbala',
        edition='3e',
        year=2013,
        notes='Problemes 8-113, 8-116, 8-121, 8-122 (diaphragme, tuyere, Venturi).',
    ),
    'bahadori_insulation_2014': Source(
        key='bahadori_insulation_2014',
        title='Thermal Insulation Handbook for the Oil, Gas, and Petrochemical Industries',
        author='A. Bahadori',
        edition='Gulf Professional Publishing / Elsevier',
        year=2014,
        isbn='9780128000106',
        notes='Epaisseur economique § 1.6-1.7.4 p. 54-64 (methode BS 5422). Errata releves : eq. 1.28-1.29, 1.36, p. 59.',
    ),
    'wang_2001_hvac': Source(
        key='wang_2001_hvac',
        title='Handbook of Air Conditioning and Refrigeration',
        author='S. K. Wang',
        edition='2e éd., McGraw-Hill',
        year=2001,
        isbn='0070681678',
        notes='Ch. 7, Example 7.1 p. 7.51-7.52, table 7.8 p. 7.42 : tube commun primaire/secondaire.',
    ),
    'vedavarz_2007': Source(
        key='vedavarz_2007',
        title='HVAC: Handbook of Heating, Ventilation and Air Conditioning for Design and Implementation',
        author='A. Vedavarz, S. Kumar, M. I. Hussain',
        edition='Industrial Press',
        year=2007,
        isbn='0831131632',
        notes='Ch. 3, Example 9 D p. 3-10 a 3-14 : ventilo-convecteur 4 tubes ; erreurs relevees dans FanCoilDesign.',
    ),
    'ganapathy_2003': Source(
        key='ganapathy_2003', year=2003, author='V. Ganapathy', edition='Marcel Dekker',
        title='Industrial Boilers and Heat Recovery Steam Generators: Design, Applications, and Calculations',
        isbn='0824708148',
        notes="Q7.35 : tirage net d'une cheminée."),
    'bee_thermal_utilities_2016': Source(
        key='bee_thermal_utilities_2016', year=2016, author='Bureau of Energy Efficiency', edition='BEE, Inde',
        title='Energy Efficiency in Thermal Utilities',
        notes="Ch. 4 p. 99-104 : four de réchauffage ; § 5.5 p. 127 : perte de paroi. Pages PDF : p. 39-42, chaudière au fioul (méthode indirecte) ; p. 87, vapeur de revaporisation."),
    'cengel_boles_2011_solutions': Source(
        key='cengel_boles_2011_solutions', year=2011, author='Y. A. Cengel, M. A. Boles',
        edition='7e éd., McGraw-Hill', title='Thermodynamics: An Engineering Approach, Solutions Manual',
        notes="Problèmes 15-31, 15-57, 15-65, 15-66. La pagination repart de 1 à chaque chapitre (ch. 11 : "
              "page du fichier = 1304 + numéro). Problème 11-26 p. 11-19 (VB175). VB177 : problème 11-25 "
              "p. 11-18, l'en-tête dit R-134a mais les enthalpies imprimées sont celles du R-22 ; la page "
              "ne reproduit pas les données du cycle réel (a)."),
    'auber_1993_d5034': Source(key='auber_1993_d5034', title="Installations électriques BT. Choix et mise en œuvre des matériels", author='R. Auber, C. Rémond', edition="Techniques de l'Ingénieur, D 5 034", year=1993, notes="Tableaux 11 à 14 p. 16-17 : intensités admissibles et facteurs de température de la NF C 15-100."),
    'rishel_2006': Source(key='rishel_2006', title='HVAC Pump Handbook', author='J. B. Rishel, T. H. Durkin, B. L. Kincaid', edition='McGraw-Hill', year=2006, isbn='9780071457842', notes="p. 251 (éq. 9.3), p. 282 (éq. 10.1 ; 1636 tr/min et 9,35 in imprimés à tort), p. 285 (table 10.1), p. 602-604. Source de Pump.PumpSelectionDesign et ControlledCirculator."),
    'volk_2005': Source(key='volk_2005', title='Pump Characteristics and Applications', author='M. Volk', edition='2e éd., Taylor & Francis', year=2005, isbn='9780824727550', notes="Fig. 2.7 p. 87 (courbes Goulds), Example 2.6 p. 124-125, p. 153. Validation de Pump.PumpSelectionDesign."),
    'bannwarth_2005': Source(key='bannwarth_2005', title='Liquid Ring Vacuum Pumps, Compressors and Systems', author='H. Bannwarth', edition='Wiley-VCH, ISBN 3-527-31249-8', year=2005, isbn='3527312498', notes="Examples 1.17 et 1.18 p. 82-96, fig. 3-38 p. 193, Examples 6.1 et 6.2 p. 333-335. Source de Pump.VacuumSuctionLoad, LiquidRingVacuumPump et VacuumVesselPumpDown."),
    'mccabe_smith_harriott_2001': Source(key='mccabe_smith_harriott_2001', title='Unit Operations of Chemical Engineering', author='W. L. McCabe, J. C. Smith, P. Harriott', edition='6e éd., McGraw-Hill', year=2001, isbn='9780071181730', notes="Ch. 24 (séchage) p. 778 à 800, Examples 24.1 et 24.3 ; page imprimée = page du fichier - 16."),
    'mujumdar_2006': Source(key='mujumdar_2006', title='Handbook of Industrial Drying', author='A. S. Mujumdar (éd.)', edition='3e éd., Taylor & Francis (CRC Press)', year=2006, isbn='1574446681', notes="Pages non numérotées dans le fichier. Ch. 5 table 5.10 (page 146 du fichier) et fig. 5.5 (page 149) : séchoir à bande, masse volumique humide non dite. Ch. 7 § 7.9, tables 7.7 et 7.8 (page 188) : tambour."),
    'aiche_rotary_dryers_2006': Source(key='aiche_rotary_dryers_2006', title='AIChE Equipment Testing Procedure - Continuous Direct-Heat Rotary Dryers: A Guide to Performance Evaluation', author='American Institute of Chemical Engineers', edition='3e éd., AIChE', year=2006, notes="Éq. 19 p. 29 imprimée avec 0,3 au lieu de 0,35 (exemple p. 37). § 802 p. 35 à 37 : essai d'un tambour de 3,35 x 18,3 m."),
    'dincer_zamfirescu_2015': Source(key='dincer_zamfirescu_2015', title='Drying Phenomena: Theory and Applications', author='İ. Dinçer, C. Zamfirescu', edition='Wiley', year=2015, isbn='9781119975861', notes="Example 3.2 p. 150 et 151 : durée de séchage à deux périodes."),
    'pays_1994_d4520': Source(key='pays_1994_d4520', title="Câbles de transport d'énergie. Technologies. Caractéristiques", author='M. Pays', edition="Techniques de l'Ingénieur, D 4 520", year=1994, notes="Tableau 1 p. 4 (cuivre, aluminium) ; tableau 12 p. 22 ; tableau 13 et éq. 16 p. 22-23 (résistances linéiques NF C 32-013)."),
    'ma_bai_2018': Source(key='ma_bai_2018', title='Energy-saving Principles and Technologies for Induction Motors', author='W. Ma, L. Bai', edition='Wiley', year=2018, isbn='9781118981030', doi='10.1002/9781118981047', notes="Example 7.1 p. 165-167, éq. 7.4 : pertes et chute de tension d'un câble, avant et après compensation."),
    'hughes_hiley_2012': Source(key='hughes_hiley_2012', title='Hughes Electrical and Electronic Technology', author='E. Hughes, J. Hiley, K. Brown, I. McKenzie Smith', edition='11e éd., Pearson', year=2012, isbn='9780273755104', notes="Page imprimée = page PDF - 21. Transformateur : éq. 32.15 à 32.19 et Examples 32.6 et 32.7 p. PDF 683-685 (rendement, charge de rendement maximal). Erreur de l'ex. 32.7 : 3,86 kW de pertes Joule au lieu des 3,84 de l'ex. 32.6."),
    'waide_brunner_2011': Source(key='waide_brunner_2011', title='Energy-Efficiency Policy Opportunities for Electric Motor-Driven Systems', author='P. Waide, C. U. Brunner', edition="Agence internationale de l'énergie, Energy Efficiency Series", year=2011, notes="Page imprimée = page PDF - 2. Table 32 p. PDF 93 : rendements minimaux IE2 et IE3, 50 Hz, 2, 4 et 6 pôles, repris du règlement (CE) n° 640/2009, avec son calendrier."),
    'sumper_baggini_2012': Source(key='sumper_baggini_2012', title='Electrical Energy Efficiency: Technologies and Applications', author='A. Sumper, A. Baggini', edition='John Wiley & Sons', year=2012, isbn='9780470975510', notes="Chap. 13 (Hanzelka, Szpyra et al.), Examples 1 à 3 p. 382-390 : compensation centralisée, répartie, résonance."),
    'desai_audit': Source(key='desai_audit', title='Handbook of Energy Audit', author='S. Desai', edition='McGraw Hill Education (India), ISBN 978-93-392-2133-1', year=2015, isbn='9789339221331', notes="Page imprimée = page du PDF − 26. Examples 2.1 à 2.3 p. 64-71, tableau 7.10 p. 161, 9.1 et 9.2 p. 200-201, 11.1 et 11.2 p. 241-242, 11.3 p. 248, 11.4 p. 254, 12.A.1 à 12.A.4 p. 265-272, étude de cas p. 125, 7.1 p. 150-151, tableaux 7.5 et 7.9 p. 155 et 157, 7.4 et 7.5 p. 158-159 (pages du PDF). Erreurs : 12.A.3 (10,94 kW pour 83,95), 12.A.4 (lit/h pour lit/min), tableau 2.3 (VAN à 16 %), 11.3 (27 300 kWh pour 26 786), 7.1 (541 200 kJ/h pour 703 560), 7.4 (case de 2 m/s lue pour 2,5 m/s, coût multiplié par le rendement), p. 125 (968 kWh/t pour 1 033)."),
    'doty_2016': Source(key='doty_2016', title='Commercial Energy Auditing Reference Handbook', author='S. Doty', edition='3e éd., The Fairmont Press, ISBN 0-88173-756-9', year=2016, isbn='9781498769266', notes="Page imprimée = page PDF - 27. Rejoués (pages PDF) : p. 106, 148, 159, 205, 402, 414, 485, 488, 514, 542, 565, 574 à 579, 584, 645 à 649, 665, 681, 719, 720, 984, 998, 999. Erreurs : p. 565 (937,5 W ajoutés à des Btu/h), p. 205 (1,4 % au lieu de 1,67 %), p. 542 (30 % au lieu de 23 %), p. 148 (U de toiture appliqué au mur haut), p. 574 (hauteur entière pour deux ouvertures égales, débit 41 % trop fort), p. 999 (13 464 Btu/h au lieu de 134 644). Free-cooling à eau (WatersideEconomizer) : p. 141 à 143, 300 à 308 (fig. 9-14 et 9-15), 342-343 (ex. B), 797 (ex. 1), climats p. 1004. Erreurs : fig. 9-14 et 9-15 (classe à 37,3 °F comptée malgré une limite de 37 °F), ex. 2 p. 797 (Chicago : 4 143 h lues dans la colonne sèche, 4 869 h humides)."),
    'krarti_2011': Source(key='krarti_2011', title='Energy Audit of Building Systems: An Engineering Approach', author='M. Krarti', edition='2e éd., CRC Press', year=2011, isbn='9781439828717', notes="Chap. 5 : Examples 5.1 p. 5-6 (condensateurs), 5.3 p. 5-18 (éclairage), 5.6 p. 5-30 (pertes d'un câble), 5.2 p. 5-10 (moteur), 5.5 p. 5-26 (transformateur) ; chap. 8 et 9 : Examples 8.2, 9.2, 9.3 (chaudière, groupes froids). Pages PDF : 2.1 à 2.8, 2.10 et 2.11 p. 48-63 (factures), 3.5 p. 79, 4.1 p. 93, 6.3 et 6.4 p. 163-164, 6.5 p. 165-166, 13.2 et 13.3 p. 303-306, 12.1 p. 286 (stockage de glace), 5.4 et table 5.6 p. 120-121 (lumière du jour), 7.1 à 7.5 p. 182-195 (ventilateurs, registres, gaines), 9.1 p. 221-223 (pompage), 13.1 p. 302, 14.1 à 14.3 p. 317-322 (récupération), 6.1 p. 143-145 (étanchéité), 6.2 p. 153 (degrés-jours), 10.2 p. 248, 15.1 et 15.3 p. 326-330 (eau chaude), 16.1 et 16.2 p. 341-342. Erreurs : 6.1 (débits à 4 Pa intervertis, Cs 0,0266 imprimé pour 0,0299), 7.1 (33 728 kWh, consommation restante donnée comme économie, pour 114 867), 9.1 (6 250 $ : rendement du moteur oublié, 6 963), 14.1 (70 000 $ imprimés pour 90 000), 14.2 (21 021 CCF pour 12 154 et 2,1 ans pour 4,1), 14.3 (heures du tableau différentes de celles de l'énoncé, gaz à 1 puis 3 $/MMBtu, 0,55 puis 0,45 pouce d'eau), 13.2 (chaudière à 65 % dans le corrigé, 70 % dans l'énoncé), 13.3 (rendement de chaudière oublié dans l'appoint de chaleur, janvier : 8 614 gal pour 12 304), 2.4 (2 050 $ pour 1 550, clause gardée), 2.8 (26 037,55 $ recopiés pour 25 316,54), 2.10 (taxe 8,05 $ pour 1,97), 3.5 (VAN 3 682 pour 3 629 $), 4.1 (pente 570 pour 738 kWh/DJ), 6.4 (EER 8 pris pour un COP)."),
    'kreider_2001': Source(key='kreider_2001', title='Handbook of Heating, Ventilation, and Air Conditioning', author='J. F. Kreider (éd.)', edition='CRC Press', year=2001, isbn='9780849395840', notes="Chap. 4.1, p. PDF 211-212 : excès d'air d'après O2, N2 et CO, éq. (4.1.5), Example 2 ; table 4.1.4, CO2 des fumées selon le combustible et l'excès d'air."),
    'barma_2017': Source(key='barma_2017', title="A review on boilers energy use, energy savings, and emissions reductions", author='M. C. Barma, R. Saidur, S. M. A. Rahman, A. Allouhi, B. A. Akash, S. M. Sait', edition='Renewable and Sustainable Energy Reviews', year=2017, doi='10.1016/j.rser.2017.05.187', notes="Tables 5 et 6, p. PDF 7 : pertes de Siegert de deux chaudières, coefficient 0,53. Table 6 : 16,2 % publiés, 15,7 % avec ses propres données."),
    'robertson_1981': Source(key='robertson_1981', title='Boiler Efficiency and Safety: A Guide for Managers, Engineers and Operators responsible for Small Steam Boilers', author='W. S. Robertson (éd.)', edition='Macmillan', year=1981, isbn='9781349047925', doi='10.1007/978-1-349-04790-1', notes="P. 29 (PDF 37) : coefficient de Siegert du fioul imprimé 0,17. Faux : son exemple (320 °C, CO2 11 %, air 20 °C) lit 21 % de pertes totales sur l'abaque ; 0,17 donnerait 4,6 % de pertes sensibles."),
    'dutta_2023': Source(key='dutta_2023', title='Energy Efficiency and Conservation in Metal Industries: With Selected Cases of Investment Grade Audit', author='S. K. Dutta, J. Saxena, B. K. Choudhury', edition='CRC Press, ISBN 978-0-367-74324-6', year=2023, isbn='9780367743246', doi='10.1201/9781003157137', notes="Page imprimée = page PDF - 19. Chap. 5, études 5.1 à 5.8, p. PDF 152 à 164. Erreur p. 159 : 1 461 600 kWh/an recopiés du cas précédent, 280 000 en vérité."),
    'ashok_kumar_ganesan_2023': Source(key='ashok_kumar_ganesan_2023', title='Energy Audit and Management: Concept, Methodologies, Procedures, and Case Studies', author='L. Ashok Kumar, G. Ganesan (éd.)', edition='CRC Press, ISBN 978-1-032-06779-7', year=2023, isbn='9781032067797', doi='10.1201/9781003203810', notes="Page imprimée = page PDF - 17. Retours de onze actions, p. PDF 72 à 186 ; four à induction p. 156. Erreur p. 95 : passer de 2 à 4 cycles de concentration économise 33 % de l'appoint, pas 50 %."),
    'capehart_2008': Source(key='capehart_2008', title='Guide to Energy Management', author='B. L. Capehart, W. C. Turner, W. J. Kennedy', edition='5e éd., version internationale, The Fairmont Press, ISBN 0-88173-563-9', year=2008, isbn='0881735639', notes="Page imprimée = page PDF - 9. Rejoués (pages PDF) : 3-1 p. 121, 3-2 p. 132, 3-3 p. 136 (factures), 4.10 et 4.11 p. 158-164, 5-2 à 5-4 p. 226-236, 6-3 p. 263, 6-5 et 6-6 p. 271, 8-2 p. 303, 9-1 p. 330, 11-1 à 11-3 et 11-6 p. 381-389, 12-2 p. 403. Erreurs : 6-3 (1 800 000 kJ pour 36,3 GJ), 8-2 (7,1 % pour 23,2 %), 9-1 (total sans l'électricité), 11-3 (29,94 W/m pour 43,8)."),
    'thumann_2013': Source(key='thumann_2013', title='Handbook of Energy Audits', author='A. Thumann, T. Niehus, W. J. Younger', edition='9e éd., The Fairmont Press, ISBN 0-88173-685-6', year=2013, isbn='0881736856', notes="SIM 4-2 et 4-3 p. PDF 71-72 (page imprimée = page PDF - 2) : rejoués. SIM 2-1 p. PDF 27-28 (facteur de charge). Erreurs : SIM 4-2 oublie les 80 000 $ dans la valeur actuelle du choix 2 ; SIM 2-1 écrit 200 kW pour 2 000 ; SIM 6-5 imprime 364 000 Btu/h pour 354 000 (20 %). Pages imprimées : 6-5 p. 168-169, 7-2 p. 200, 8-1 p. 220-222 : rejoués. SIM 6-2, 6-3, 6-4, 8-2 et 8-3 : résultats lus sur abaque, non rejoués."),
    'shapiro_2016': Source(key='shapiro_2016', title='Energy Audits and Improvements for Commercial Buildings', author='I. M. Shapiro', edition='John Wiley & Sons, ISBN 978-1-119-08416-7', year=2016, isbn='9781119084167', notes="Page imprimée = page PDF - 12. P. PDF 75 (test d'étanchéité), 211 (part d'eau chaude). Chap. 16, p. PDF 260-261 : éclairage, remplacement d'un moteur, S = D (1 - Ee/En)."),
    'jayamaha_2007': Source(key='jayamaha_2007', title='Energy-Efficient Building Systems: Green Strategies for Operation and Maintenance', author='L. Jayamaha', edition='McGraw-Hill', year=2007, isbn='9780071482820', notes="Décalage NON constant : page imprimée = page PDF - 10 aux ch. 3 et 4, - 9 au ch. 5, - 8 au ch. 6, - 7 au ch. 8 (PDF 218 = p. 211), - 4 à l'annexe A (Table A.1 : PDF 279, imprimée 275, IMAGE sans couche de texte). Rejoués (pages PDF) : 2.2 p. 47, 3.5 p. 102, 4.4 p. 138, 4.5 p. 142, 5.1 et 5.2 p. 150-152, 6.5 à 6.7 p. 184-188, 7.1 p. 202, 7.3 p. 204, 8.1 p. 217, 8.4 p. 227, 8.5 p. 230. Free-cooling à eau p. 157-158, sans cas chiffré. Erreurs : tableau 5.1 (4,4 kW pour 2,8 à 400 et 300 RT), 3.5 (2,6 kg/h de fioul écrits en L/h), 7.1 (coût annuel d'une lampe 8,87 $ pour 8,76), 8.4 (prime de 1 $/kW dans l'énoncé, 10 $/kW dans le calcul)."),
    'rossiter_jones_2015': Source(key='rossiter_jones_2015', title='Energy Management and Efficiency for the Process Industries', author='A. P. Rossiter, B. P. Jones (éd.)', edition='John Wiley & Sons / AIChE', year=2015, isbn='9781118838259', notes="Page imprimée = page PDF - 22. Rejoués (pages PDF) : p. 210-211 (pompes de recirculation), 214 (vanne ou vitesse), 221 (aubages ou variateur), 226 (gros ventilateur), 247-249 (prix de la vapeur, turbine). Erreur p. 210 : 256 kW par pompe, 259,8 avec son éq. 15.1."),
    'turner_2005': Source(key='turner_2005', title='Energy Management Handbook', author='W. C. Turner (éd.)', edition='5e éd., The Fairmont Press', year=2005, isbn='9780881734607', notes="Page imprimée = page PDF - 19. Aucune édition plus récente dans la bibliothèque. Rejoués (pages PDF) : p. 153-154, 184-185 ex. 1, 202-205 ex. 6 et 7 (cogénération), 246-247, 309, 315, 328-329, 409-413 (éclairage), 488-490. Erreur p. 154 : eau évaporée calculée avec l'enthalpie totale de la vapeur, 92 lb/h pour 124. § 11.17 p. PDF 319 : coût annuel d'un ventilateur de 100 hp selon quatre réglages du débit."),
    'abbes_2023': Source(key='abbes_2023', title='Énergies renouvelables : rappels de cours et exercices corrigés', author='D. Abbes, N. Waldhoff, A. Davigny, B. Francois', edition='Ellipses', year=2023, isbn='9782340076273', notes="Chap. 2, problèmes 3 à 5 corrigés p. 90-99 : capacité de batterie, sections de câbles en continu."),
    'zobaa_bansal_2011': Source(key='zobaa_bansal_2011', title='Handbook of Renewable Energy Technology', author='A. F. Zobaa, R. C. Bansal (éd.)', edition='World Scientific', year=2011, isbn='9789814289061', notes="Chap. 9, Example 9.1 p. 216-217 : batterie d'un site isolé."),
    'kreith_goswami_2007': Source(key='kreith_goswami_2007', title='Handbook of Energy Efficiency and Renewable Energy', author='F. Kreith, D. Y. Goswami (éd.)', edition='CRC Press', year=2007, isbn='9780849317309', notes="Chap. 10, p. PDF 414 (10-17) : puissance de ventilateurs et de pompes en % du nominal, de 30 à 100 % du débit, selon le réglage (aubages, registre ou vanne, variateur)."),
    'beggs_2009': Source(key='beggs_2009', title='Energy: Management, Supply and Conservation', author='C. Beggs', edition='2e éd., Butterworth-Heinemann', year=2009, isbn='9780750686709', notes="Chap. 14, éq. 14.6-14.9, Examples 14.5 et 14.6 p. 307-309 : méthode du flux lumineux. Rejoués (pages PDF) : 6.2 et 6.3 p. 121-124, 8.5 et 8.6 p. 159-162, 10.1, 10.2, 10.5 à 10.7 p. 192-212, 11.1, 11.3 à 11.6 p. 222-236, 12.2 p. 255, 13.1 p. 288 et fig. 13.11 à 13.13 (stockage de glace), 14.3 p. 304-305 ; 10.4 p. 201-203, 12.1 p. 245-247, 12.3 p. 256-260. Erreurs : 10.6 (tube nu, 625 W/m pour 344), 10.7 (retour 0,638 an pour 0,567), 10.4 (surface en m³, base de 15,5 °C dite sans apports), 12.3 (454,14 kW imprimé pour 456,14 ; chaudière d'appoint oubliée : 4,70 et 5,57 ans pour 3,8 et 5,02)."),
    'la_toison_1997_c3341': Source(key='la_toison_1997_c3341', title='Éclairage. Matériel et projets', author='M. La Toison', edition="Techniques de l'Ingénieur, C 3 341", year=1997, notes="§ 2.1.3 et 2.1.4 p. 9-11 : indice du local, tableau 3, projet d'un bureau."),
    'couper_2010': Source(
        key='couper_2010', title='Chemical Process Equipment: Selection and Design', author='J. R. Couper, W. R. Penney, J. R. Fair, S. M. Walas',
        edition='2e éd. révisée, Butterworth-Heinemann', year=2010,
        isbn='9780123725066',
        notes="Ch. 5 (transport des solides) p. 66 a 76, Examples 5.2 a 5.4 ; § 12.3 (broyage) p. 365, Example 12.1. Example 5.4 : masse volumique oubliee dans la vitesse de bande."),
    'coulson_richardson_vol2_2002': Source(
        key='coulson_richardson_vol2_2002', title="Coulson and Richardson's Chemical Engineering, Volume 2: Particle Technology and Separation Processes", author='J. F. Richardson, J. H. Harker, J. R. Backhurst',
        edition='5e éd., Butterworth-Heinemann', year=2002,
        isbn='9780750644457',
        notes="Lois de broyage eq. 2.3 a 2.6 p. 100 a 102, Example 2.1."),
    'saudemont_2002': Source(
        key='saudemont_2002', title='Manutention mécanique continue de produits en vrac', author='Saudemont',
        edition="Techniques de l'Ingénieur, AG 7 511", year=2002,
        notes="§ 4 p. 13 a 16 : vis, elevateur a godets (tableau 2, coquilles sur te et Tmaxi), bande."),
    'vergnes_puissant_2002': Source(
        key='vergnes_puissant_2002', title='Extrusion. Extrusion monovis (partie 1)', author='B. Vergnes, S. Puissant',
        edition="Techniques de l'Ingénieur, AM 3 650", year=2002,
        notes="Bilan energetique § 2.3.2 p. 11 ; surface d'echange et temperature moyenne absentes de l'exemple."),
    'leclerc_1999_filtration': Source(
        key='leclerc_1999_filtration',
        title='Filtration sur support. Aspects theoriques',
        author='D. Leclerc',
        edition="Techniques de l'Ingenieur, traite Genie des procedes, J 3 501",
        year=1999,
        notes=("15 p. Eq. (20) Kozeny-Carman, (27) perte de charge, (32)-(34) "
               "pression constante ; exemples resolus p. 13-14. Source de "
               "Separation.cake_filtration."),
    ),
    'badr_ahmed_2015': Source(
        key='badr_ahmed_2015',
        title='Pumping Machinery Theory and Practice',
        author='H. M. Badr, W. H. Ahmed',
        edition='John Wiley & Sons, ISBN 978-1-118-93208-7',
        year=2015,
        isbn='9781118932087',
        notes=("Example 7.1 p. 235-237 et 7.2 p. 237-239 : pompes a piston simple "
               "effet (debit, glissement). Validation de Pump.VolumetricPump."),
    ),
}


def list_sources():
    """Cles de toutes les sources connues, triees."""
    return sorted(_SOURCES)


def get_source(key):
    """Retourne la source correspondant a `key`.

    Leve `UnknownSourceError` si la cle est inconnue : on ne fabrique jamais
    une citation vide.
    """
    try:
        return _SOURCES[key]
    except KeyError:
        raise UnknownSourceError(
            f"source inconnue : {key!r}. Sources connues : {', '.join(list_sources())}"
        ) from None


def cite(key, chapter='', section='', table='', page='', note=''):
    """Construit une citation verifiee.

    La cle est validee immediatement : une faute de frappe echoue ici, pas
    silencieusement au moment du rendu.
    """
    source = get_source(key)
    return Citation(
        source=source,
        chapter=str(chapter) if chapter != '' else '',
        section=section,
        table=table,
        page=str(page) if page != '' else '',
        note=note,
    )
