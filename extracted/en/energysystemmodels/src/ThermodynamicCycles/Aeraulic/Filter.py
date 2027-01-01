"""Filtre CTA : perte de charge propre, loi Kv, encrassement, type ASHRAE.

Loi propre (historique, defaut inchange bit pour bit)
-----------------------------------------------------
    delta_P = delta_P_nominal * (Qv/Qv_nominal)^n

Loi Kv (option, ``kv`` renseigne)
---------------------------------
Meme forme que la loi Kt des registres iris (``IrisDamper``), generalisee a
l'exposant n :

    Qv[m3/h] = kv * delta_P[Pa]^(1/n)    <=>    delta_P = (Qv/kv)^n

``kv`` est le debit (m3/h) qui donne 1 Pa. C'est une DONNEE CONSTRUCTEUR,
equivalente au couple (delta_P_nominal, Qv_nominal) : kv = Qv_nom / dP_nom^(1/n).
L'exposant n vaut 1 pour un media fibreux en regime visqueux — formule de
Fuks-Stechkina, delta_P proportionnel a la vitesse de filtration (Idel'chik,
ch.12, par.30, p.787) — et tend vers 2 pour un media grossier en regime
turbulent. Il se saisit ; aucune valeur n'est imposee par type.

Encrassement (option, ``loading_curve`` renseignee)
---------------------------------------------------
Courbe MESUREE delta_P = f(z_d) au debit de reference, z_d etant la masse de
poussiere retenue par m2 de section frontale (kg/m2) — c'est la grandeur des
essais de colmatage (ISO 16890-3, ASHRAE 52.2 DHC ; Idel'chik Diagram 12.13).
La courbe est interpolee lineairement entre ses points et ramenee au debit
courant par la loi en n :

    delta_P(Qv, z_d) = delta_P_courbe(z_d) * (Qv/Qv_ref)^n

Hors de la plage mesuree de z_d, le calcul LEVE (``FilterLoadingOutOfRangeError``) :
une extrapolation de colmatage n'est pas une donnee.

LIMITE DECLAREE : n est pris constant pendant le colmatage. Le gateau de
poussiere est un milieu poreux visqueux, n devrait glisser vers 1 ; aucune
source detenue ne chiffre ce glissement.

Type de filtre (option, ``filter_type``)
----------------------------------------
Plages typiques de resistance initiale et finale par type de media, ASHRAE
2024 HVAC S&E ch.29 Table 2 (p.29.6). Elles servent de CONTROLE de
plausibilite (drapeaux dans le ``df``), jamais de valeur par defaut.

Classe de filtre (option, ``filter_class``)
-------------------------------------------
``FILTER_CLASSES`` couvre les classes en usage :

* EN 779:2012 G2-G4, M5-M6, F7-F9 avec leur correspondance ISO 16890
  (Grossier, ePM10, ePM2,5, ePM1 : plages d'efficacite) ;
* EN 1822 E10-E12 (EPA), H13-H14 (HEPA), U15-U17 (ULPA) : efficacite,
  penetration et coefficient d'epuration a la MPPS, integraux et locaux ;
* ISO 16890 « ISO ePM1 70 % », « ISO Grossier 60 % »... : resolue vers les
  classes EN 779 equivalentes (``en779_for_iso16890``) ;
* MERV 1-16 (ASHRAE 52.2) et ISO 29463 35H/40H, via ASHRAE 2024 ch.29.

Source des classes EN 779 / ISO 16890 / EN 1822 : support de formation
Z. Hadid, p.28-29 — source SECONDAIRE, les normes elles-memes ne sont pas
detenues. G1 et la classification energetique Eurovent (A+ a E) n'y figurent
pas : elles levent ``UnsupportedFilterClassError``.

ECART DOCUMENTE, NON CORRIGE : U17, valeur locale, l'efficacite imprimee
(99,999975 %) contredit la penetration (0,0001 %) et le coefficient
(1 000 000) imprimes sur la meme ligne, coherents entre eux (99,9999 %).
``FILTER_CLASSES`` garde la valeur imprimee ;
``mpps_local_efficiency_from_penetration`` donne la valeur coherente.

La classe renseigne l'efficacite ; elle ne fixe AUCUNE perte de charge. Le
rattachement a un type de la Table 2 (plages de dP) n'existe que pour MERV,
H13-U17 (groupes HEPA/ULPA) et ISO 35H/40H ; pour EN 779, ISO 16890 et
E10-E12, aucune source detenue ne le donne : ``filter_types_for_class`` leve.

dP final (p.31 du meme support) : « valeur limite fournie par le
constructeur, max 2 x dP nominal » -> drapeau ``final_within_2x_initial``.

VALIDATION (loi propre, n = 2)
------------------------------
L. Jayamaha, *Energy-Efficient Building Systems* (McGraw-Hill, 2007), ch. 6
(``jayamaha_2007``), test/Reference/test_vb179_filtre_serpentin_jayamaha.py
(25/12/2026, VB179), calculé / publié :
* Example 6.2 p. 163, filtre à média de 50 Pa au débit nominal de 10 m3/s :
  50 / 50 Pa, pression du ventilateur 450 / 450 Pa sans le filtre ;
* Example 6.3 p. 165, résistance de 200 Pa à 2,5 m/s ramenée à 1,0 m/s
  (loi en v², ici une batterie froide) : 32 / 32 Pa, réduction 168 / 168 Pa.
ERREUR DE L'OUVRAGE (Example 6.2) : l'économie de ventilateur imprimée, 1,5 kW
par P2 = P1 (p2/p1)^1,5, suppose un débit tombé à 9,49 m3/s ; au débit de
conception conservé elle vaut 1,0 kW (``FanPower``, même test).
Les lois Kv et d'encrassement et les classes de filtre n'ont pas de cas chiffré
publié rejoué : elles sont vérifiées contre les tables citées plus haut.
"""

