# -*- coding: utf-8 -*-
"""Moteur asynchrone triphasé : rendement selon la charge.

Deux classes, selon la donnée disponible :

* `MotorPartLoad` : données de plaque et essai à vide -> pertes, rendement,
  courant et cos phi à toute charge ;
* `InductionMotorEquivalentCircuit` : circuit équivalent exact par phase
  (résistances, réactances) -> courants, couple et pertes pour un glissement
  ou une puissance à l'arbre.

Le rendement obtenu alimente les modèles existants (``eta_motor`` de
`ThermodynamicCycles.Aeraulic.FanPower` et de
`ThermodynamicCycles.Pump.pump_hydraulics.electrical_power`). Alimentation à
fréquence variable : voir `Electrical.VariableSpeedDrive`.
"""
import cmath
import math

import pandas as pd
from scipy.optimize import brentq

from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus


def _positif(nom, valeur, zero_admis=False):
    """Refuse une donnée absente, non finie ou hors domaine, en la nommant."""
    if valeur is None:
        raise ValueError(f"{nom} est requis (donnée du moteur, sans valeur par défaut)")
    v = float(valeur)
    if not math.isfinite(v) or v < 0 or (v == 0 and not zero_admis):
        raise ValueError(f"{nom} doit être {'>= 0' if zero_admis else '> 0'}, reçu {valeur!r}")
    return v


