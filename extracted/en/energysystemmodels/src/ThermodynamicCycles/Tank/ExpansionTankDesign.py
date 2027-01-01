"""ExpansionTankDesign -- volume d'un vase d'expansion de réseau hydraulique (DESIGN).

Dilatation nette de l'eau, tuyauterie déduite :

    e = v2/v1 - 1 - 3 alpha (t2 - t1)

    vase fermé à interface air/eau   Vt = Vs e / (Pa/P1 - Pa/P2)     (éq. 13)
    vase ouvert                      Vt = 2 Vs e                     (éq. 14)
    vase à membrane                  Vt = Vs e / (1 - P1/P2)         (éq. 15)

Vs volume d'eau du réseau ; P1 et P2 pressions ABSOLUES au vase, à la
température basse t1 et haute t2 ; Pa pression atmosphérique ; v volume
massique de l'eau ; alpha dilatation linéaire de la tuyauterie.

SOURCE : ASHRAE Handbook, HVAC Systems and Equipment 2008 (SI), ch. 12,
éq. 13 à 15 et valeurs d'alpha p. 12.5.

HYPOTHÈSES ET LIMITES
* Air du vase isotherme ; vase à membrane prégonflé à P1 ; aucune réserve
  d'eau ajoutée (la source n'en compte pas).
* v lu dans CoolProp à (P1, t1) et (P2, t2), sauf si v1 et v2 sont fournis.
* La pression basse P1 doit dépasser la saturation à t2 : refus sinon
  (condition 1 p. 12.6). Contrôle fait pour l'eau pure seulement, et au vase :
  le point haut du réseau et le NPSH des pompes restent à vérifier.

VALIDATION (test/Reference/test_ashrae_vase_expansion_ecs.py, 22/12/2026)
------------------------------------------------------------------------
Example 1 p. 12.6 : 10 m3, 4 à 104 °C, acier, 170 / 270 kPa, Pa = 101 kPa.
Avec les v de la source (0,001000 et 0,001047), calculé / publié :
  air/eau 1,976 / 1,98 m3 ; membrane 1,174 / 1,17 m3.
Avec CoolProp : 1,957 et 1,162 m3 (-1,2 % et -0,6 % : v de la source arrondis).
L'éq. 14 (vase ouvert) n'a pas d'exemple publié.

VALIDATION (test/Reference/test_vb177_vase_expansion_bernier.py, 25/12/2026, VB177)
-----------------------------------------------------------------------------------
M. Bernier, Design et efficacité énergétique en mécanique du bâtiment, École Polytechnique de Montréal,
2000 (``bernier_2000``), Exemple 3.17 p. 125 : 1 000 m3, 4 à 90 °C, acier, 211,3 / 300 kPa,
Pa = 101,3 kPa. Calculé / publié :
  avec la dilatation nette du livre (37,18 m3) : air/eau 262,3 / 262,3 m3 ; membrane 125,8 / 125,8 m3 ;
  avec les v du livre (0,0009957 et 0,001036) : 264,2 et 126,7 m3 (+0,7 % : v affichés à 4 chiffres).
ERREUR DE L'OUVRAGE : v = 0,0009957 m3/kg à 4 °C (sortie du logiciel EES reproduite dans le livre) ;
l'eau à 4 °C est à 0,0010000 m3/kg. Avec CoolProp, défaut de la classe : dilatation 32,85 m3, vases de
231,8 et 111,1 m3, soit 11,7 % de moins que les volumes imprimés.
"""
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('ashrae_hvac_systems_equipment_2008', chapter='12', page='12.5-12.6')

TYPES = ('membrane', 'ferme_air_eau', 'ouvert')
#: dilatation linéaire, m/(m.K), p. 12.5
ALPHA = {'acier': 11.7e-6, 'cuivre': 17.1e-6}


def dilatation_nette(v1, v2, t1_degC, t2_degC, materiau='acier'):
    """e = v2/v1 - 1 - 3 alpha (t2 - t1), rapportée au volume d'eau du réseau."""
    if materiau not in ALPHA:
        raise ValueError("matériau %r sans coefficient de dilatation sourcé (admis : %s)."
                         % (materiau, ', '.join(ALPHA)))
    if not (v1 > 0.0 and v2 > 0.0):
        raise ValueError("volumes massiques strictement positifs attendus (reçu %r et %r)." % (v1, v2))
    if not t2_degC > t1_degC:
        raise ValueError("température haute (%.1f °C) supérieure à la basse (%.1f °C) attendue." % (t2_degC, t1_degC))
    e = v2 / v1 - 1.0 - 3.0 * ALPHA[materiau] * (t2_degC - t1_degC)
    if e <= 0.0:
        raise ValueError("dilatation nette négative ou nulle (%.2e) : l'eau se dilate moins que la tuyauterie "
                         "entre %.1f et %.1f °C, aucun vase à dimensionner." % (e, t1_degC, t2_degC))
    return e


