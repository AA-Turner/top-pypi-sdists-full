# -*- coding: utf-8 -*-
"""Foyer (DESIGN) : température de sortie visée -> surface, dimensions et flux d'une chambre à section rectangulaire.

    Q = F cp (T_ad - Ts) ;  Tg = T_ad - Q/(d F cp),  d = 1 (bien mélangé) ou 4/3 (Hottel)
    At tel que rayonné + convecté + pertes = Q ;  L = 3,6 V/At

Mêmes relations et mêmes données que ``RadiantFurnace``, résolues pour la largeur de la chambre ; les proportions profondeur /
largeur et hauteur / largeur sont données. ``cooled_fraction`` est la part de surface refroidie, le reste est réfractaire.

SOURCES, HYPOTHÈSES ET LIMITES : celles de ``RadiantFurnace``. Le flux et le dégagement par volume sont des résultats à comparer
aux limites du constructeur : aucune limite n'est imposée ici.

VALIDATION (test/Reference/test_radiant_furnace.py), calculé / publié
    VDI Heat Atlas 2010, K5 § 3.2 p. 1010 et 1011 : pour sortir à 1 567 K, chambre 5,00 x 5,00 x 15,0 / 5 x 5 x 15 m,
        surface 350 / 350 m2, faisceau 3,86 / 3,86 m.
    Mullinger 2014, exemple 6.1 p. 225 et 226, four au gaz naturel : surface totale 754,1 / 754 m2 pour échanger 25,38 MW.
"""
from scipy.optimize import brentq

from ThermodynamicCycles.RadiantFurnace.RadiantFurnace import (
    FurnaceModel, RadiantFurnaceError, check_common, check_solution, heat_rates, publish, references, results_table)
from ThermodynamicCycles.results_frame import vider_si_refus

__all__ = ['Object', 'references']

W_RANGE = (0.05, 200.0)                 # m, largeur cherchée