class MotorPartLoad:
    """Pertes, rendement et courant d'un moteur asynchrone à charge partielle.

    Modèle, à tension et fréquence nominales, x = couple / couple nominal
    (confondu avec la fraction de puissance, vitesse supposée constante) :

        pertes(x) = P0 + (pertes_nominales - P0) x²
        Q(x)      = Q0 + (Q_nominal - Q0) x²

    P0 (pertes à vide : fer, frottement, ventilation, effet Joule du courant
    magnétisant) est une DONNÉE d'essai, jamais estimée. Les pertes en charge
    suivent le carré du couple : Emadi 2005 § 2.3.4 p. 40 pour les pertes
    supplémentaires, I²R du § 2.3.1 p. 36 pour les enroulements. Le réactif
    suit la même forme (branche magnétisante constante, réactances de fuite
    en I²X). Courant : Emadi 2005 § 2.3.1 p. 36, I = P / (√3 U cos phi).

    Entrées : ``P_nominal_kW`` (à l'arbre), ``eta_nominal``, ``P_vide_kW``
    (puissance absorbée à vide), ``P_arbre_kW`` ; en option ``cos_phi_nominal``,
    ``Q_vide_kvar`` et ``U_V``, à donner ensemble, pour le réactif et le courant.

    Refus : donnée absente, pertes à vide supérieures aux pertes nominales,
    charge au-delà de ``charge_max`` (1,0 par défaut : la loi n'est vérifiée
    que jusqu'à la charge nominale).

    Non couvert : fréquence ou tension différentes du nominal, température des
    enroulements, saturation, classes IE (CEI 60034-30-1 non détenue : le
    rendement nominal se saisit).

    VALIDATION
    ----------
    Emadi, *Energy-Efficient Electric Motors*, 3e éd., 2005 (`emadi_2005`),
    Table 4.3 p. 104, moteur 50 hp, 1 750 tr/min, 230 V, 60 Hz. Données
    fournies : pleine charge (0,915 ; cos phi 0,862) et marche à vide (1,0 kW ;
    13,7 kvar). Les charges 3/4, 1/2 et 1/4 sont prédites :

    * rendement 0,9214 / 0,9202 / 0,8899 pour 0,922 / 0,920 / 0,887 publiés
      (écart maximal +0,3 point, à 1/4 de charge) ;
    * puissance absorbée 30,36 / 20,27 / 10,48 kW pour 30,3 / 20,3 / 10,5 ;
    * courant 90,5 / 65,2 / 44,6 A pour 89,4 / 64,8 / 44,1 (+1,3 % au plus) ;
    * cos phi 0,842 / 0,780 / 0,590 pour 0,852 / 0,785 / 0,598 ;
    * réactif 19,5 / 16,3 / 14,3 kvar pour 18,6 / 16,0 / 14,1 : ÉCART DÉCLARÉ
      de +4,7 % à 3/4 de charge.

    M. Bernier, *Design et efficacité énergétique en mécanique du bâtiment*, École Polytechnique de
    Montréal, 2000 (`bernier_2000`), Tableau 3.6b p. 98 : facteur de charge partielle Fm = rendement /
    rendement nominal, de 0,1 à 1 de charge. Moteur standard de 3 HP (2,25 kW ; 0,817, Tableau 3.6a). Le
    livre ne donne pas les pertes à vide : elles sont CALÉES sur une ligne (Fm = 0,97 à mi-charge), soit
    0,2248 kW, 44,6 % des pertes nominales. Les 18 autres lignes sont prédites : écart d'au plus 0,012 de
    0,4 à 1 de charge et d'au plus 0,009 à 0,10 et 0,15.
    ÉCART CONNU, NON CORRIGÉ : de 0,20 à 0,35 de charge, la classe rend Fm 0,021 à 0,043 au-dessus du
    tableau (0,803 pour 0,76 à 0,20). Le tableau est une courbe type de moteurs (Hydro-Québec 1993, selon
    la note de la p. 98), la classe un modèle à deux termes de pertes.
    Test : ``test/Reference/test_vb177_moteur_variateur_bernier.py`` (25/12/2026, VB177).

    Test : ``test/Reference/test_moteur_variateur_emadi_hughes.py``.
    """

    INTERFACE = {
        'titre': 'Moteur asynchrone à charge partielle',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'P_nominal_kW', 'l': "Puissance nominale à l'arbre", 'u': 'kW', 'defaut': None},
            {'k': 'eta_nominal', 'l': 'Rendement nominal', 'u': '-', 'defaut': None},
            {'k': 'P_vide_kW', 'l': 'Puissance absorbée à vide', 'u': 'kW', 'defaut': None},
            {'k': 'P_arbre_kW', 'l': "Puissance à l'arbre", 'u': 'kW', 'defaut': None},
            {'k': 'cos_phi_nominal', 'l': 'Facteur de puissance nominal', 'u': '-', 'defaut': None},
            {'k': 'Q_vide_kvar', 'l': 'Puissance réactive à vide', 'u': 'kvar', 'defaut': None},
            {'k': 'U_V', 'l': 'Tension entre phases', 'u': 'V', 'defaut': None},
            {'k': 'charge_max', 'l': 'Charge maximale admise', 'u': '-', 'defaut': 1.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'charge', 'l': 'Taux de charge', 'u': '-'},
            {'k': 'pertes_kW', 'l': 'Pertes du moteur', 'u': 'kW'},
            {'k': 'P_absorbee_kW', 'l': 'Puissance absorbée', 'u': 'kW'},
            {'k': 'eta', 'l': 'Rendement', 'u': '-'},
            {'k': 'Q_kvar', 'l': 'Puissance réactive', 'u': 'kvar'},
            {'k': 'cos_phi', 'l': 'Facteur de puissance', 'u': '-'},
            {'k': 'I_A', 'l': 'Courant de ligne', 'u': 'A'},
        ],
    }

    def __init__(self):
        self.P_nominal_kW = None
        self.eta_nominal = None
        self.P_vide_kW = None
        self.P_arbre_kW = None
        self.cos_phi_nominal = None
        self.Q_vide_kvar = None
        self.U_V = None
        self.charge_max = 1.0

        self.charge = None
        self.pertes_kW = None
        self.P_absorbee_kW = None
        self.eta = None
        self.Q_kvar = None
        self.cos_phi = None
        self.I_A = None
        self.citations = []
        self.df = None

    def pertes_en_charge_nominales_kW(self):
        """Part des pertes nominales qui varie avec le couple (kW)."""
        P_n = _positif('P_nominal_kW', self.P_nominal_kW)
        eta_n = _positif('eta_nominal', self.eta_nominal)
        P0 = _positif('P_vide_kW', self.P_vide_kW, zero_admis=True)
        if eta_n >= 1:
            raise ValueError(f"eta_nominal doit être < 1, reçu {eta_n!r}")
        pertes_n = P_n / eta_n - P_n
        if P0 > pertes_n:
            raise ValueError(
                f"P_vide_kW ({P0:g} kW) dépasse les pertes nominales "
                f"({pertes_n:g} kW) : données incohérentes")
        return pertes_n - P0

    @vider_si_refus
    def calculate(self):
        self.charge = self.pertes_kW = self.P_absorbee_kW = self.eta = None
        self.Q_kvar = self.cos_phi = self.I_A = self.df = None
        variables = self.pertes_en_charge_nominales_kW()
        P_n, P0 = float(self.P_nominal_kW), float(self.P_vide_kW)
        P_arbre = _positif('P_arbre_kW', self.P_arbre_kW, zero_admis=True)
        x = P_arbre / P_n
        if x > _positif('charge_max', self.charge_max) + 1e-12:
            raise ValueError(
                f"charge {x:.3f} > charge_max {self.charge_max:g} : loi non "
                "vérifiée au-delà de la charge nominale")

        options = {'cos_phi_nominal': self.cos_phi_nominal,
                   'Q_vide_kvar': self.Q_vide_kvar, 'U_V': self.U_V}
        absents = [k for k, v in options.items() if v is None]
        if absents and len(absents) < len(options):
            raise ValueError('réactif et courant : il manque ' + ', '.join(absents))
        if not absents:
            cos_n = _positif('cos_phi_nominal', self.cos_phi_nominal)
            Q0 = _positif('Q_vide_kvar', self.Q_vide_kvar, zero_admis=True)
            U = _positif('U_V', self.U_V)
            if cos_n > 1:
                raise ValueError(f"cos_phi_nominal doit être <= 1, reçu {cos_n!r}")
            Q_n = P_n / float(self.eta_nominal) * math.tan(math.acos(cos_n))
            if Q0 > Q_n:
                raise ValueError(
                    f"Q_vide_kvar ({Q0:g}) dépasse le réactif nominal ({Q_n:g} kvar)")

        self.charge = x
        self.pertes_kW = P0 + variables * x ** 2
        self.P_absorbee_kW = P_arbre + self.pertes_kW
        self.eta = P_arbre / self.P_absorbee_kW if self.P_absorbee_kW > 0 else 0.0
        if not absents:
            self.Q_kvar = Q0 + (Q_n - Q0) * x ** 2
            S = math.hypot(self.P_absorbee_kW, self.Q_kvar)
            self.cos_phi = self.P_absorbee_kW / S if S > 0 else None
            self.I_A = S * 1000.0 / (math.sqrt(3) * U)
        self.citations = [
            cite('emadi_2005', chapter=2, section='2.3.1 et 2.3.4', page='36-40',
                 note='pertes Joule en I², pertes supplémentaires au carré du couple'),
        ]
        self.df = pd.DataFrame([{g['k']: getattr(self, g['k'])
                                 for g in self.INTERFACE['resultats']}])
        return self.df