import bisect
import re

from ThermodynamicCycles.Aeraulic._singular_base import SingularLossBase
from ThermodynamicCycles.References import cite


class FilterLoadingOutOfRangeError(ValueError):
    """Masse de poussiere hors de la plage de la courbe de colmatage."""


class UnsupportedFilterClassError(ValueError):
    """Classe de filtre sans correspondance dans les sources detenues."""


CITATION_TABLE_2 = cite(
    'ashrae_hvac_systems_equipment_2024', chapter=29,
    section='Air Cleaners for Particulate Contaminants',
    table='Table 2 Typical Properties and Operating Conditions for Media Filters',
    page='29.6')

CITATION_HEPA_CLASSES = cite(
    'ashrae_hvac_systems_equipment_2024', chapter=29,
    section='HEPA and ULPA filters', page='29.5',
    note="EN 1822-1 H13 >= 99,75 % a la MPPS ; ISO 29463-1 35H >= 99,95 %, "
         "40H >= 99,99 % ; HEPA 300 mm : resistance initiale 125 a 250 Pa.")

CITATION_FUKS_STECHKINA = cite(
    'idelchik', chapter=12, section='par. 30, formule de Fuks-Stechkina',
    page=787, note='delta_P proportionnel a la vitesse de filtration (n = 1).')

CITATION_LOADING_DATA = cite(
    'idelchik', chapter=12, table='Diagram 12.13', page=823,
    note="Filtres modulaires Fc : delta_P = f(z_d) a q = 6000 m3/(m2.h).")


# ASHRAE 2024 HVAC S&E ch.29, Table 2, p.29.6 — valeurs telles qu'imprimees.
# (min, max) en Pa ; une valeur unique imprimee donne min == max.
ASHRAE_2024_MEDIA_FILTERS = {
    'panel': {
        'label': 'Panel', 'merv': (1, 6),
        'initial_Pa': (13.0, 63.0), 'final_Pa': (125.0, 250.0),
        'duct_velocity_m_s': (1.5, 2.5),
    },
    'renewable': {
        'label': 'Low-efficiency renewable/cleanable', 'merv': (4, 6),
        'initial_Pa': (100.0, 125.0), 'final_Pa': (125.0, 250.0),
        'duct_velocity_m_s': (1.5, 2.5),
    },
    'extended_surface': {
        'label': 'Extended-surface', 'merv': (7, 16),
        'initial_Pa': (63.0, 250.0), 'final_Pa': (125.0, 375.0),
        'duct_velocity_m_s': (0.0, 3.0),  # imprime « up to 3 »
    },
    'electret': {
        'label': 'Electret', 'merv': (5, 16),
        'initial_Pa': (50.0, 250.0), 'final_Pa': (125.0, 375.0),
        'duct_velocity_m_s': (1.5, 2.5),
    },
    'hepa_ulpa': {
        'label': 'HEPA/ULPA', 'merv': None,  # « More efficient than MERV 16 »
        'initial_Pa': (125.0, 125.0), 'final_Pa': (500.0, 500.0),
        'duct_velocity_m_s': (0.25, 2.5),
    },
}

