# -*- coding: utf-8 -*-
"""Analyse des fumées d'une chaudière : pertes de Siegert, excès d'air par le CO2 ou avec le CO, cohérence des mesures.

Fonctions communes aux classes ``NG_Boiler_Efficiency``, ``SolidFuel_Boiler_Efficiency`` et ``FuelOil_Boiler_Efficiency``,
qui les appellent par leurs options. Pertes de Siegert, en % du PCI :

    perte = c · (T fumées − T air) / CO2          températures en °C, CO2 en % des fumées sèches

SOURCES (``references()``) : formule et coefficients, BREF efficacité énergétique 2009, éq. 3.4 et table 3.3, p. 125
(PDF 157) ; excès d'air avec CO, Kreider 2001, éq. (4.1.5), p. PDF 211.

LECTURE DE LA TABLE 3.3 : « Natural gas (LCV) » et « (HCV) » désignent ici deux GAZ, à bas et à haut pouvoir calorifique, et
non deux bases de calcul. L'exemple de la page (« high quality natural gas ») prend le coefficient HCV, et les deux donnent
la même perte à 1 % près alors que PCI et PCS diffèrent de 11 %. Le bilan complet du méthane le confirme : 10,95 % du PCI ou
9,85 % du PCS, pour 11,13 % par Siegert. C'est une déduction, le BREF ne l'écrit pas.

VALIDATION (test/Reference/test_vb164_combustion_et_eclairage.py), calculé / publié :
    BREF p. 125 : 240 °C, CO2 9,8 %, air à 10 puis 30 °C : 11,13 / 11,1 % et 10,16 / 10,2 % ;
    Barma 2017, tables 5 et 6, p. PDF 7, coefficient 0,53 : 5,50 / 5,5 % ; 15,66 / 16,2 % : valeur publiée non retrouvée ;
    Kreider 2001, Example 2, p. PDF 211 : excès d'air 16,34 / 16,3 % ; table 4.1.4, p. PDF 212, excès d'air du gaz naturel
    d'après son CO2 : 19,5, 39,1 et 58,7 / 20, 40 et 60 %.
Robertson 1981, p. PDF 37, imprime un coefficient de 0,17 pour le fioul : FAUX, trois fois
trop faible devant le bilan complet et devant l'abaque de la même page.

LIMITES : Siegert ne compte que la chaleur sensible des fumées : ni imbrûlés, ni parois, ni condensation. « Petrol » du BREF
n'est pas défini : il est repris sous ce nom. Les coefficients d'un autre combustible sont à saisir.
"""
AUCUN, SAISI = 'Aucun', 'Coefficient saisi'
GAZ_HAUT, GAZ_BAS = 'Gaz naturel à haut pouvoir calorifique', 'Gaz naturel à bas pouvoir calorifique'
FIOUL_LOURD, PETROL, ANTHRACITE = 'Fioul lourd', 'Petrol (BREF)', 'Anthracite'

#: BREF 2009, table 3.3 : c = a + b · T fumées (°C) + d · CO2 (%)
SIEGERT = {ANTHRACITE: (0.6459, 0.0000220, 0.00473), FIOUL_LOURD: (0.5374, 0.0000181, 0.00717),
           PETROL: (0.5076, 0.0000171, 0.00774), GAZ_BAS: (0.385, 0.0, 0.00870), GAZ_HAUT: (0.390, 0.0, 0.00860)}

#: attributs calculés, vidés avant chaque calcul
RESULTATS = ('efficiency_fuel_LHV', 'efficiency_fuel_HHV', 'CO2_dry_pct', 'CO2_max_pct', 'excess_air_from_CO2_pct',
             'siegert_c', 'siegert_loss_pct', 'siegert_efficiency_pct', 'message')


