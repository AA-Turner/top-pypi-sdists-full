# -*- coding: utf-8 -*-
"""Économiseur à condensation (CONSIGNE) : température de sortie des fumées imposée -> bilan.

    n_v / (n_v + n_sec) = Psat(T) / P                         vapeur restante sous le point de rosée
    Q = H(fumées, T_e) - H(fumées restantes, T_s) - H(condensat liquide, T_s)

Toutes les enthalpies de l'eau (vapeur, liquide) ont la même origine : le latent et le
refroidissement du condensat ne se recouvrent pas. Les fumées viennent de n'importe quel
générateur : débit et composition humide. L'eau à chauffer passe par ``Inlet``/``Outlet``.
Enthalpies des gaz : ``HumidGasMixturePort.mixture_enthalpy_kWh_Nm3`` (CoolProp).

DIFFÉRENCE avec ``NG_Boiler_Efficiency.economiser`` : celui-ci suit la convention des classeurs
EN 12952-15 et n'existe que dans la chaudière gaz ; il n'est pas modifié.

SOURCES : Çengel et Boles, Thermodynamics, 7e éd., corrigé, problèmes 15-31, 15-57, 15-65,
15-66 ; Taplin 2014, p. 236.

HYPOTHÈSES ET LIMITES
* Fumées saturées et condensat à la température de sortie ; gaz parfaits ; pas de perte à l'ambiance.
* Point de rosée de l'EAU seulement : la rosée acide (soufre) n'est pas traitée.
* La surface d'échange n'est PAS calculée : aucun exemple chiffré trouvé. Le croisement des
  températures est contrôlé en contre-courant (``TemperatureCrossError``).
* La puissance d'un économiseur réel complet n'est comparée à aucun exemple publié : point de
  rosée, quantité condensée, latent et sensible sont validés séparément.

VALIDATION (test/Reference/test_cengel_condensation_fumees.py) : calculé / publié
    Points de rosée : 15-57 46,10 / 46,1 °C ; 15-65 41,60 / 41,5 ; 15-66 56,38 / 56,2 (la source
        interpole sa table) ; gaz naturel à 10 % d'excès d'air, Taplin : 57,4 / 58,3 °C (137 °F).
    Eau condensée à 25 °C : 15-31 1,003 / 1,003 kmol par kmol (83,6 / 83,6 %) ; 15-65 2,502 / 2,5.
    Latent : 15-65, chaleur cédée par kmol de propane 2 069 209 / 2 069 120 kJ (les enthalpies de formation
        sont celles de la source, seuls les 110 000 kJ de latent viennent du module).
    Sensible sans condensation : 15-66, 33 744 / 33 946 kJ/kmol pour 65 K (cp constants de la source, -0,6 %).
"""
from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import HumidGasMixturePort as _Gaz
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

T0 = 273.15
#: vapeur d'eau à 1 kPa : gaz parfait, comme dans HumidGasMixturePort
P_GAZ_PARFAIT = 1000.0
#: nombre de tranches du contrôle de croisement
TRANCHES = 40


class CondensingEconomizerError(ValueError):
    """Donnée impossible pour un économiseur à condensation."""


class TemperatureCrossError(CondensingEconomizerError):
    """L'eau serait plus chaude que les fumées dans l'échangeur."""


def point_de_rosee(x_H2O, P=101325.0):
    """Point de rosée de l'eau (°C) d'une fraction molaire de vapeur."""
    if not 0 < x_H2O < 1:
        raise CondensingEconomizerError('fraction de vapeur dans ]0 ; 1[ exigée')
    return ThermoPropsSI('T', 'P', x_H2O * P, 'Q', 1, 'Water') - T0


def eau_condensee(x_H2O, T_degC, P=101325.0):
    """Moles d'eau condensées par mole de fumées humides entrantes, à T."""
    if x_H2O <= 0 or T_degC >= point_de_rosee(x_H2O, P):
        return 0.0
    y = ThermoPropsSI('P', 'T', T_degC + T0, 'Q', 1, 'Water') / P
    return x_H2O - y / (1 - y) * (1 - x_H2O)


def _latent_25_J_mol(T_liquide):
    """h(vapeur, 25 °C) - h(liquide, T), J/mol."""
    hv = ThermoPropsSI('H', 'T', 25 + T0, 'P', P_GAZ_PARFAIT, 'Water')
    hl = ThermoPropsSI('H', 'T', T_liquide + T0, 'Q', 0, 'Water')
    return (hv - hl) * _Gaz.molar_mass_g_mol('H2O') / 1000


def enthalpie_J_mol(composition, T_degC, P=101325.0):
    """Enthalpie des fumées par mole ENTRANTE (vapeur restante, gaz et condensat), origine gaz à 25 °C."""
    n = eau_condensee(composition.get('H2O', 0.0), T_degC, P)
    reste = dict(composition)
    if n:
        reste['H2O'] = composition['H2O'] - n
    gaz = _Gaz.mixture_enthalpy_kWh_Nm3(reste, T_degC, 25.0, P) * 3.6e6 * _Gaz.VMOL_L / 1000
    return gaz - (n * _latent_25_J_mol(T_degC) if n else 0.0)