class InductionMotorEquivalentCircuit:
    """Moteur asynchrone par son circuit équivalent exact (par phase).

    Stator R1 + jX1 ; branche magnétisante Rc // jXm ; rotor ramené au stator
    R2/s + jX2 (Hughes & Drury 2013, annexe 2, Figure A2.10 p. 402). Relations :
    P_méca = (1 - s) P_entrefer, couple = P_entrefer / vitesse de synchronisme
    (éq. A2.16 p. 401) ; puissance utile = P_méca - pertes mécaniques.

    Entrées : tension de ligne, fréquence, paires de pôles, couplage, six
    impédances et ``P_mecaniques_kW``. Point de marche : ``glissement``, OU
    ``P_arbre_kW`` (le glissement est alors cherché entre 0 et celui de la
    puissance maximale). Les deux à la fois, ou aucun, sont refusés.

    Hypothèses déclarées : impédances et pertes mécaniques constantes (ni
    échauffement, ni saturation, ni effet pelliculaire au démarrage), tension
    sinusoïdale équilibrée, pertes supplémentaires non comptées. La fréquence
    est celle des réactances fournies : le modèle ne les transpose pas.

    VALIDATION
    ----------
    Hughes & Drury, *Electric Motors and Drives*, 4e éd., 2013
    (`hughes_drury_2013`), exemple résolu A2.6 p. 401-404 : 440 V, 60 Hz,
    4 pôles, triangle, 1 728 tr/min (s = 0,04), R1 0,2 ; X1 = X2 1,0 ; R2 0,3 ;
    Xm 40 ; Rc 250 ohm ; 2,5 kW mécaniques. Courant de phase 57,8 A (57,82
    publié), de ligne 100 A, P_méca 62,98 kW (62,96), couple 348 N·m, utile
    60,48 kW (60,46), pertes 9,13 kW, rendement 86,9 %. Écarts <= 0,2 %, dus
    aux arrondis intermédiaires du livre. Démarrage : 214 A publiés en
    négligeant la branche magnétisante ; le circuit exact rend 216,2 A (+1,0 %).

    Test : ``test/Reference/test_moteur_variateur_emadi_hughes.py``.
    """

    INTERFACE = {
        'titre': 'Moteur asynchrone (circuit équivalent)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'U_V', 'l': 'Tension entre phases', 'u': 'V', 'defaut': None},
            {'k': 'f_Hz', 'l': 'Fréquence', 'u': 'Hz', 'defaut': None},
            {'k': 'paires_poles', 'l': 'Paires de pôles', 'u': '-', 'defaut': None},
            {'k': 'R1', 'l': 'Résistance du stator', 'u': 'ohm', 'defaut': None},
            {'k': 'X1', 'l': 'Réactance de fuite du stator', 'u': 'ohm', 'defaut': None},
            {'k': 'R2', 'l': 'Résistance du rotor ramenée', 'u': 'ohm', 'defaut': None},
            {'k': 'X2', 'l': 'Réactance de fuite du rotor ramenée', 'u': 'ohm', 'defaut': None},
            {'k': 'Xm', 'l': 'Réactance magnétisante', 'u': 'ohm', 'defaut': None},
            {'k': 'Rc', 'l': 'Résistance des pertes fer', 'u': 'ohm', 'defaut': None},
            {'k': 'P_mecaniques_kW', 'l': 'Pertes mécaniques', 'u': 'kW', 'defaut': None},
            {'k': 'glissement', 'l': 'Glissement', 'u': '-', 'defaut': None},
            {'k': 'P_arbre_kW', 'l': "Puissance à l'arbre", 'u': 'kW', 'defaut': None},
        ],
        'choix': [{'k': 'couplage', 'l': 'Couplage', 'options': ['triangle', 'etoile'],
                   'defaut': 'triangle'}],
        'resultats': [
            {'k': 's', 'l': 'Glissement', 'u': '-'},
            {'k': 'N_tr_min', 'l': 'Vitesse', 'u': 'tr/min'},
            {'k': 'I_phase_A', 'l': 'Courant de phase', 'u': 'A'},
            {'k': 'I_ligne_A', 'l': 'Courant de ligne', 'u': 'A'},
            {'k': 'cos_phi', 'l': 'Facteur de puissance', 'u': '-'},
            {'k': 'P_absorbee_kW', 'l': 'Puissance absorbée', 'u': 'kW'},
            {'k': 'P_utile_kW', 'l': "Puissance utile à l'arbre", 'u': 'kW'},
            {'k': 'pertes_kW', 'l': 'Pertes totales', 'u': 'kW'},
            {'k': 'couple_Nm', 'l': 'Couple électromagnétique', 'u': 'N.m'},
            {'k': 'eta', 'l': 'Rendement', 'u': '-'},
        ],
    }

    def __init__(self):
        for k in ('U_V', 'f_Hz', 'paires_poles', 'R1', 'X1', 'R2', 'X2', 'Xm',
                  'Rc', 'P_mecaniques_kW', 'glissement', 'P_arbre_kW'):
            setattr(self, k, None)
        self.couplage = 'triangle'
        self._effacer()

    def _effacer(self):
        self.s = None
        self.N_tr_min = None
        self.I_phase_A = None
        self.I_ligne_A = None
        self.cos_phi = None
        self.P_absorbee_kW = None
        self.P_mecanique_kW = None
        self.P_utile_kW = None
        self.pertes_kW = None
        self.pertes_stator_kW = None
        self.pertes_rotor_kW = None
        self.pertes_fer_kW = None
        self.couple_Nm = None
        self.eta = None
        self.citations = []
        self.df = None

    def _circuit(self, s):
        """(I1, I2, Vg, V1) complexes, par phase, au glissement s."""
        V1 = self.U_V / (math.sqrt(3) if self.couplage == 'etoile' else 1.0)
        Z_rotor = complex(self.R2 / s, self.X2)
        Z_mag = 1.0 / (1.0 / self.Rc + 1.0 / complex(0.0, self.Xm))
        Z_par = Z_rotor * Z_mag / (Z_rotor + Z_mag)
        I1 = V1 / (complex(self.R1, self.X1) + Z_par)
        Vg = I1 * Z_par
        return I1, Vg / Z_rotor, Vg, V1

    def _P_utile_W(self, s):
        I2 = self._circuit(s)[1]
        return 3 * abs(I2) ** 2 * self.R2 * (1 - s) / s - 1000 * self.P_mecaniques_kW

    def _glissement_pour(self, P_W):
        """Glissement de la branche stable qui donne la puissance utile P_W."""
        grille = [10 ** (-5 + 5 * i / 2000) for i in range(2000)]
        puissances = [self._P_utile_W(s) for s in grille]
        i_max = max(range(len(grille)), key=puissances.__getitem__)
        if P_W > puissances[i_max]:
            raise ValueError(
                f"P_arbre_kW = {P_W / 1000:g} kW dépasse la puissance maximale "
                f"du moteur ({puissances[i_max] / 1000:.4g} kW)")
        return brentq(lambda s: self._P_utile_W(s) - P_W, grille[0],
                      grille[i_max], xtol=1e-14, rtol=1e-12)

    @vider_si_refus
    def calculate(self):
        self._effacer()
        for k in ('U_V', 'f_Hz', 'paires_poles', 'R1', 'X1', 'R2', 'X2', 'Xm', 'Rc'):
            _positif(k, getattr(self, k))
        _positif('P_mecaniques_kW', self.P_mecaniques_kW, zero_admis=True)
        if self.couplage not in ('triangle', 'etoile'):
            raise ValueError(f"couplage inconnu {self.couplage!r} : 'triangle' ou 'etoile'")
        if (self.glissement is None) == (self.P_arbre_kW is None):
            raise ValueError("donner soit glissement, soit P_arbre_kW (un seul des deux)")
        if self.glissement is not None:
            s = float(self.glissement)
            if not 0 < s <= 1:
                raise ValueError(f"glissement doit être dans ]0 ; 1] (moteur), reçu {s!r}")
        else:
            s = self._glissement_pour(
                1000 * _positif('P_arbre_kW', self.P_arbre_kW, zero_admis=True))

        I1, I2, Vg, V1 = self._circuit(s)
        omega_s = 2 * math.pi * self.f_Hz / self.paires_poles
        P_entrefer = 3 * abs(I2) ** 2 * self.R2 / s
        P_in = 3 * (V1 * I1.conjugate()).real
        self.s = s
        self.N_tr_min = (1 - s) * 60 * self.f_Hz / self.paires_poles
        self.I_phase_A = abs(I1)
        self.I_ligne_A = abs(I1) * (math.sqrt(3) if self.couplage == 'triangle' else 1.0)
        self.cos_phi = math.cos(cmath.phase(I1))
        self.pertes_stator_kW = 3 * abs(I1) ** 2 * self.R1 / 1000
        self.pertes_rotor_kW = 3 * abs(I2) ** 2 * self.R2 / 1000
        self.pertes_fer_kW = 3 * abs(Vg) ** 2 / self.Rc / 1000
        self.P_absorbee_kW = P_in / 1000
        self.P_mecanique_kW = (1 - s) * P_entrefer / 1000
        self.couple_Nm = P_entrefer / omega_s
        # À l'arrêt (s = 1), pas de rotation : ni pertes mécaniques ni puissance utile.
        meca = self.P_mecaniques_kW if s < 1 else 0.0
        self.P_utile_kW = self.P_mecanique_kW - meca
        self.pertes_kW = (self.pertes_stator_kW + self.pertes_rotor_kW
                          + self.pertes_fer_kW + meca)
        self.eta = self.P_utile_kW / self.P_absorbee_kW
        self.citations = [
            cite('hughes_drury_2013', chapter='A2', section='A2.5-A2.6',
                 page='401-404', note='circuit équivalent exact, éq. A2.16'),
        ]
        self.df = pd.DataFrame([{g['k']: getattr(self, g['k'])
                                 for g in self.INTERFACE['resultats']}])
        return self.df