CITATION_EN779_ISO16890 = cite(
    'hadid_formation_traitement_air', page=28,
    table='Classification EN 779-2012 / ISO 16890',
    note='Source secondaire ; normes EN 779:2012 et ISO 16890 non detenues.')

CITATION_EN1822 = cite(
    'hadid_formation_traitement_air', page=29,
    table='Classification des filtres tres haute efficacite selon EN 1822',
    note='Source secondaire ; norme EN 1822 non detenue.')

CITATION_FINAL_2X = cite(
    'hadid_formation_traitement_air', page=31,
    note='dP limite constructeur : max 2 x dP nominal.')

# Correspondance EN 779:2012 -> ISO 16890, plages d'efficacite en % (p.28).
_EN779 = {
    'G2': {'coarse': (50, 60)},
    'G3': {'coarse': (50, 70)},
    'G4': {'coarse': (60, 80)},
    'M5': {'ePM10': (50, 70)},
    'M6': {'ePM10': (60, 80)},
    'F7': {'ePM10': (80, 90), 'ePM2.5': (65, 75), 'ePM1': (50, 65)},
    'F8': {'ePM10': (90, 100), 'ePM2.5': (75, 95), 'ePM1': (65, 90)},
    'F9': {'ePM10': (90, 100), 'ePM2.5': (85, 95), 'ePM1': (80, 90)},
}

# EN 1822 (p.29) : (efficacite min %, penetration max %, coefficient d'epuration
# min), integral puis local ; local absent (None) pour les EPA. Tel qu'imprime.
_EN1822 = {
    'E10': ('EPA', (85.0, 15.0, 6.7), None),
    'E11': ('EPA', (95.0, 5.0, 20.0), None),
    'E12': ('EPA', (99.5, 0.5, 200.0), None),
    'H13': ('HEPA', (99.95, 0.05, 2000.0), (99.75, 0.25, 400.0)),
    'H14': ('HEPA', (99.995, 0.005, 20000.0), (99.975, 0.025, 4000.0)),
    'U15': ('ULPA', (99.9995, 0.0005, 200000.0), (99.9975, 0.0025, 40000.0)),
    'U16': ('ULPA', (99.99995, 0.00005, 2000000.0), (99.99975, 0.00025, 400000.0)),
    'U17': ('ULPA', (99.999995, 0.000005, 20000000.0), (99.999975, 0.0001, 1000000.0)),
}

_MPPS_KEYS = ('efficiency_pct', 'penetration_pct', 'decontamination_factor')


def _build_classes():
    out = {}
    for cls, iso in _EN779.items():
        if 'coarse' in iso:
            group = 'ISO Grossier'
        elif len(iso) == 1:
            group = 'ISO ePM10'
        else:
            group = 'ISO ePM1 / ePM2,5'
        out[cls] = {'standard': 'EN 779:2012', 'group': group,
                    'iso16890_pct': dict(iso), 'citation': CITATION_EN779_ISO16890}
    for cls, (group, integ, local) in _EN1822.items():
        out[cls] = {'standard': 'EN 1822', 'group': group,
                    'mpps_integral': dict(zip(_MPPS_KEYS, integ)),
                    'mpps_local': dict(zip(_MPPS_KEYS, local)) if local else None,
                    'citation': CITATION_EN1822}
    return out


FILTER_CLASSES = _build_classes()

