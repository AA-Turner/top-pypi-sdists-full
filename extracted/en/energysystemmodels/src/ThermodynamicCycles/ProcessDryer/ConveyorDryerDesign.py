# -*- coding: utf-8 -*-
"""Dimensionnement d'un séchoir à bande : surface, longueur et vitesse de la bande (DESIGN).

    durée de séchage t : donnée, ou calculée par ``DryingKinetics`` (constante de temps, X_c, X_e)
    charge            M = t F (1 + X_in)
    volume            H = M/rho_layer
    surface, longueur A = H/Z ; L = A/largeur ; vitesse u = L/t
    air traversant    A u_air

``rho_layer``, masse volumique apparente de la couche humide, est donnée, ou calculée quand elle est vide :
(1 - void) (1 + X_in)/(1/rho_s + X_in/rho_w), solide et eau à volumes additifs.

SOURCE (``references()``) : Mujumdar 2006, chap. 5 (Maroulis, Saravacos et Mujumdar), § 5.3, table 5.10,
éq. T10.5, T10.6, T10.13 à T10.17, T10.19 et T10.24.

VALIDATION (test/Reference/test_vb105_dryer_design.py)
    Mujumdar 2006, fig. 5.5, 0,10 t/h de solide sec, X de 10 à 0,1, calculé / publié : durée 2,86 / 2,87 h
        (constante de temps imprimée arrondie, 0,54 h) ; charge 3,14 / 3,16 t ; volume 5,03 / 5,06 m3 ;
        surface 25,2 / 25 m2 ; longueur 12,6 / 12,6 m ; vitesse 4,4 / 4,4 m/h ; évaporation 39,3 / 39,1 kg/h/m2.
    La table 5.10 imprime M = (1 - void) rho_s H, qui donnerait 3,0 m3 : la figure n'est retrouvée (à 0,6 %)
        qu'avec la masse volumique du produit HUMIDE. C'est elle qui est retenue.

LIMITES : air à conditions constantes le long de la bande (fort recyclage) ; bande chargée comme à l'entrée
    sur toute sa longueur (ni retrait, ni étages, ni reprise en couche plus épaisse) ; constante de temps
    issue d'un essai sur la même couche, sans valeur par défaut. Chaleur et débit d'air neuf :
    ``ConvectiveDryer``. Perte de charge et ventilateur : non traités.
"""
from ThermodynamicCycles.ProcessDryer import DryingKinetics
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError as DryerError
from ThermodynamicCycles.SolidsHandling._units import clear_results, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un séchoir à bande", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'F_dry', 'l': 'Débit de solide sec', 'u': 'kg/s', 'defaut': None},
            {'k': 'X_in', 'l': "Teneur en eau à l'entrée (base sèche)", 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_out', 'l': 'Teneur en eau à la sortie (base sèche)', 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_e', 'l': "Teneur en eau d'équilibre (base sèche)", 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_c', 'l': 'Teneur critique (vide = vitesse décroissante dès le départ)', 'u': 'kg/kg',
             'defaut': None},
            {'k': 'tau_product', 'l': 'Constante de temps du produit (mode cinetique)', 'u': 's', 'defaut': None},
            {'k': 't_imposed', 'l': 'Durée de séchage (mode duree)', 'u': 's', 'defaut': None},
            {'k': 'Z', 'l': 'Épaisseur de la couche', 'u': 'm', 'defaut': None},
            {'k': 'width', 'l': 'Largeur de la bande', 'u': 'm', 'defaut': None},
            {'k': 'rho_layer', 'l': 'Masse volumique de la couche humide (vide = calculée)', 'u': 'kg/m3',
             'defaut': None},
            {'k': 'rho_s', 'l': 'Masse volumique du solide sec', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_w', 'l': "Masse volumique de l'eau du produit", 'u': 'kg/m3', 'defaut': 1000.0},
            {'k': 'void', 'l': 'Fraction de vide de la couche', 'u': '-', 'defaut': None},
            {'k': 'u_air', 'l': "Vitesse de l'air à travers la bande (vide = non calculé)", 'u': 'm/s',
             'defaut': None}],
        'choix': [{'k': 'time_from', 'l': 'Durée de séchage donnée par', 'options': ['cinetique', 'duree'],
                   'defaut': 'cinetique'}],
        'resultats': [
            {'k': 't_drying', 'l': 'Durée de séchage', 'u': 's'},
            {'k': 'holdup', 'l': 'Charge de produit sur la bande', 'u': 'kg'},
            {'k': 'V_layer', 'l': 'Volume de la couche', 'u': 'm3'},
            {'k': 'A_belt', 'l': 'Surface de bande', 'u': 'm2'},
            {'k': 'L', 'l': 'Longueur de bande', 'u': 'm'},
            {'k': 'u_belt', 'l': 'Vitesse de la bande', 'u': 'm/s'},
            {'k': 'm_evap', 'l': 'Eau évaporée', 'u': 'kg/s'},
            {'k': 'evap_flux', 'l': 'Évaporation par surface de bande', 'u': 'kg/m2/s'},
            {'k': 'V_air', 'l': "Débit d'air traversant la bande", 'u': 'm3/s'},
            {'k': 'rho_used', 'l': 'Masse volumique de la couche humide', 'u': 'kg/m3'}]}

    def __init__(self):
        self.Timestamp = None
        self.F_dry = self.X_in = self.X_out = self.X_e = self.X_c = self.tau_product = self.t_imposed = None
        self.Z = self.width = self.rho_layer = self.rho_s = self.void = self.u_air = None
        self.rho_w = 1000.0
        self.time_from = 'cinetique'
        self.df = []

    def _drying_time(self):
        if self.time_from == 'duree':
            positive(t_imposed=self.t_imposed, X_in=self.X_in)
            not_negative(X_out=self.X_out)
            if not self.X_out < self.X_in:
                raise DryerError('il faut X_out < X_in (reçu %g et %g)' % (self.X_out, self.X_in))
            return self.t_imposed
        if self.time_from != 'cinetique':
            raise DryerError('time_from %r : cinetique ou duree' % (self.time_from,))
        k = DryingKinetics.Object()
        k.rate_from, k.tau_product = 'constante_temps', self.tau_product
        k.X_in, k.X_out, k.X_c, k.X_e = self.X_in, self.X_out, self.X_c, self.X_e
        k.calculate()
        return k.t_total

    def _layer_density(self):
        if self.rho_layer is not None:
            positive(rho_layer=self.rho_layer)
            return self.rho_layer
        positive(rho_s=self.rho_s, rho_w=self.rho_w)
        if self.void is None or not 0 <= self.void < 1:
            raise DryerError('void : fraction de vide entre 0 et 1 exigée (reçu %r), ou donner rho_layer' % (self.void,))
        return (1 - self.void) * (1 + self.X_in) / (1 / self.rho_s + self.X_in / self.rho_w)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(F_dry=self.F_dry, Z=self.Z, width=self.width)
        t, V_air = self._drying_time(), None
        rho = self._layer_density()
        holdup = t * self.F_dry * (1 + self.X_in)
        area = holdup / rho / self.Z
        if self.u_air is not None:
            positive(u_air=self.u_air)
            V_air = self.u_air * area
        self.t_drying, self.holdup, self.rho_used = t, holdup, rho
        self.V_layer, self.A_belt, self.L = holdup / rho, area, area / self.width
        self.u_belt = self.L / t
        self.m_evap = self.F_dry * (self.X_in - self.X_out)
        self.evap_flux = self.m_evap / area
        self.V_air = V_air
        self.df = build_df(self, {
            'Durée de séchage (h)': t / 3600, 'Charge sur la bande (kg)': holdup, 'Surface de bande (m2)': area,
            'Longueur (m)': self.L, 'Vitesse de la bande (m/h)': self.u_belt * 3600,
            'Eau évaporée (kg/h)': self.m_evap * 3600, 'Évaporation (kg/h/m2)': self.evap_flux * 3600,
            "Débit d'air traversant (m3/s)": V_air})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('mujumdar_2006', chapter='5', table='5.10', note='§ 5.3, solution chiffrée fig. 5.5')]
