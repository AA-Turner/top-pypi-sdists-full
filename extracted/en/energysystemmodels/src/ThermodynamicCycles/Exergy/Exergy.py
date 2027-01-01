"""Grandeurs exergetiques elementaires d'un flux et d'un transfert.

L'exergie mesure le TRAVAIL MAXIMAL recuperable en amenant reversiblement un
flux a l'equilibre avec l'ambiance. Elle repond a la question a laquelle le
premier principe ne repond pas : 1 kWh a 500 degC et 1 kWh a 25 degC portent
la meme energie, pas la meme valeur.

Ce module ne traite que l'exergie PHYSIQUE (thermomecanique). L'exergie
chimique -- indispensable des qu'un composant brule, reforme ou separe une
matiere -- n'est PAS calculee ici ; voir la limite assumee en fin de
docstring.

Definitions implementees
------------------------
Fonction exergie specifique (Kotas eq. 2.10) :

    beta = h - T0.s

Exergie physique specifique d'un flux (Kotas eq. 2.9 et 2.11) :

    eps_ph = (h - T0.s) - (h0 - T0.s0) = beta - beta0

ou l'indice 0 designe l'etat ambiant (T0, P0), dit "etat mort" : c'est l'etat
ou le flux n'a plus aucun travail a offrir. Kotas eq. 2.12 note un point
pratique important : une DIFFERENCE d'exergie physique ne fait intervenir que
T0, jamais P0. P0 ne fixe que le zero de l'echelle.

Decomposition thermique / pression (Kotas ch.4, note p.109) :

    eps_dP = exergie physique de l'etat (T0, P)      -- constante sur une isobare
    eps_dT = eps_ph - eps_dP                          -- nulle sur l'isotherme T0

Elle repond a "cette exergie est-elle de la chaleur ou de la pression ?", ce
qui decide du composant capable de la valoriser (detendeur ou echangeur).

Exergie d'un transfert thermique (Kotas eq. 3.12) :

    E_Q = Q . (T - T0) / T

Le facteur de Carnot (T - T0)/T est NEGATIF sous l'ambiance : une chaleur
recue d'une source froide fait SORTIR de l'exergie du systeme. Ce n'est pas
une anomalie de signe, c'est le fonctionnement d'un evaporateur frigorifique
(Kotas fig. 3.16). La convention est donc unique et signee : Q > 0 = chaleur
ENTRANT dans le systeme.

Exergie d'un travail : un travail est integralement de l'exergie. Aucune
fonction n'est necessaire.

Sources
-------
    T. J. KOTAS, "The Exergy Method of Thermal Plant Analysis",
    Krieger, reimpression 1995 (1re ed. Butterworths 1985).
    -> cle registre : 'kotas_1995'

    A. LALLEMAND, "Energie, exergie, economie, thermo-economie",
    Journees Internationales de Thermique, Albi, 2007 (HAL-00189701).
    -> cle registre : 'lallemand_2007'

LIMITE ASSUMEE : eps_ph seule. Kotas p.38 separe explicitement exergie
physique E_ph et exergie chimique E_0, l'etat frontiere entre les deux etant
l'etat ambiant (T0, P0). Il precise p.63 que, pour les procedes physiques
sans echange de matiere avec l'ambiance, l'exergie chimique et le terme
(h0 - T0.s0) S'ELIMINENT du bilan -- ce module est donc exact pour tout
composant qui ne change ni la composition ni la nature du fluide (compression,
detente, echange, pompage, stockage). Des qu'il y a combustion, reformage,
electrolyse ou separation, il MANQUE un terme, et le module le dit : voir
ControlRegion.add_exergy_term(), seul point d'entree pour l'apporter, avec sa
source.
"""

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

# Etat ambiant standard de Kotas (p.267 et annexe A) : 25 degC, 1 atm.
DEFAULT_T0 = 298.15
DEFAULT_P0 = 101325.0


class DeadStateError(ValueError):
    """L'etat mort (T0, P0) n'est pas calculable pour ce fluide.

    Levee plutot que de retourner une exergie fausse : sans etat de
    reference, eps_ph n'a pas de valeur absolue definie.
    """