def references():
    """Citations des formules et de leurs cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('ec_bref_ene_2009', chapter='3', table='3.3', page='125 (PDF 157)', note='éq. 3.4, Siegert'),
            cite('kreider_2001', chapter='4', page='PDF 211', note="éq. (4.1.5), excès d'air avec CO, Example 2"),
            cite('barma_2017', table='5 et 6', page='PDF 7', note='Siegert, coefficient 0,53'))


def _fr(x, chiffres=3):
    return ('%.*g' % (chiffres, x)).replace('.', ',')


def siegert_coefficient(fuel, CO2_pct, T_gas_C, coefficient=None):
    """Coefficient c de Siegert : table 3.3 du BREF, ou ``coefficient`` saisi."""
    if fuel == SAISI:
        if coefficient is None or not 0 < coefficient < 2:
            raise ValueError('coefficient de Siegert %r : nombre entre 0 et 2 attendu avec « %s »' % (coefficient, SAISI))
        return float(coefficient)
    if fuel not in SIEGERT:
        raise ValueError('combustible de Siegert %r inconnu (%s)' % (fuel, ', '.join([*SIEGERT, SAISI])))
    a, b, d = SIEGERT[fuel]
    return a + b * T_gas_C + d * CO2_pct


def siegert_loss(coefficient, T_gas_C, T_air_C, CO2_pct):
    """Pertes par les fumées, en % (BREF 2009, éq. 3.4)."""
    if not CO2_pct > 0:
        raise ValueError('Siegert : CO2 %r %% : valeur positive attendue' % CO2_pct)
    return coefficient * (T_gas_C - T_air_C) / CO2_pct


def excess_air_orsat(O2_pct, N2_pct, CO_pct=0.0):
    """Excès d'air (fraction) d'une analyse O2, N2, CO sur sec, sans la composition du combustible (Kreider éq. 4.1.5)."""
    libre = O2_pct - 0.5 * CO_pct
    if libre < 0:
        raise ValueError("CO %r %% pour O2 %r %% : défaut d'air, l'excès d'air n'est pas défini" % (CO_pct, O2_pct))
    if 0.264 * N2_pct <= libre:
        raise ValueError('O2 %r %% et N2 %r %% : analyse impossible' % (O2_pct, N2_pct))
    return libre / (0.264 * N2_pct - libre)


class DryFlueGas:
    """Fumées sèches d'un combustible de composition connue, Nm³ par unité de combustible.

    ``CO2_0`` et ``V_0`` : CO2 et volume total sans excès d'air ; ``CO2_air`` et ``air_0`` : CO2 et volume de l'air théorique."""

    def __init__(self, CO2_0, V_0, CO2_air, air_0):
        self.CO2_0, self.V_0, self.CO2_air, self.air_0 = CO2_0, V_0, CO2_air, air_0

    def CO2(self, ea):
        """Fraction de CO2 pour un excès d'air ``ea`` (fraction)."""
        return (self.CO2_0 + ea * self.CO2_air) / (self.V_0 + ea * self.air_0)

    def excess_air(self, CO2):
        """Excès d'air (fraction) pour une fraction de CO2 ; refus au-dessus du CO2 maximal du combustible."""
        maxi = self.CO2(0.0)
        if not self.CO2_air / self.air_0 < CO2 <= maxi * (1 + 1e-9):
            raise ValueError('CO2 mesuré %s %% : au plus %s %% avec ce combustible (saisir une fraction, 0.098 pour 9,8 %%)'
                             % (_fr(100 * CO2), _fr(100 * maxi)))
        return max(0.0, (self.CO2_0 - CO2 * self.V_0) / (CO2 * self.air_0 - self.CO2_air))


def controler_saisies(m):
    """Refus communs aux classes, avant tout calcul."""
    if m.CO2_measured is not None and not 0 < m.CO2_measured < 1:
        raise ValueError('CO2_measured = %r : fraction entre 0 et 1 attendue (0.098 pour 9,8 %%)' % m.CO2_measured)
    if m.O2_measured is None and m.CO2_measured is None:
        raise ValueError("O2 et CO2 des fumées absents : l'un des deux est nécessaire")
    if m.siegert_fuel != AUCUN:
        siegert_coefficient(m.siegert_fuel, 10.0, 200.0, m.siegert_coefficient)
    if not m.CO2_tolerance > 0:
        raise ValueError('CO2_tolerance = %r : fraction positive attendue (0.005 pour 0,5 point)' % m.CO2_tolerance)
    if m.CO_in_excess_air and m.O2_basis != 'dry' and m.O2_measured is not None:
        raise ValueError("excès d'air tenant compte du CO : O2 sur fumées sèches (O2_basis = 'dry') nécessaire")


def oxygene_sans_CO(O2, CO):
    """O2 sec restant si le CO finissait de brûler (CO + O2/2 -> CO2) ; fractions."""
    if O2 < 0.5 * CO:
        raise ValueError("CO %s %% pour O2 %s %% : défaut d'air, le bilan de la chaudière suppose un excès d'air"
                         % (_fr(100 * CO), _fr(100 * O2)))
    return (O2 - 0.5 * CO) / (1 - 0.5 * CO)


def CO2_sans_CO(CO2, CO):
    """CO2 sec si le CO finissait de brûler ; fractions."""
    return (CO2 + CO) / (1 - 0.5 * CO)