# Classes rattachees au type HEPA/ULPA de la Table 2 : H13, ISO 35H/40H par
# ASHRAE 2024 p.29.5 ; H14 et U15-U17 par leur groupe HEPA/ULPA (p.29 du support).
_HEPA_ULPA_CLASSES = {'H13', 'H14', 'U15', 'U16', 'U17', 'ISO 35H', 'ISO 40H'}

_ISO16890_RE = re.compile(
    r'^(?:ISO\s*)?(EPM\s*10|EPM\s*2[.,]5|EPM\s*1|GROSSIER|COARSE)'
    r'\s*(\d+(?:[.,]\d+)?)?\s*%?$')


def _parse_iso16890(label):
    """'ISO ePM1 70%' -> ('ePM1', 70.0) ; 'ISO Grossier 60 %' -> ('coarse', 60.0)."""
    m = _ISO16890_RE.match(' '.join(label.strip().upper().split()))
    if not m:
        return None
    grp = m.group(1).replace(' ', '').replace(',', '.')
    grp = {'EPM1': 'ePM1', 'EPM2.5': 'ePM2.5', 'EPM10': 'ePM10'}.get(grp, 'coarse')
    pct = float(m.group(2).replace(',', '.')) if m.group(2) else None
    return grp, pct


def en779_for_iso16890(label):
    """Classes EN 779:2012 dont la plage ISO 16890 contient l'efficacite donnee.

    'ISO ePM1 70%' -> ['F8'] ; aux bornes, plusieurs (ePM10 80 % -> M6, F7).
    """
    parsed = _parse_iso16890(label)
    if parsed is None or parsed[1] is None:
        raise UnsupportedFilterClassError(
            "%r : attendu 'ISO ePM1 70%%', 'ISO ePM2,5 65%%', 'ISO ePM10 50%%' "
            "ou 'ISO Grossier 60%%'." % (label,))
    grp, pct = parsed
    return [c for c, iso in _EN779.items()
            if grp in iso and iso[grp][0] <= pct <= iso[grp][1]]


def mpps_local_efficiency_from_penetration(filter_class):
    """Efficacite locale MPPS (%) = 100 - penetration locale (voir l'ecart U17)."""
    local = filter_class_info(filter_class).get('mpps_local')
    if not local:
        raise UnsupportedFilterClassError(
            '%r : pas de valeur locale MPPS (EPA ou hors EN 1822).' % (filter_class,))
    return 100.0 - local['penetration_pct']


def filter_class_info(filter_class):
    """Fiche d'une classe : norme, groupe, efficacites, citation (copie).

    Accepte EN 779 (G2-F9), EN 1822 (E10-U17), ISO 16890 ('ISO ePM1 70%'),
    MERV ('MERV 13' ou 13) et ISO 29463 ('ISO 35H', 'ISO 40H').
    """
    if not isinstance(filter_class, str):
        filter_class = 'MERV %d' % int(filter_class)
    label = ' '.join(filter_class.strip().upper().split())
    if label in FILTER_CLASSES:
        info = dict(FILTER_CLASSES[label])
        info['class'] = label
        return info
    parsed = _parse_iso16890(label)
    if parsed is not None and parsed[1] is not None:
        grp, pct = parsed
        return {'class': filter_class.strip(), 'standard': 'ISO 16890',
                'group': 'ISO Grossier' if grp == 'coarse' else 'ISO ' + grp,
                'efficiency_pct': pct,
                'en779_equivalent': en779_for_iso16890(label),
                'citation': CITATION_EN779_ISO16890}
    if label.startswith('MERV'):
        merv = int(label[4:].strip())
        return {'class': 'MERV %d' % merv, 'standard': 'ASHRAE 52.2',
                'group': 'MERV', 'ashrae_types': filter_types_for_class(merv),
                'citation': CITATION_TABLE_2}
    if label in ('ISO 35H', 'ISO 40H'):
        return {'class': label, 'standard': 'ISO 29463', 'group': 'HEPA',
                'citation': CITATION_HEPA_CLASSES}
    raise UnsupportedFilterClassError(
        "classe %r inconnue. Couvertes : EN 779 %s ; EN 1822 %s ; ISO 16890 "
        "('ISO ePM1 70%%'...) ; MERV 1-16 ; ISO 35H/40H. G1 et les classes "
        "energetiques Eurovent (A+ a E) ne figurent dans aucune source detenue."
        % (filter_class, '/'.join(_EN779), '/'.join(_EN1822)))