class Environment:
    """Ambiance de reference -- l'etat mort du calcul exergetique.

    Toutes les exergies d'une meme etude DOIVENT partager la meme instance :
    comparer deux exergies calculees sur deux ambiances differentes n'a aucun
    sens.

    Parameters
    ----------
    T0 : float
        Temperature ambiante (K). Defaut 298,15 K (Kotas).
    P0 : float
        Pression ambiante (Pa). Defaut 101 325 Pa.

    Notes
    -----
    Kotas eq. 2.12 : une DIFFERENCE d'exergie physique ne depend que de T0.
    P0 n'intervient que sur les valeurs absolues. Choisir T0 est donc la
    seule decision reellement structurante -- et elle l'est beaucoup : un
    meme groupe froid n'a pas le meme rendement exergetique en janvier et en
    aout.

    VALIDATION (test/Reference/test_vb135_exergy.py ; calculé / publié)
    -------------------------------------------------------------------
    Exergie physique d'un courant, états recalculés par CoolProp :

    - S. de Oliveira Jr, *Exergy*, Springer 2013, table 2.6, p. 46 (PDF 58) :
      huit états d'eau et de vapeur, T0 = 25 °C, 1 bar : 1396,26 / 1396,00 ;
      106,01 / 106,1 ; 1,24 / 1,24 ; 11,39 / 11,41 ; 668,56 / 668,5 ;
      53,04 / 53,06 ; 64,05 / 64,06 ; 29,37 / 29,36 kJ/kg (écart <= 0,2 %).
    - Sankaranarayanan et al., *Efficiency and Sustainability*, CRC 2010,
      table 9.6, p. 134 (PDF 159) : vapeur 500 °C 8600 kPa 1403,4 / 1402,8 ;
      vapeur humide x = 0,9378 149,1 / 149,5 kJ/kg.
      ÉCART DE L'OUVRAGE : points 3 et 4 imprimés 11,8 et 12,8, calculés 2,81
      et 11,67. La table 9.7 (p. 135) donne 2,78 au point 4 : lignes
      interverties, et 12,8 pour 2,8. Non repris.

    Exergie d'une chaleur (`exergy_of_heat`) :

    - Kotas 1995, § 5.4, p. 194 (PDF 109) : 93,03 kW à -1 °C, 7,18 / 7,18 kW.
    - Borel et Favrat, *Thermodynamique et énergétique*, PPUR 2011,
      tableau 14.8, p. 751 (PDF 758) : 222,04 kW à -20 °C, 35,08 / 35,08 kW.
    """

    def __init__(self, T0=DEFAULT_T0, P0=DEFAULT_P0):
        if T0 <= 0:
            raise ValueError(f"T0 doit etre une temperature absolue > 0 K "
                             f"(recu : {T0!r})")
        if P0 <= 0:
            raise ValueError(f"P0 doit etre > 0 Pa (recu : {P0!r})")
        self.T0 = float(T0)
        self.P0 = float(P0)
        self._ref_cache = {}

    @property
    def T0_degC(self):
        return self.T0 - 273.15

    def reference_state(self, fluid):
        """(h0, s0) du fluide a l'etat mort (T0, P0). Mis en cache."""
        key = repr(fluid)
        cached = self._ref_cache.get(key)
        if cached is not None:
            return cached
        try:
            h0 = ThermoPropsSI('H', 'T', self.T0, 'P', self.P0, fluid)
            s0 = ThermoPropsSI('S', 'T', self.T0, 'P', self.P0, fluid)
        except Exception as exc:
            raise DeadStateError(
                f"etat mort (T0={self.T0} K, P0={self.P0} Pa) incalculable "
                f"pour le fluide {fluid!r} : {exc}. Sans etat de reference, "
                f"l'exergie physique absolue n'est pas definie ; utiliser "
                f"une ambiance compatible ou raisonner en DIFFERENCE "
                f"d'exergie (qui ne depend que de T0, Kotas eq. 2.12)."
            ) from exc
        self._ref_cache[key] = (h0, s0)
        return h0, s0

    def __repr__(self):
        return f"Environment(T0={self.T0:.2f} K, P0={self.P0:.0f} Pa)"


def _default_env(env):
    return Environment() if env is None else env


def exergy_function(fluid, P, h, env=None):
    """Fonction exergie specifique beta = h - T0.s  (Kotas eq. 2.10), J/kg."""
    env = _default_env(env)
    s = ThermoPropsSI('S', 'P', P, 'H', h, fluid)
    return h - env.T0 * s


def specific_exergy(fluid, P, h, env=None):
    """Exergie physique specifique eps_ph (Kotas eq. 2.9), J/kg.

    eps_ph = (h - T0.s) - (h0 - T0.s0)

    Positive des que l'etat s'ecarte de l'ambiance, DANS LES DEUX SENS :
    un flux plus froid que l'ambiance a lui aussi une exergie positive, car
    on peut en tirer du travail. eps_ph ne s'annule qu'a l'etat mort.
    """
    env = _default_env(env)
    h0, s0 = env.reference_state(fluid)
    s = ThermoPropsSI('S', 'P', P, 'H', h, fluid)
    return (h - env.T0 * s) - (h0 - env.T0 * s0)