class Object(FurnaceModel):
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Foyer de four ou de chaudière (dimensionnement)', 'entrees': [], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'T_out_design_degC', 'l': 'Température visée des fumées en sortie', 'u': '°C', 'defaut': None},
            {'k': 'Q_fuel_W', 'l': 'Chaleur libérée par le combustible (PCI)', 'u': 'W', 'defaut': None},
            {'k': 'Q_preheat_W', 'l': "Chaleur sensible de l'air et du combustible", 'u': 'W', 'defaut': 0.0},
            {'k': 'F_gas_kg_s', 'l': 'Débit de fumées', 'u': 'kg/s', 'defaut': None},
            {'k': 'cp_gas', 'l': 'Chaleur massique moyenne des fumées', 'u': 'J/(kg.K)', 'defaut': None},
            {'k': 'T_ref_degC', 'l': 'Ambiance et référence', 'u': '°C', 'defaut': 25.0},
            {'k': 'depth_ratio', 'l': 'Profondeur / largeur', 'u': '-', 'defaut': 1.0},
            {'k': 'height_ratio', 'l': 'Hauteur / largeur', 'u': '-', 'defaut': None},
            {'k': 'cooled_fraction', 'l': 'Part de surface refroidie', 'u': '-', 'defaut': 1.0},
            {'k': 'T_wall_degC', 'l': 'Température de la surface refroidie', 'u': '°C', 'defaut': None},
            {'k': 'eps_wall', 'l': 'Émissivité de la surface refroidie', 'u': '-', 'defaut': None},
            {'k': 'h_conv', 'l': 'Convection vers la surface refroidie', 'u': 'W/(m2.K)', 'defaut': 0.0},
            {'k': 'U_loss', 'l': 'Déperdition du réfractaire', 'u': 'W/(m2.K)', 'defaut': 0.0},
            {'k': 'y_CO2', 'l': 'CO2 des fumées humides', 'u': 'mol/mol', 'defaut': None},
            {'k': 'y_H2O', 'l': 'H2O des fumées humides', 'u': 'mol/mol', 'defaut': None},
            {'k': 'y_O2', 'l': 'O2 des fumées humides', 'u': 'mol/mol', 'defaut': 0.0},
            {'k': 'P_gas', 'l': 'Pression du foyer', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'eps_gas_given', 'l': 'Émissivité du gaz ou de la flamme, si donnée', 'u': '-', 'defaut': None},
            {'k': 'alpha_gas_given', 'l': 'Absorptivité, si donnée (vide : gaz gris)', 'u': '-', 'defaut': None},
        ],
        'choix': [
            {'k': 'radiation', 'l': 'Émissivité du gaz', 'options': ['Leckner', 'trois gaz gris', 'émissivité donnée'],
             'defaut': 'Leckner'},
            {'k': 'exit_model', 'l': 'Température de sortie', 'options': ['bien mélangé', 'Hottel (4/3)'],
             'defaut': 'bien mélangé'},
        ],
        'resultats': [
            {'k': 'width', 'l': 'Largeur de la chambre', 'u': 'm'},
            {'k': 'height', 'l': 'Hauteur de la chambre', 'u': 'm'},
            {'k': 'A_total', 'l': 'Surface totale des parois', 'u': 'm2'},
            {'k': 'A_cooled', 'l': 'Surface refroidie', 'u': 'm2'},
            {'k': 'volume', 'l': 'Volume du foyer', 'u': 'm3'},
            {'k': 'L_beam', 'l': 'Longueur moyenne de faisceau', 'u': 'm'},
            {'k': 'q_volume', 'l': 'Dégagement de chaleur par volume', 'u': 'W/m3'},
            {'k': 'T_out_degC', 'l': 'Fumées en sortie de foyer', 'u': '°C'},
            {'k': 'T_gas_degC', 'l': 'Gaz rayonnant', 'u': '°C'},
            {'k': 'T_adiabatic_degC', 'l': 'Flamme adiabatique', 'u': '°C'},
            {'k': 'Q_walls_W', 'l': 'Reçu par la surface refroidie', 'u': 'W'},
            {'k': 'Q_loss_W', 'l': 'Pertes du réfractaire', 'u': 'W'},
            {'k': 'q_wall', 'l': 'Flux moyen sur la surface refroidie', 'u': 'W/m2'},
            {'k': 'efficiency', 'l': 'Rendement du foyer', 'u': '-'},
            {'k': 'eps_gas', 'l': 'Émissivité du gaz', 'u': '-'},
            {'k': 'residual', 'l': 'Résidu du bilan', 'u': '-'},
        ],
    }

    def _geometry(self, w):
        """(surface totale, volume, longueur de faisceau) pour une largeur w."""
        r, s = self.depth_ratio, self.height_ratio
        A, V = 2 * w ** 2 * (r + s + r * s), w ** 3 * r * s
        return A, V, 3.6 * V / A

    @vider_si_refus
    def calculate(self):
        check_common(self)
        if not (self.depth_ratio > 0 and self.height_ratio > 0 and 0 < self.cooled_fraction <= 1):
            raise RadiantFurnaceError('proportions > 0 et part refroidie dans ]0 ; 1] exigées')
        T_out = self.T_out_design_degC + 273.15
        if not T_out < self._Tad:
            raise RadiantFurnaceError('sortie visée au-dessus de la flamme adiabatique (%.0f °C)' % (self._Tad - 273.15))
        Q = self._C * (self._Tad - T_out)
        Tg = self._Tad - Q / (self._d * self._C)
        if not Tg > self._Tw:
            raise RadiantFurnaceError('gaz rayonnant à %.0f °C, sous la paroi : sortie visée trop basse' % (Tg - 273.15))

        def rates(w):
            A, _, L = self._geometry(w)
            return heat_rates(self, Tg, A * self.cooled_fraction, A * (1 - self.cooled_fraction), L)

        def balance(w):
            return sum(rates(w)[:3]) - Q

        if not balance(W_RANGE[0]) < 0 < balance(W_RANGE[1]):
            raise RadiantFurnaceError('aucune largeur de %g à %g m ne donne cette sortie' % W_RANGE)
        w = brentq(balance, *W_RANGE, xtol=1e-10)
        A, V, L = self._geometry(w)
        Ac = A * self.cooled_fraction
        final = rates(w)
        check_solution(self, Tg, Ac, A - Ac, L, final[3])
        self.width, self.height, self.A_total, self.A_cooled = w, w * self.height_ratio, A, Ac
        self.volume, self.L_beam, self.q_volume = V, L, self._H / V
        publish(self, Tg, Ac, final)
        self.df = results_table(self, {
            'Largeur (m)': w, 'Profondeur (m)': w * self.depth_ratio, 'Hauteur (m)': self.height, 'Surface totale (m2)': A,
            'Volume (m3)': V, 'Dégagement par volume (kW/m3)': self.q_volume / 1e3})