def filter_types_for_class(filter_class):
    """Types ASHRAE (Table 2) compatibles avec une classe de filtre.

    ``filter_class`` : entier MERV 1-16, ou 'MERV 13', ou 'H13', 'ISO 35H',
    'ISO 40H'. Les plages MERV de la Table 2 se recouvrent : plusieurs types
    peuvent etre renvoyes, c'est la technologie (panneau, poches, electret...)
    qui tranche, pas la classe.
    """
    if isinstance(filter_class, str):
        label = ' '.join(filter_class.strip().upper().split())
        if label.startswith('MERV'):
            filter_class = int(label[4:].strip())
        elif label in _HEPA_ULPA_CLASSES:
            return ['hepa_ulpa']
        else:
            raise UnsupportedFilterClassError(
                "classe %r : aucun type de la Table 2 ASHRAE (plages de dP) ne "
                "lui est rattache par une source detenue -- seuls MERV 1-16, "
                "H13-U17 et ISO 35H/40H le sont. La classe renseigne "
                "l'efficacite (filter_class_info), pas la perte de charge : "
                "saisir les dP constructeur." % (filter_class,))
    merv = int(filter_class)
    if not 1 <= merv <= 16:
        raise UnsupportedFilterClassError(
            "MERV %r hors de 1-16 (ASHRAE 52.2) ; au-dela, type 'hepa_ulpa'." % merv)
    return [k for k, v in ASHRAE_2024_MEDIA_FILTERS.items()
            if v['merv'] is not None and v['merv'][0] <= merv <= v['merv'][1]]


def typical_ranges(filter_type):
    """Plages typiques ASHRAE 2024 Table 2 d'un type de filtre (copie)."""
    try:
        return dict(ASHRAE_2024_MEDIA_FILTERS[filter_type])
    except KeyError:
        raise UnsupportedFilterClassError(
            "type %r inconnu ; types de la Table 2 : %s"
            % (filter_type, ', '.join(ASHRAE_2024_MEDIA_FILTERS))) from None