def exergy_components(fluid, P, h, env=None):
    """Decomposition (eps_dT, eps_dP) de l'exergie physique, J/kg.

    Kotas, note de bas de page p.109 : l'exergie physique se scinde en une
    composante THERMIQUE et une composante PRESSION, definies par l'etat
    intermediaire (T0, P) :

        eps_dP = eps_ph(T0, P)      nulle a P = P0, constante sur une isobare
        eps_dT = eps_ph - eps_dP    nulle sur l'isotherme T = T0

    La somme redonne eps_ph par construction. L'interet n'est pas numerique
    mais decisionnel : un flux dont l'exergie est surtout en eps_dP appelle
    une detente motrice, un flux surtout en eps_dT appelle une integration
    thermique. Confondre les deux, c'est proposer le mauvais equipement.
    """
    env = _default_env(env)
    h0, s0 = env.reference_state(fluid)

    # Etat intermediaire (T0, P) : meme pression, ramene a l'ambiance.
    h_iso = ThermoPropsSI('H', 'T', env.T0, 'P', P, fluid)
    s_iso = ThermoPropsSI('S', 'T', env.T0, 'P', P, fluid)
    eps_dP = (h_iso - env.T0 * s_iso) - (h0 - env.T0 * s0)

    s = ThermoPropsSI('S', 'P', P, 'H', h, fluid)
    eps_ph = (h - env.T0 * s) - (h0 - env.T0 * s0)
    return eps_ph - eps_dP, eps_dP


def stream_exergy(port, env=None):
    """Flux d'exergie physique d'un FluidPort (Kotas eq. 3.10/3.11), W.

    E = F . eps_ph   avec F le debit massique (kg/s).
    """
    env = _default_env(env)
    if port.F is None:
        raise ValueError(
            "debit massique absent du port : le flux d'exergie n'est pas "
            "calculable. Lancer le calcul du composant amont d'abord.")
    if port.P is None or port.h is None:
        raise ValueError(
            "pression ou enthalpie absente du port : etat thermodynamique "
            "incomplet.")
    return port.F * specific_exergy(port.fluid, port.P, port.h, env)


def carnot_factor(T, env=None):
    """Facteur de Carnot (T - T0)/T  --  sans dimension.

    NEGATIF pour T < T0. C'est voulu : voir exergy_of_heat().
    """
    env = _default_env(env)
    if T <= 0:
        raise ValueError(f"T doit etre une temperature absolue > 0 K "
                         f"(recu : {T!r})")
    return (T - env.T0) / T


def exergy_of_heat(Q_dot, T, env=None):
    """Exergie d'un transfert thermique (Kotas eq. 3.12), W.

    E_Q = Q . (T - T0) / T

    Parameters
    ----------
    Q_dot : float
        Puissance thermique, SIGNEE : > 0 = chaleur ENTRANT dans le systeme.
    T : float or None
        Temperature (K) de la source ou du puits qui echange la chaleur.
        `None` signifie "echange avec l'ambiance elle-meme" : l'exergie
        transferee est alors nulle par definition, quelle que soit Q. C'est
        le cas des pertes thermiques vers l'air ambiant -- elles ne detruisent
        pas d'exergie en tant que telles, elles en evacuent zero, et toute
        l'exergie qu'elles emportaient a deja ete detruite en amont.

    Notes
    -----
    Trois regimes, un seul signe de formule :
      T > T0 et Q > 0 : chaleur chaude recue -> exergie ENTRE  (E_Q > 0)
      T > T0 et Q < 0 : chaleur chaude cedee -> exergie SORT   (E_Q < 0)
      T < T0 et Q > 0 : chaleur recue d'un milieu froid        (E_Q < 0)
          -> le systeme FOURNIT de l'exergie au milieu froid. C'est
             exactement l'evaporateur de Kotas fig. 3.16, dont la sortie
             utile vaut Q.(T0 - T)/T.
    """
    env = _default_env(env)
    if T is None:
        return 0.0
    return Q_dot * carnot_factor(T, env)


def irreversibility_gouy_stodola(S_gen_dot, env=None):
    """Theoreme de Gouy-Stodola : I = T0 . S_gen  (Kotas ch.3), W.

    Voie INDEPENDANTE du bilan d'exergie pour obtenir la meme irreversibilite.
    ControlRegion s'en sert comme controle croise : deux chemins de calcul
    qui divergent revelent une donnee incoherente, pas un choix de modele.
    """
    env = _default_env(env)
    return env.T0 * S_gen_dot
