# -*- coding: utf-8 -*-
"""Variateur de fréquence et ensemble moteur + variateur.

Rendement global = rendement du moteur x rendement du variateur (Emadi 2005
§ 7.2, p. 245). La puissance absorbée est calculée par la relation existante
`ThermodynamicCycles.Pump.pump_hydraulics.electrical_power`.
"""
import pandas as pd

from Electrical.InductionMotor import MotorPartLoad, _positif
from ThermodynamicCycles.Pump.pump_hydraulics import electrical_power
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

#: Rendement (%) d'un variateur, LU sur Emadi 2005 Figure 7.49 p. 244
#: (lecture graphique, ± 0,1 point) : fréquence de sortie (Hz) -> valeurs aux
#: charges de `CHARGES_FIG_7_49` (% de la charge nominale).
CHARGES_FIG_7_49 = (25.0, 30.0, 35.0, 40.0, 45.0, 50.0, 70.0, 100.0)
RENDEMENT_FIG_7_49 = {
    15.0: (84.6, 86.5, 87.8, 88.9, 89.7, 90.2, 90.45, 90.6),
    30.0: (91.8, 92.8, 93.5, 94.0, 94.4, 94.6, 94.7, 95.0),
    60.0: (96.2, 96.5, 96.7, 96.9, 97.1, 97.2, 97.2, 97.3),
}


def _interp(x, xs, ys):
    for (x0, x1), (y0, y1) in zip(zip(xs, xs[1:]), zip(ys, ys[1:])):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    raise ValueError(f"{x!r} hors de [{xs[0]} ; {xs[-1]}]")


def vsd_efficiency_emadi(charge, f_Hz):
    """Rendement d'un variateur (0-1), Emadi 2005 Figure 7.49 p. 244.

    ``charge`` : fraction de la charge nominale, 0,25 à 1 ; ``f_Hz`` : fréquence
    de sortie, 15 à 60 Hz (réseau 60 Hz). Interpolation linéaire entre les trois
    courbes ; hors du domaine tracé, refus (pas d'extrapolation). Courbe type
    d'un appareil des années 2000 : pour un variateur donné, saisir la valeur du
    constructeur.
    """
    c, f = 100 * float(charge), float(f_Hz)
    if not 25 - 1e-9 <= c <= 100 + 1e-9:
        raise ValueError(f"charge {c / 100:.3g} hors du domaine de la Figure 7.49 (0,25 à 1)")
    if not 15 - 1e-9 <= f <= 60 + 1e-9:
        raise ValueError(f"fréquence {f:g} Hz hors du domaine de la Figure 7.49 (15 à 60 Hz)")
    c, f = min(max(c, 25.0), 100.0), min(max(f, 15.0), 60.0)
    freqs = tuple(sorted(RENDEMENT_FIG_7_49))
    return _interp(f, freqs, [_interp(c, CHARGES_FIG_7_49, RENDEMENT_FIG_7_49[k])
                              for k in freqs]) / 100