def volume_vase(type_vase, Vs, e, P1_kPa=None, P2_kPa=None, Pa_kPa=101.325):
    """Volume du vase (m3), éq. 13 à 15. Pressions absolues en kPa, inutiles pour un vase ouvert."""
    if type_vase not in TYPES:
        raise ValueError("type de vase %r inconnu (admis : %s)." % (type_vase, ', '.join(TYPES)))
    if not Vs > 0.0:
        raise ValueError("volume d'eau du réseau strictement positif attendu (reçu %r)." % (Vs,))
    if type_vase == 'ouvert':
        return 2.0 * Vs * e
    if P1_kPa is None or P2_kPa is None or not P2_kPa > P1_kPa > 0.0:
        raise ValueError("vase fermé : pressions absolues P2 > P1 > 0 attendues (reçu P1 = %r, P2 = %r kPa)."
                         % (P1_kPa, P2_kPa))
    if type_vase == 'membrane':
        return Vs * e / (1.0 - P1_kPa / P2_kPa)
    if not P1_kPa >= Pa_kPa > 0.0:
        raise ValueError("vase à interface air/eau : P1 (%.1f kPa) au moins égale à la pression atmosphérique "
                         "(%.1f kPa) attendue ; pressions ABSOLUES." % (P1_kPa, Pa_kPa))
    return Vs * e / (Pa_kPa / P1_kPa - Pa_kPa / P2_kPa)


class Object:
    """Dimensionnement d'un vase d'expansion (sans port : ce n'est pas un composant traversé)."""
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': "Vase d'expansion (dimensionnement)",
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'Vs_m3', 'l': "Volume d'eau du réseau", 'u': 'm3', 'defaut': 1.0},
            {'k': 't1_degC', 'l': 'Température basse (remplissage ou départ eau glacée)', 'u': '°C', 'defaut': 10.0},
            {'k': 't2_degC', 'l': 'Température haute', 'u': '°C', 'defaut': 80.0},
            {'k': 'P1_bar', 'l': 'Pression absolue au vase, à froid', 'u': 'bar', 'defaut': 2.0},
            {'k': 'P2_bar', 'l': 'Pression absolue maximale au vase', 'u': 'bar', 'defaut': 3.5},
            {'k': 'Pa_bar', 'l': 'Pression atmosphérique', 'u': 'bar', 'defaut': 1.01325},
            {'k': 'v1_m3_kg', 'l': 'Volume massique à froid (vide = CoolProp)', 'u': 'm3/kg', 'defaut': None},
            {'k': 'v2_m3_kg', 'l': 'Volume massique à chaud (vide = CoolProp)', 'u': 'm3/kg', 'defaut': None},
        ],
        'choix': [
            {'k': 'type_vase', 'l': 'Type de vase', 'options': ['membrane', 'ferme_air_eau', 'ouvert'],
             'defaut': 'membrane'},
            {'k': 'materiau', 'l': 'Tuyauterie', 'options': ['acier', 'cuivre'], 'defaut': 'acier'},
        ],
        'resultats': [
            {'k': 'Vt_m3', 'l': 'Volume du vase', 'u': 'm3'},
            {'k': 'V_expansion_m3', 'l': "Volume d'expansion net", 'u': 'm3'},
            {'k': 'taux_dilatation', 'l': 'Dilatation nette', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.fluide = 'Water'
        self.type_vase = 'membrane'
        self.materiau = 'acier'
        self.Vs_m3 = 1.0
        self.t1_degC = 10.0
        self.t2_degC = 80.0
        self.P1_bar = 2.0
        self.P2_bar = 3.5
        self.Pa_bar = 1.01325
        self.v1_m3_kg = None
        self.v2_m3_kg = None
        self.Vt_m3 = None
        self.V_expansion_m3 = None
        self.taux_dilatation = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        if (self.v1_m3_kg is None) != (self.v2_m3_kg is None):
            raise ValueError("donner v1_m3_kg ET v2_m3_kg, ou aucun des deux (CoolProp).")
        # un vase ouvert est à la pression atmosphérique
        P1, P2 = (self.Pa_bar, self.Pa_bar) if self.type_vase == 'ouvert' else (self.P1_bar, self.P2_bar)
        if self.fluide == 'Water':
            p_sat = ThermoPropsSI('P', 'T', self.t2_degC + 273.15, 'Q', 0, 'Water') / 1e5
            if P1 <= p_sat:
                raise ValueError("pression au vase %.2f bar inférieure ou égale à la saturation à %.1f °C "
                                 "(%.2f bar) : l'eau se vaporise." % (P1, self.t2_degC, p_sat))
        v1, v2 = self.v1_m3_kg, self.v2_m3_kg
        if v1 is None:
            v1 = 1.0 / ThermoPropsSI('D', 'P', P1 * 1e5, 'T', self.t1_degC + 273.15, self.fluide)
            v2 = 1.0 / ThermoPropsSI('D', 'P', P2 * 1e5, 'T', self.t2_degC + 273.15, self.fluide)
        self.taux_dilatation = dilatation_nette(v1, v2, self.t1_degC, self.t2_degC, self.materiau)
        self.Vt_m3 = volume_vase(self.type_vase, self.Vs_m3, self.taux_dilatation,
                                 P1 * 100.0, P2 * 100.0, self.Pa_bar * 100.0)
        self.V_expansion_m3 = self.Vs_m3 * self.taux_dilatation
        self.df = pd.DataFrame({'ExpansionTankDesign': [
            self.Timestamp, self.type_vase, self.Vs_m3, v1, v2, self.taux_dilatation, self.V_expansion_m3,
            self.Vt_m3]},
            index=['Timestamp', 'type_vase', 'Vs_m3', 'v1_m3_kg', 'v2_m3_kg', 'taux_dilatation',
                   'V_expansion_m3', 'Vt_m3'])
