# -*- coding: utf-8 -*-
"""Choix d'une vis : diamètre, vitesse et accouplement pour un débit donné (DESIGN).

Plus petit diamètre de la table 5.4(a) dont la vitesse maximale conseillée couvre le débit, puis
puissance et couple par ``ScrewConveyor`` (méthode 'couper') et accouplement le plus léger de la
table 5.4(d) qui tient le couple. ``speed_rpm`` peut être imposée (arrondi du variateur).
Si aucun accouplement ne tient le couple à la vitesse nécessaire, la vis tourne plus vite (le couple
baisse à débit donné), puis le diamètre suivant est essayé.

SOURCE (``references()``) : Couper et al. 2010, § 5.3, table 5.4, p. 71 et 72.

VALIDATION (test/Reference/test_vb113_solids.py), Example 5.3, p. 72, calculé / publié : 12 / 12 in ;
    37,6 / 37,6 tr/min ; accouplement 2 / 2 in (6300 in.lb) ; à 140 ft le 2 in ne tient plus et le
    2 7/16 in est retenu, comme l'annonce le livre (limite à 137 ft).

LIMITES : celles de ``ScrewConveyor`` ; la taille maximale des morceaux n'est pas contrôlée.
"""
from ThermodynamicCycles.SolidsHandling import ScrewConveyor
from ThermodynamicCycles.SolidsHandling._units import (
    FT, HP, IN, SolidsHandlingError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Table 5.4(d) : (accouplement in, couple maximal in.lb, diamètres de vis in)
COUPLINGS = ((1.0, 950, (4,)), (1.5, 3200, (6, 9, 10)), (2.0, 6300, (9, 10, 12)), (2.4375, 9500, (12, 14)),
             (3.0, 16000, (12, 14, 16, 18)), (3.4375, 25000, (20,)))
#: 1 in.lbf en N.m
INCH_POUND = HP / 550 / FT * IN


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un convoyeur à vis", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_bulk', 'l': 'Masse volumique en vrac', 'u': 'kg/m3', 'defaut': None},
            {'k': 'L', 'l': 'Longueur de la vis', 'u': 'm', 'defaut': None},
            {'k': 'H', 'l': 'Hauteur de levée', 'u': 'm', 'defaut': 0.0},
            {'k': 'F_material', 'l': 'Facteur F de la matière', 'u': '', 'defaut': None},
            {'k': 'speed_rpm', 'l': 'Vitesse imposée (vide = calculée)', 'u': 'tr/min', 'defaut': None}],
        'choix': [
            {'k': 'material_class', 'l': 'Classe de matière', 'options': ['I', 'II', 'IIX', 'III'], 'defaut': 'II'},
            {'k': 'bearing', 'l': 'Palier intermédiaire', 'options': [
                'billes', 'regule_bronze_bois', 'bronze_autolubrifiant', 'fonte_dure'],
             'defaut': 'bronze_autolubrifiant'}],
        'resultats': [
            {'k': 'D', 'l': 'Diamètre retenu', 'u': 'm'},
            {'k': 'speed_min_rpm', 'l': 'Vitesse nécessaire', 'u': 'tr/min'},
            {'k': 'speed_used_rpm', 'l': 'Vitesse retenue', 'u': 'tr/min'},
            {'k': 'W_shaft', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'torque', 'l': "Couple à l'arbre", 'u': 'N.m'},
            {'k': 'coupling', 'l': "Diamètre de l'accouplement", 'u': 'm'}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot = self.rho_bulk = self.L = self.F_material = self.speed_rpm = None
        self.H = 0.0
        self.material_class, self.bearing = 'II', 'bronze_autolubrifiant'
        self.screw = None
        self.df = []

    def _vis(self, d, speed_rpm):
        s = ScrewConveyor.Object()
        s.m_dot, s.rho_bulk, s.L, s.H, s.D = self.m_dot, self.rho_bulk, self.L, self.H, d * IN
        s.F_material, s.material_class, s.bearing = self.F_material, self.material_class, self.bearing
        s.speed_rpm = speed_rpm
        s.calculate()
        return s

    def _accelerer(self, d, n, n_max):
        """Plus petite vitesse à laquelle l'accouplement le plus fort tient le couple.

        À débit donné la puissance est affine en vitesse (table 5.4), donc C(n) = a + b/n.
        """
        fort = max((c for c in COUPLINGS if d in c[2]), key=lambda c: c[1])
        lent, vite = self._vis(d, n), self._vis(d, n_max)
        limite = fort[1] * INCH_POUND
        if vite.torque > limite:
            return vite, []
        b = (lent.torque - vite.torque) / (1 / n - 1 / n_max)
        s = self._vis(d, min(n_max, b / (limite - lent.torque + b / n) * (1 + 1e-9)))
        return s, [fort]

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(m_dot=self.m_dot, rho_bulk=self.rho_bulk, L=self.L)
        not_negative(H=self.H)
        if self.material_class not in ('I', 'II', 'IIX', 'III'):
            raise SolidsHandlingError('classe %r : I, II, IIX ou III' % (self.material_class,))
        slope = ScrewConveyor.slope_factor(self.L, self.H)
        if slope <= 0:
            raise SolidsHandlingError('pente >= 45° : capacité nulle (p. 70)')
        Q = self.m_dot * 3600 / self.rho_bulk / FT ** 3
        debit_passe = couple_vu = None
        for d, classes in ScrewConveyor.CAPACITY.items():
            n_max, per_rpm = classes[self.material_class]
            n = Q / (per_rpm * slope)
            if n > n_max or not (self.speed_rpm is None or n <= self.speed_rpm <= n_max):
                continue
            debit_passe = d
            s = self._vis(d, self.speed_rpm or n)
            fits = [c for c in COUPLINGS if d in c[2] and c[1] * INCH_POUND >= s.torque]
            if not fits and self.speed_rpm is None:
                s, fits = self._accelerer(d, n, n_max)
            if fits:
                break
            couple_vu = s.torque if couple_vu is None else couple_vu
        else:
            if debit_passe is None:
                raise SolidsHandlingError('aucune vis de la table ne passe %.0f m3/h%s' % (
                    Q * FT ** 3, '' if self.speed_rpm is None else ' à %g tr/min' % self.speed_rpm))
            raise SolidsHandlingError('couple %.0f N.m : aucun accouplement de la table ne le tient, quels que soient '
                                      'le diamètre et la vitesse admis ; raccourcir la vis ou changer de convoyeur'
                                      % couple_vu)
        self.D, self.speed_min_rpm, self.speed_used_rpm = d * IN, n, s.speed_rpm
        self.screw = s
        self.W_shaft, self.torque = s.W_shaft, s.torque
        self.coupling = fits[0][0] * IN
        self.df = build_df(self, {
            'Diamètre (m)': self.D, 'Vitesse nécessaire (tr/min)': n, 'Vitesse retenue (tr/min)': s.speed_rpm,
            "Puissance à l'arbre (kW)": self.W_shaft / 1000, 'Couple (N.m)': self.torque,
            'Accouplement (m)': self.coupling})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('couper_2010', section='5.3', table='5.4', page='71 et 72', note='Example 5.3')]