class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Économiseur à condensation', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'F_fumees_kg_s', 'l': 'Débit de fumées humides', 'u': 'kg/s', 'defaut': None},
            {'k': 'composition', 'l': 'Composition molaire humide {CO2, H2O, N2, O2...}', 'u': '-', 'defaut': None},
            {'k': 'T_fumees_entree_degC', 'l': "Fumées à l'entrée", 'u': '°C', 'defaut': None},
            {'k': 'T_fumees_sortie_degC', 'l': 'Fumées à la sortie (consigne)', 'u': '°C', 'defaut': None},
            {'k': 'P_fumees_Pa', 'l': 'Pression des fumées', 'u': 'Pa', 'defaut': 101325.0},
        ],
        'resultats': [
            {'k': 'Q_W', 'l': "Puissance cédée à l'eau", 'u': 'W'},
            {'k': 'Q_latent_W', 'l': 'dont condensation (latent à 25 °C)', 'u': 'W'},
            {'k': 'condensat_kg_s', 'l': 'Condensat', 'u': 'kg/s'},
            {'k': 'fraction_condensee', 'l': "Part de la vapeur d'eau condensée", 'u': '-'},
            {'k': 'T_rosee_degC', 'l': 'Point de rosée des fumées', 'u': '°C'},
            {'k': 'pincement_K', 'l': 'Écart minimal fumées-eau (contre-courant)', 'u': 'K'},
        ],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 1.0, 't_c': 25.0, 'p_bar': 3.0}],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.F_fumees_kg_s = self.composition = None
        self.T_fumees_entree_degC = self.T_fumees_sortie_degC = None
        self.P_fumees_Pa = 101325.0
        self.df = []

    @vider_si_refus
    def calculate(self):
        e, P = self.Inlet, self.P_fumees_Pa
        T1, T2, c = self.T_fumees_entree_degC, self.T_fumees_sortie_degC, self.composition
        if None in (e.P, e.h, e.F) or not e.F > 0:
            raise CondensingEconomizerError("P, h et débit > 0 de l'eau exigés")
        if not c or min(c.values()) < 0 or abs(sum(c.values()) - 1) > 1e-3:
            raise CondensingEconomizerError('composition molaire de somme 1 exigée')
        if self.F_fumees_kg_s is None or not self.F_fumees_kg_s > 0 or T1 is None or T2 is None or not T1 > T2:
            raise CondensingEconomizerError('débit de fumées > 0 et refroidissement T entrée > T sortie exigés')
        if T2 <= 0:
            raise CondensingEconomizerError('sortie des fumées à %.1f °C : le condensat gèle' % T2)
        M = sum(x * _Gaz.molar_mass_g_mol(sp) for sp, x in c.items()) / 1000
        n = self.F_fumees_kg_s / M
        x = c.get('H2O', 0.0)
        self.T_rosee_degC = point_de_rosee(x, P) if x > 0 else None
        h1 = enthalpie_J_mol(c, T1, P)
        self.Q_W = n * (h1 - enthalpie_J_mol(c, T2, P))
        # l'eau déjà liquide à l'entrée (T1 sous le point de rosée) n'est pas condensée ici
        w = eau_condensee(x, T2, P) - eau_condensee(x, T1, P)
        self.fraction_condensee = w / x if x else 0.0
        self.condensat_kg_s = n * w * _Gaz.molar_mass_g_mol('H2O') / 1000
        self.Q_latent_W = n * w * _latent_25_J_mol(25.0)
        self.Outlet.fluid, self.Outlet.F, self.Outlet.P = e.fluid, e.F, e.P
        self.Outlet.h = e.h + self.Q_W / e.F
        # Contrôle le long de l'échangeur : le palier de condensation peut pincer au milieu
        ecarts = []
        for i in range(TRANCHES + 1):
            T = T2 + (T1 - T2) * i / TRANCHES
            q = self.Q_W - n * (h1 - enthalpie_J_mol(c, T, P))
            ecarts.append(T + T0 - ThermoPropsSI('T', 'P', e.P, 'H', e.h + q / e.F, e.fluid))
        self.pincement_K = min(ecarts)
        if self.pincement_K <= 0:
            raise TemperatureCrossError("croisement de %.1f K : relever la sortie des fumées ou le débit d'eau"
                                        % -self.pincement_K)
        self.df = build_df(self, {
            'Puissance (W)': self.Q_W, 'dont latent (W)': self.Q_latent_W, 'Condensat (kg/s)': self.condensat_kg_s,
            'Vapeur condensée (%)': 100 * self.fraction_condensee, 'Point de rosée (°C)': self.T_rosee_degC,
            'Pincement (K)': self.pincement_K})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('cengel_boles_2011_solutions', chapter=15, page='15-20, 15-40, 15-49, 15-50',
                 note='problèmes 15-31, 15-57, 15-65, 15-66'),
            cite('taplin_2014', chapter=12, page='236', note='point de rosée du gaz naturel')]