class Object(SingularLossBase):
    """Filtre CTA (voir la docstring du module pour les lois et les sources)."""

    INTERFACE = {'titre': 'Filtre', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre (section circulaire)', 'u': 'm', 'defaut': 0.4}, {'k': 'a', 'l': 'Largeur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'b', 'l': 'Hauteur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'delta_P_nominal', 'l': 'Perte de charge nominale', 'u': 'Pa', 'defaut': 120.0}, {'k': 'qv_nominal_m3_h', 'l': 'Débit nominal', 'u': 'm3/h', 'defaut': 1000.0}, {'k': 'dust_load_kg_m2', 'l': 'Masse de poussière retenue', 'u': 'kg/m2', 'defaut': 0.0}, {'k': 'delta_P_final', 'l': 'Perte de charge finale (changement)', 'u': 'Pa', 'defaut': None}], 'choix': [{'k': 'shape', 'l': 'Forme de section', 'options': ['circular', 'rectangular'], 'defaut': 'circular'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'delta_P_clean', 'l': 'Perte de charge du filtre propre', 'u': 'Pa'}, {'k': 'u', 'l': 'Vitesse', 'u': 'm/s'}]}

    def __init__(self):
        super().__init__()
        # Loi propre historique (donnees constructeur).
        self.delta_P_nominal = 120.0
        self.qv_nominal_m3_h = 1000.0
        self.exponent = 2.0

        # Options : None = comportement historique, bit pour bit.
        self.kv = None                    # m3/h sous 1 Pa ; remplace dP_nominal
        self.loading_curve = None         # [(z_d kg/m2, dP Pa), ...] au debit de reference
        self.loading_curve_qv_m3_h = None  # debit de la courbe ; defaut qv_nominal_m3_h
        self.dust_load_kg_m2 = 0.0        # masse retenue par m2 de section frontale
        self.face_area_m2 = None          # section frontale ; defaut : section S du conduit
        self.delta_P_final = None         # resistance finale (changement du filtre)
        self.filter_type = None           # cle de ASHRAE_2024_MEDIA_FILTERS
        self.filter_class = None          # 'F7', 'H13', 'ISO ePM1 70%', 'MERV 13'...

        # Resultats des options.
        self.delta_P_clean = None
        self.clogging_ratio = None
        self.replace_needed = None
        self.initial_in_typical_range = None
        self.final_in_typical_range = None
        self.final_within_2x_initial = None
        self.filter_class_data = None
        self.citations = []

    # ------------------------------------------------------------------ lois
    def _clean_law(self, qv_m3_h):
        n = float(self.exponent)
        if n <= 0:
            raise ValueError('exponent doit etre > 0')
        if self.kv is not None:
            self._ensure_positive('kv', self.kv)
            return (qv_m3_h / float(self.kv)) ** n
        if self.qv_nominal_m3_h is None or self.qv_nominal_m3_h <= 0:
            raise ValueError('qv_nominal_m3_h doit etre > 0')
        return float(self.delta_P_nominal) * ((qv_m3_h / self.qv_nominal_m3_h) ** n)

    def kv_equivalent(self):
        """kv (m3/h sous 1 Pa) equivalent a la loi propre courante."""
        if self.kv is not None:
            return float(self.kv)
        self._ensure_positive('delta_P_nominal', self.delta_P_nominal)
        return float(self.qv_nominal_m3_h) / float(self.delta_P_nominal) ** (1.0 / float(self.exponent))

    def _curve(self):
        pts = sorted((float(z), float(dp)) for z, dp in self.loading_curve)
        if len(pts) < 2:
            raise ValueError('loading_curve : au moins deux points (z_d, delta_P)')
        zs = [p[0] for p in pts]
        if len(set(zs)) != len(zs):
            raise ValueError('loading_curve : z_d en double')
        return pts

    def loading_delta_p_at_reference(self, z_d):
        """delta_P de la courbe de colmatage au debit de reference (interpolation lineaire)."""
        pts = self._curve()
        zs = [p[0] for p in pts]
        if z_d < zs[0] or z_d > zs[-1]:
            raise FilterLoadingOutOfRangeError(
                "z_d = %.4g kg/m2 hors de la courbe mesuree [%.4g ; %.4g] kg/m2 : "
                "pas d'extrapolation de colmatage." % (z_d, zs[0], zs[-1]))
        i = bisect.bisect_left(zs, z_d)
        if zs[i] == z_d:
            return pts[i][1]
        (z0, p0), (z1, p1) = pts[i - 1], pts[i]
        return p0 + (p1 - p0) * (z_d - z0) / (z1 - z0)

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        qv_m3_h = qv_m3_s * 3600.0
        if self.loading_curve is None:
            dp = self._clean_law(qv_m3_h)
            if self.kv is not None:
                self.delta_P_clean = dp
            return dp
        qv_ref = self.loading_curve_qv_m3_h or self.qv_nominal_m3_h
        self._ensure_positive('loading_curve_qv_m3_h', qv_ref)
        scale = (qv_m3_h / float(qv_ref)) ** float(self.exponent)
        z0 = self._curve()[0][0]
        self.delta_P_clean = self.loading_delta_p_at_reference(z0) * scale
        return self.loading_delta_p_at_reference(float(self.dust_load_kg_m2)) * scale

    # --------------------------------------------------------- encrassement
    def load_dust(self, concentration_kg_m3, efficiency, duration_s, qv_m3_s=None):
        """Ajoute la poussiere retenue pendant ``duration_s`` : c * eta * Qv * t / A.

        Bilan de masse (aucune correlation) : ``efficiency`` est l'efficacite
        gravimetrique (0-1) DONNEE par le constructeur ; ``qv_m3_s`` defaut =
        debit du dernier calcul. Renvoie la nouvelle charge z_d (kg/m2).
        """
        if not 0.0 <= efficiency <= 1.0:
            raise ValueError('efficiency doit etre entre 0 et 1')
        qv = self.qv_m3_s if qv_m3_s is None else qv_m3_s
        if qv is None:
            raise ValueError('qv_m3_s requis (ou calculate() appele avant)')
        area = self._face_area()
        self.dust_load_kg_m2 = float(self.dust_load_kg_m2) + (
            concentration_kg_m3 * efficiency * qv * duration_s / area)
        return self.dust_load_kg_m2

    def _face_area(self):
        if self.face_area_m2 is not None:
            self._ensure_positive('face_area_m2', self.face_area_m2)
            return float(self.face_area_m2)
        if self.S is None:
            self._resolve_section()
        return float(self.S)

    # ------------------------------------------------------------- calcul
    def _options_active(self):
        return (self.kv is not None or self.loading_curve is not None
                or self.delta_P_final is not None or self.filter_type is not None
                or self.filter_class is not None)

    def calculate(self):
        self.delta_P_clean = None
        self.clogging_ratio = None
        self.replace_needed = None
        self.initial_in_typical_range = None
        self.final_in_typical_range = None
        self.final_within_2x_initial = None
        self.filter_class_data = None
        super().calculate()
        if not self._options_active():
            return  # chemin historique : df et valeurs strictement inchanges

        self.citations = []
        if self.loading_curve is not None:
            self.citations.append(CITATION_LOADING_DATA)
        if float(self.exponent) == 1.0:
            self.citations.append(CITATION_FUKS_STECHKINA)

        if self.delta_P_final is not None:
            self._ensure_positive('delta_P_final', self.delta_P_final)
            self.clogging_ratio = self.delta_P / float(self.delta_P_final)
            self.replace_needed = self.delta_P >= float(self.delta_P_final)

        if self.filter_class is not None:
            self.filter_class_data = filter_class_info(self.filter_class)
            self.citations.append(self.filter_class_data['citation'])

        if self.filter_type is not None:
            rng = typical_ranges(self.filter_type)
            self.citations.append(CITATION_TABLE_2)
            if self.filter_type == 'hepa_ulpa':
                self.citations.append(CITATION_HEPA_CLASSES)
            clean = self.delta_P_clean if self.delta_P_clean is not None else (
                self.delta_P if self.loading_curve is None else None)
            if clean is not None:
                lo, hi = rng['initial_Pa']
                self.initial_in_typical_range = lo <= clean <= hi
            if self.delta_P_final is not None:
                lo, hi = rng['final_Pa']
                self.final_in_typical_range = lo <= float(self.delta_P_final) <= hi

        if self.delta_P_final is not None:
            clean = self.delta_P_clean if self.delta_P_clean is not None else (
                self.delta_P if self.loading_curve is None else None)
            if clean is not None and clean > 0:
                self.final_within_2x_initial = float(self.delta_P_final) <= 2.0 * clean
                self.citations.append(CITATION_FINAL_2X)

        col = self.df.columns[0]
        extra = {
            'kv (m3/h sous 1 Pa)': self.kv_equivalent() if self.loading_curve is None else None,
            'z_d (kg/m2)': float(self.dust_load_kg_m2) if self.loading_curve is not None else None,
            'delta_P_propre (Pa)': self.delta_P_clean,
            'delta_P_final (Pa)': self.delta_P_final,
            'taux_colmatage (-)': self.clogging_ratio,
            'remplacement_requis': self.replace_needed,
            'type ASHRAE': self.filter_type,
            'classe': None if self.filter_class_data is None else (
                '%s %s (%s)' % (self.filter_class_data['standard'],
                                self.filter_class_data['class'],
                                self.filter_class_data['group'])),
            'dP final <= 2 x dP initial': self.final_within_2x_initial,
            'dP initial dans plage type': self.initial_in_typical_range,
            'dP final dans plage type': self.final_in_typical_range,
            'puissance_air (W)': (self.qv_m3_s or 0.0) * self.delta_P,
            'sources': '; '.join(str(c) for c in self.citations) or None,
        }
        for k, v in extra.items():
            self.df.loc[k, col] = v
