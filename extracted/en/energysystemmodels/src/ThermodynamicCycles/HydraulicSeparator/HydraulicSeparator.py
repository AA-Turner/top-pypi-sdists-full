"""HydraulicSeparator -- bouteille de découplage hydraulique (COMPORTEMENT, régime permanent).

Même bilan pour une bouteille (« casse-pression ») et pour le tube commun d'un
réseau primaire/secondaire (« common pipe », « decoupler »). Les deux débits
sont imposés par leurs pompes ; l'écart passe par le tube commun :

    F_commun = F_primaire - F_secondaire          (> 0 : du départ vers le retour)

    F_primaire >= F_secondaire   le départ secondaire est à la température du
                                 primaire ; le retour au générateur est le mélange
                                 du retour secondaire et du départ en excès
    F_primaire <  F_secondaire   le retour secondaire remonte et se mélange au
                                 départ (« thermal contamination », p. 7.51)

Les mélanges sont délégués à ThermodynamicCycles.Mixer.

SOURCE : Wang, S. K., Handbook of Air Conditioning and Refrigeration, 2e éd.,
McGraw-Hill 2001, ch. 7 : tube commun p. 7.48-7.49 et 7.51, Example 7.1
p. 7.51-7.52, Table 7.8 p. 7.42.

HYPOTHÈSES ET LIMITES
* Mélange adiabatique et complet ; aucune stratification ni recirculation
  parasite dans la bouteille.
* Perte de charge du tube commun nulle : les deux sorties sont à la plus basse
  des pressions des courants qui les alimentent.
* Le modèle ne dimensionne ni le diamètre ni la hauteur : la source ne donne
  aucun exemple chiffré pour cela.

VALIDATION (test/Reference/test_wang_2001_decouplage.py, 22/12/2026)
-------------------------------------------------------------------
Example 7.1, eau glacée 40 °F, 1000 gpm au secondaire, 350 gpm par groupe ;
retour secondaire = 40 °F + élévation publiée (Table 7.8). Calculé / publié :

    charge  groupes  débit commun (gpm)   retour aux groupes (°F)
    0,3     1        180 / 180            57,5 / 57,5
    0,3     2        530 / 530            48,7 / 48,8
    0,65    2        320 / 320            58,6 / 58,6
    0,65    3        670 / 670            52,4 / 52,4
    0,9     3        250 / 250            57,1 / 57,1

Les dix colonnes de charge partielle tiennent à 0,1 °F et 0,5 gpm.
Défauts de la source, non reproduits :
  * charge 1,0 : 0 gpm et 60 °F publiés ; le bilan de l'exemple lui-même
    (3 x 350 - 1000) donne 50 gpm et 59,05 °F ;
  * charge 0,65 à trois groupes : 51,4 °F dans le texte p. 7.52, 52,4 °F dans
    la table ; la formule imprimée donne 52,4.
Le régime F_primaire < F_secondaire n'a pas d'exemple publié : il est contrôlé
par la conservation de l'énergie seulement.
"""
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Mixer import Mixer
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('wang_2001_hvac', chapter='7', table='7.8', page='7.42, 7.51-7.52', note='Example 7.1')


class Object:
    """Bouteille de découplage à quatre piquages."""
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Bouteille de découplage hydraulique',
        'entrees': ['PrimaryInlet', 'SecondaryInlet'],
        'sorties': ['SecondaryOutlet', 'PrimaryOutlet'],
        'parametres': [],
        'resultats': [
            {'k': 'F_commun_kg_s', 'l': 'Débit du tube commun (> 0 : départ vers retour)', 'u': 'kg/s'},
            {'k': 'T_depart_secondaire_degC', 'l': 'Départ secondaire', 'u': '°C'},
            {'k': 'T_retour_primaire_degC', 'l': 'Retour au générateur', 'u': '°C'},
            {'k': 'regime', 'l': 'Régime', 'u': ''},
        ],
        'exemple_entrees': [
            {'fluide': 'Water', 'debit_kg_s': 3.0, 't_c': 70.0, 'p_bar': 2.0},
            {'fluide': 'Water', 'debit_kg_s': 2.0, 't_c': 50.0, 'p_bar': 2.0},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.PrimaryInlet = FluidPort()       # départ du générateur
        self.SecondaryInlet = FluidPort()     # retour des usages
        self.SecondaryOutlet = FluidPort()    # départ vers les usages
        self.PrimaryOutlet = FluidPort()      # retour au générateur
        self.F_commun_kg_s = None
        self.T_depart_secondaire_degC = None
        self.T_retour_primaire_degC = None
        self.regime = None
        self.df = []

    @staticmethod
    def _sortie(port, courants):
        """Mélange des courants (port, débit) dans `port` ; renvoie la température (°C)."""
        m = Mixer.Object()
        for p, (source, debit) in zip(m.Inlets, courants):
            p.fluid, p.P, p.h, p.F = source.fluid, source.P, source.h, debit
        m.calculate()
        port.fluid, port.P, port.h, port.F = m.Outlet.fluid, m.Outlet.P, m.Outlet.h, m.Outlet.F
        return m.To

    @vider_si_refus
    def calculate(self):
        depart, retour = self.PrimaryInlet, self.SecondaryInlet
        for nom, p in (('PrimaryInlet', depart), ('SecondaryInlet', retour)):
            if p.F is None or not p.F > 0.0:
                raise ValueError("bouteille de découplage : débit strictement positif attendu sur %s (reçu %r)."
                                 % (nom, p.F))
            if p.P is None or p.h is None:
                raise ValueError("bouteille de découplage : pression et enthalpie de %s non renseignées." % nom)
        if depart.fluid != retour.fluid:
            raise ValueError("bouteille de découplage : même fluide attendu au primaire et au secondaire "
                             "(reçu %r et %r) ; deux fluides demandent un échangeur." % (depart.fluid, retour.fluid))
        Fp, Fs = depart.F, retour.F
        self.F_commun_kg_s = Fp - Fs
        if Fp >= Fs:
            self.regime = 'equilibre' if Fp == Fs else 'excedent_primaire'
            vers_usages, vers_generateur = [(depart, Fs)], [(retour, Fs), (depart, Fp - Fs)]
        else:
            self.regime = 'excedent_secondaire'
            vers_usages, vers_generateur = [(depart, Fp), (retour, Fs - Fp)], [(retour, Fp)]
        self.T_depart_secondaire_degC = self._sortie(self.SecondaryOutlet, vers_usages)
        self.T_retour_primaire_degC = self._sortie(self.PrimaryOutlet, vers_generateur)
        T = [ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid) - 273.15 for p in (depart, retour)]
        self.df = pd.DataFrame({'HydraulicSeparator': [
            self.Timestamp, self.regime, Fp, Fs, self.F_commun_kg_s, T[0], T[1],
            self.T_depart_secondaire_degC, self.T_retour_primaire_degC]},
            index=['Timestamp', 'regime', 'F_primaire_kg_s', 'F_secondaire_kg_s', 'F_commun_kg_s',
                   'T_depart_primaire_degC', 'T_retour_secondaire_degC', 'T_depart_secondaire_degC',
                   'T_retour_primaire_degC'])