class MotorWithDrive(MotorPartLoad):
    """Moteur asynchrone alimenté par un variateur de fréquence.

    Reprend `MotorPartLoad` (données de plaque, pertes à vide) et y ajoute la
    vitesse et le variateur. Avec n = vitesse / vitesse nominale et
    t = (P_arbre / P_nominal) / n le couple réduit :

        pertes du moteur = P0(n) + (pertes_nominales - P0) t²
        P_réseau = P_arbre / (eta_moteur eta_variateur)

    ``rapport_vitesse`` = 1 par défaut. À vitesse réduite, les pertes à vide
    changent et aucune loi publiée n'est détenue : ``P_vide_vitesse_kW`` (essai
    ou constructeur) est alors OBLIGATOIRE, sinon le calcul est refusé.

    ``eta_variateur`` : valeur du constructeur ; laissé vide, il est lu sur la
    courbe type d'Emadi 2005 Figure 7.49 (`vsd_efficiency_emadi`, charge = t,
    fréquence = 60 n, donc fréquence relative pour un réseau 50 Hz : hypothèse).

    Non compté, déclaré : pertes harmoniques du moteur (Emadi p. 243-245), le
    rendement calculé est donc légèrement optimiste ; réactif et courant du
    moteur, refusés ici (le réseau voit l'entrée du variateur, pas le moteur).

    VALIDATION
    ----------
    Emadi 2005 (`emadi_2005`), Table 7.4 p. 265, pompe de 125 hp à plein débit :
    moteur seul 100,81 kW absorbés (rendement 0,925 déduit) ; avec variateur
    103,96 kW publiés, 103,6 calculés (-0,3 %) avec la Figure 7.49, donnée
    indépendante du tableau. Débits 75 et 50 % NON validés : le livre ne publie
    ni la vitesse ni les pertes à vide correspondantes.

    M. Bernier, *Design et efficacité énergétique en mécanique du bâtiment*, École Polytechnique de
    Montréal, 2000 (`bernier_2000`), Exemples 3.13 p. 108-109 et 3.14 p. 110-111 : pompe entraînée par un
    moteur standard de 3 HP (2,25 kW ; 0,817) et un entraînement à fréquence variable dont le rendement
    est lu par le livre sur sa Figure 3.35 (0,96 à pleine vitesse, 0,85 à 1 017 tr/min, 0,88 à
    1 129 tr/min), saisi ici dans ``eta_variateur``. Pertes à vide du moteur calées sur le Tableau 3.6b
    (voir `MotorPartLoad`) ; HYPOTHÈSE DÉCLARÉE : ``P_vide_vitesse_kW`` = ``P_vide_kW``, le livre ne
    publiant aucune perte à vide à vitesse réduite. Puissance absorbée calculée / publiée :
    1,975 / 1,96 kW (1,54 kW à l'arbre, 1 750 tr/min) ; 0,637 / 0,63 kW (0,302 kW, 1 017 tr/min) ;
    0,734 / 0,75 kW (0,40 kW, 1 129 tr/min), soit +0,7 %, +1,2 % et −2,1 %.
    ÉCART DE MÉTHODE : le livre corrige le rendement du moteur selon le rapport de PUISSANCE (0,135 et
    0,18), quelle que soit la vitesse ; la classe raisonne en COUPLE réduit (0,231 et 0,276). Rendement
    du moteur 0,558 pour 0,556 et 0,619 pour 0,605.
    Test : ``test/Reference/test_vb177_moteur_variateur_bernier.py`` (25/12/2026, VB177).

    Test : ``test/Reference/test_moteur_variateur_emadi_hughes.py``.
    """

    INTERFACE = {
        'titre': 'Moteur asynchrone avec variateur de vitesse',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'P_nominal_kW', 'l': "Puissance nominale à l'arbre", 'u': 'kW', 'defaut': None},
            {'k': 'eta_nominal', 'l': 'Rendement nominal du moteur', 'u': '-', 'defaut': None},
            {'k': 'P_vide_kW', 'l': 'Puissance à vide, vitesse nominale', 'u': 'kW', 'defaut': None},
            {'k': 'P_arbre_kW', 'l': "Puissance à l'arbre", 'u': 'kW', 'defaut': None},
            {'k': 'rapport_vitesse', 'l': 'Vitesse / vitesse nominale', 'u': '-', 'defaut': 1.0},
            {'k': 'P_vide_vitesse_kW', 'l': 'Puissance à vide à cette vitesse', 'u': 'kW', 'defaut': None},
            {'k': 'eta_variateur', 'l': 'Rendement du variateur', 'u': '-', 'defaut': None},
            {'k': 'charge_max', 'l': 'Couple réduit maximal admis', 'u': '-', 'defaut': 1.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'charge', 'l': 'Couple réduit', 'u': '-'},
            {'k': 'pertes_kW', 'l': 'Pertes du moteur', 'u': 'kW'},
            {'k': 'eta', 'l': 'Rendement du moteur', 'u': '-'},
            {'k': 'eta_vsd', 'l': 'Rendement du variateur retenu', 'u': '-'},
            {'k': 'eta_global', 'l': 'Rendement global', 'u': '-'},
            {'k': 'P_absorbee_kW', 'l': 'Puissance absorbée au réseau', 'u': 'kW'},
            {'k': 'pertes_variateur_kW', 'l': 'Pertes du variateur', 'u': 'kW'},
        ],
    }

    def __init__(self):
        super().__init__()
        self.rapport_vitesse = 1.0
        self.P_vide_vitesse_kW = None
        self.eta_variateur = None
        self.eta_vsd = None
        self.eta_global = None
        self.pertes_variateur_kW = None

    @vider_si_refus
    def calculate(self):
        self.charge = self.pertes_kW = self.P_absorbee_kW = self.eta = None
        self.eta_vsd = self.eta_global = self.pertes_variateur_kW = self.df = None
        if any(v is not None for v in (self.cos_phi_nominal, self.Q_vide_kvar, self.U_V)):
            raise ValueError("réactif et courant du moteur non modélisés derrière un variateur")
        variables = self.pertes_en_charge_nominales_kW()
        P = _positif('P_arbre_kW', self.P_arbre_kW)
        n = _positif('rapport_vitesse', self.rapport_vitesse)
        if n > 1:
            raise ValueError(f"rapport_vitesse {n:g} > 1 : survitesse (défluxage) non modélisée")
        P0 = self.P_vide_vitesse_kW
        if P0 is None:
            if n < 1:
                raise ValueError(
                    "P_vide_vitesse_kW est requis à vitesse réduite : les pertes à "
                    "vide y diffèrent de P_vide_kW et aucune loi publiée n'est détenue")
            P0 = self.P_vide_kW
        P0 = _positif('P_vide_vitesse_kW', P0, zero_admis=True)
        t = P / float(self.P_nominal_kW) / n
        if t > _positif('charge_max', self.charge_max) + 1e-12:
            raise ValueError(f"couple réduit {t:.3f} > charge_max {self.charge_max:g}")

        citations = [cite('emadi_2005', chapter=7, section='7.2', page='245',
                          note='rendement global = produit des rendements')]
        if self.eta_variateur is None:
            eta_v = vsd_efficiency_emadi(t, 60 * n)
            citations.append(cite('emadi_2005', chapter=7, page='244',
                                  note='Figure 7.49, lecture graphique'))
        else:
            eta_v = _positif('eta_variateur', self.eta_variateur)
        pertes = P0 + variables * t ** 2
        eta = P / (P + pertes)
        P_reseau = electrical_power(P, eta, eta_v)      # refuse un rendement > 1

        self.charge, self.pertes_kW, self.eta = t, pertes, eta
        self.eta_vsd, self.eta_global = eta_v, eta * eta_v
        self.P_absorbee_kW = P_reseau
        self.pertes_variateur_kW = P_reseau - P / eta
        self.citations = citations
        self.df = pd.DataFrame([{g['k']: getattr(self, g['k'])
                                 for g in self.INTERFACE['resultats']}])
        return self.df