def publier_analyse(m, fumees, ea, CO, T_air_C, utile_LHV, utile_HHV, combustible_LHV, combustible_HHV):
    """Publie sur le modèle ``m`` les résultats de ``RESULTATS`` ; rend les lignes à ajouter au tableau, si une option sert.

    ``CO`` : fraction de CO dans les fumées sèches. ``combustible_*`` : débit × pouvoir calorifique, sans chaleur sensible."""
    messages = []
    m.efficiency_fuel_LHV = float(utile_LHV / combustible_LHV) if combustible_LHV > 0 else None
    m.efficiency_fuel_HHV = float(utile_HHV / combustible_HHV) if combustible_HHV > 0 else None
    CO2 = fumees.CO2(ea)
    m.CO2_dry_pct, m.CO2_max_pct = 100 * CO2, 100 * fumees.CO2(0.0)
    mesure = m.CO2_measured
    if mesure is not None:
        complet = CO2_sans_CO(mesure, CO) if m.CO_in_excess_air else mesure
        try:
            m.excess_air_from_CO2_pct = 100 * fumees.excess_air(complet)
            par_CO2 = "%s %% d'excès d'air" % _fr(m.excess_air_from_CO2_pct)
        except ValueError:                             # l'O2 fait foi : la contradiction est dite, pas refusée
            m.excess_air_from_CO2_pct, par_CO2 = None, 'plus que le maximum du combustible, %s %%' % _fr(m.CO2_max_pct)
        if m.O2_measured is not None and abs(complet - CO2) > m.CO2_tolerance:
            messages.append("CO2 et O2 mesurés se contredisent : avec O2 = %s %%, le CO2 devrait être %s %% et non %s %% (%s). "
                            "Vérifier les mesures et la composition du combustible."
                            % (_fr(100 * m.O2_measured), _fr(100 * CO2), _fr(100 * mesure), par_CO2))
    if m.excess_air_entered_pct is not None:
        if m.excess_air_entered_pct < 0:
            raise ValueError("excès d'air relevé %r %% : valeur positive attendue" % m.excess_air_entered_pct)
        attendu = fumees.CO2(m.excess_air_entered_pct / 100)
        reference = CO2 if mesure is None else complet
        if abs(attendu - reference) > m.CO2_tolerance:
            source = "l'O2 mesuré" if mesure is None else 'le CO2 mesuré'
            messages.append("Excès d'air relevé et %s se contredisent : avec %s %% d'excès d'air, le CO2 devrait être %s %% et "
                            "non %s %% (%s)." % (source, _fr(m.excess_air_entered_pct), _fr(100 * attendu), _fr(100 * reference),
                                                 "%s %% d'excès d'air" % _fr(100 * ea) if mesure is None else par_CO2))
    if m.CO_in_excess_air and not CO:
        messages.append("Excès d'air avec CO demandé, mais CO nul : sans effet.")
    if m.siegert_fuel != AUCUN:
        CO2_pct = 100 * (CO2 if mesure is None else mesure)
        m.siegert_c = siegert_coefficient(m.siegert_fuel, CO2_pct, m.T_fg, m.siegert_coefficient)
        m.siegert_loss_pct = siegert_loss(m.siegert_c, m.T_fg, T_air_C, CO2_pct)
        m.siegert_efficiency_pct = 100 - m.siegert_loss_pct
        proposes = next(c['options'] for c in m.INTERFACE['choix'] if c['k'] == 'siegert_fuel')
        if m.siegert_fuel not in proposes:
            messages.append("Coefficient de Siegert « %s » : prévu pour un autre combustible que celui de cette chaudière."
                            % m.siegert_fuel)
        if m.T_fg < m.T_condensation:
            messages.append('Fumées sous leur point de rosée : Siegert ignore la chaleur de condensation.')
    if m.siegert_coefficient is not None and m.siegert_fuel != SAISI:
        messages.append('Coefficient de Siegert non utilisé : choisir « %s ».' % SAISI)
    m.message = ' '.join(messages)
    if not (m.siegert_fuel != AUCUN or m.CO_in_excess_air or mesure is not None or m.excess_air_entered_pct is not None):
        return []                                      # tableau historique inchangé
    lignes = [('--- FLUE GAS ANALYSIS (option) ---', ''), ('Efficiency on fuel LHV only (%)', 100 * m.efficiency_fuel_LHV),
              ('Efficiency on fuel HHV only (%)', 100 * m.efficiency_fuel_HHV), ('CO2 dry, calculated (%)', m.CO2_dry_pct),
              ('CO2 dry, maximum (%)', m.CO2_max_pct), ('CO2 dry, measured (%)', None if mesure is None else 100 * mesure),
              ('Excess air from CO2 (%)', m.excess_air_from_CO2_pct), ('Siegert coefficient (-)', m.siegert_c),
              ('Siegert flue gas loss (%)', m.siegert_loss_pct), ('Siegert efficiency (%)', m.siegert_efficiency_pct),
              ('Message', m.message)]
    return [(k, 'N/A' if v is None else round(v, 4) if isinstance(v, float) else v) for k, v in lignes]
