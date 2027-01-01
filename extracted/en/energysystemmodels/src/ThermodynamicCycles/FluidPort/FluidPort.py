import functools

from CoolProp.CoolProp import PropsSI
import CoolProp.CoolProp as CP
import numpy as np
import pandas as pd

from ThermodynamicCycles.FluidPort import food_properties as _food
from ThermodynamicCycles.FluidPort import oil_properties as _oil
from ThermodynamicCycles.FluidPort import peng_robinson as _pr


DEBUG_FLUIDPORT = False


def _mixture_payload_from_fluid(fluid):
    """Normalise un payload pour le backend 'mixture' (EOS Peng-Robinson).
    Reconnu uniquement si backend == 'mixture'. composition = fractions MOLAIRES."""
    if isinstance(fluid, dict) and fluid.get('backend') == 'mixture':
        return {
            'fluid': fluid.get('fluid', 'mixture'),
            'backend': 'mixture',
            'composition': dict(fluid.get('composition') or {}),
            'phase': fluid.get('phase', 'auto'),
            'eos': fluid.get('eos', 'internal'),
        }
    return None


#: Backends CoolProp admis pour les melanges (option ``eos`` de set_mixture).
COOLPROP_MIXTURE_EOS = ('coolprop:HEOS', 'coolprop:PR', 'coolprop:SRK')


def _coolprop_mixture(Pro, p, t, h, comp, eos):
    """Melange reel delegue a CoolProp ``AbstractState`` (item 24, consigne
    « CoolProp d'abord ») : HEOS (GERG/Kunz-Wagner), PR ou SRK de CoolProp,
    parametres d'interaction de la bibliotheque CoolProp. Entrees (P, T) ou
    (P, h). Reference d'enthalpie = celle de CoolProp (differente du noyau
    interne : un port garde un seul ``eos`` de bout en bout).

    ÉCART MESURÉ (test_melange_coolprop_eos.py) : CH4/C3H8 60/40, 50 bar,
    300 K -- HEOS 85,79 kg/m3 ; noyau PR interne -0,4 % ; PR de CoolProp
    +3,8 %. Aucun des deux PR n'est corrigé ; HEOS est la référence."""
    import CoolProp.CoolProp as CP
    if eos not in COOLPROP_MIXTURE_EOS:
        raise ValueError("eos %r inconnu ; admis : 'internal', %s" % (eos, ', '.join(COOLPROP_MIXTURE_EOS)))
    names, x = list(comp), [float(v) for v in comp.values()]
    tot = sum(x)
    if tot <= 0:
        raise ValueError('composition vide')
    AS = CP.AbstractState(eos.split(':', 1)[1], '&'.join(names))
    AS.set_mole_fractions([v / tot for v in x])
    try:
        if t is not None:
            AS.update(CP.PT_INPUTS, p, t)
        else:
            AS.update(CP.HmassP_INPUTS, h, p)
    except ValueError as e:
        raise ValueError('CoolProp %s : etat non calculable (%s, P=%g Pa) : %s'
                         % (eos, 'T=%g K' % t if t is not None else 'h=%g J/kg' % h, p, e))
    table = {'H': AS.hmass(), 'T': AS.T(), 'C': AS.cpmass(), 'D': AS.rhomass(),
             'S': AS.smass(), 'P': p}
    out = 'C' if str(Pro).upper() == 'CPMASS' else str(Pro).upper()
    if out not in table:
        raise ValueError(f'Unsupported mixture output property: {Pro}')
    return table[out]


def PropsMixtureSI(Pro, I1, ValI1, I2, ValI2, fluid):
    """API type CoolProp.PropsSI pour un MELANGE reel (EOS Peng-Robinson).

    composition = fractions MOLAIRES. Inputs : (P,T),(T,P),(P,H),(H,P). Units SI.
    Outputs : H, T, C(cp), D(rho), S, P. Enthalpie = gaz parfait (ref 298.15 K,
    Cp0 CoolProp) + residuel PR ; densite = PR."""
    payload = _mixture_payload_from_fluid(fluid)
    if not payload:
        raise ValueError('Mixture payload is required')
    comp = payload['composition']
    phase = payload.get('phase', 'auto')

    ka, kb = str(I1).upper(), str(I2).upper()
    p = ValI1 if ka == 'P' else (ValI2 if kb == 'P' else 101325.0)
    t = ValI1 if ka == 'T' else (ValI2 if kb == 'T' else None)
    h = ValI1 if ka == 'H' else (ValI2 if kb == 'H' else None)
    eos = payload.get('eos', 'internal') or 'internal'
    if eos != 'internal':
        if t is None and h is None:
            raise ValueError(f'Unsupported mixture input pair: ({I1}, {I2}).')
        return _coolprop_mixture(Pro, p, t, h, comp, eos)

    if t is None and h is not None:
        t = _pr.temperature_from_mass_enthalpy(p, h, comp, phase)
    if t is None:
        raise ValueError(f'Unsupported mixture input pair: ({I1}, {I2}).')

    st = _pr.mixture_state(p, t, comp, phase)
    out = str(Pro).upper()
    if out == 'CPMASS':
        out = 'C'
    table = {'H': st['h'], 'T': t, 'C': st['cp'], 'D': st['rho'], 'S': st['s'], 'P': p}
    if out in table:
        return table[out]
    raise ValueError(f'Unsupported mixture output property: {Pro}')


def _solution_payload_from_fluid(fluid):
    """Normalise un payload pour le backend 'solution' (aliment / solution aqueuse,
    modele Choi-Okos). Reconnu uniquement si backend == 'solution'."""
    if isinstance(fluid, dict) and fluid.get('backend') == 'solution':
        return {
            'fluid': fluid.get('fluid', 'solution'),
            'backend': 'solution',
            'composition': dict(fluid.get('composition') or {}),
        }
    return None


def PropsSolutionSI(Pro, I1, ValI1, I2, ValI2, fluid):
    """API type CoolProp.PropsSI pour une SOLUTION / un aliment (modele Choi-Okos).

    Les proprietes d'un liquide alimentaire sont fonction de la seule temperature
    (incompressible) et de la composition massique {water, protein, fat,
    carbohydrate, fiber, ash}. Inputs : (P,T),(T,P),(P,H),(H,P). Units SI.
    Outputs : H, T, C(cp), D(rho), L(k), S, P.
    """
    payload = _solution_payload_from_fluid(fluid)
    if not payload:
        raise ValueError('Solution payload is required')
    comp = payload['composition']

    ka, kb = str(I1).upper(), str(I2).upper()
    p = ValI1 if ka == 'P' else (ValI2 if kb == 'P' else 101325.0)
    t = ValI1 if ka == 'T' else (ValI2 if kb == 'T' else None)     # K
    h = ValI1 if ka == 'H' else (ValI2 if kb == 'H' else None)     # J/kg

    if t is None and h is not None:
        t = _food.temperature_from_enthalpy(h, comp) + 273.15
    if t is None:
        raise ValueError(f'Unsupported solution input pair: ({I1}, {I2}).')
    t_c = t - 273.15
    if h is None:
        h = _food.enthalpy(t_c, comp)

    out = str(Pro).upper()
    if out == 'CPMASS':
        out = 'C'
    if out == 'H':
        return h
    if out == 'T':
        return t
    if out == 'C':
        return _food.specific_heat(t_c, comp)
    if out == 'D':
        return _food.density(t_c, comp)
    if out == 'L':
        return _food.thermal_conductivity(t_c, comp)
    if out == 'S':
        cp = _food.specific_heat(t_c, comp)
        return cp * np.log(max(t, 1.0) / 273.15)          # reference S=0 a 0 degC
    if out == 'P':
        return p
    raise ValueError(f'Unsupported solution output property: {Pro}')


def _humid_payload_from_fluid(fluid):
    """Normalise un payload fluide pour le backend humid_gas_mixture."""
    if isinstance(fluid, dict):
        if 'composition' in fluid:
            return {
                'fluid': fluid.get('fluid', 'humid_gas_mixture'),
                'backend': fluid.get('backend', 'humid_gas_mixture'),
                'composition': dict(fluid.get('composition') or {}),
            }
        # Rétrocompat : dict nu = composition directe.
        return {
            'fluid': 'humid_gas_mixture',
            'backend': 'humid_gas_mixture',
            'composition': dict(fluid),
        }
    return None


# --------------------------------------------------------------------------- #
# Mélange gazeux humide (fumées de combustion) — modèle INTERNE, pas CoolProp.
#
# Les cinq espèces ci-dessous sont celles d'une fumée de combustion complète.
# Tables tenues à un seul endroit : elles étaient dupliquées entre
# `_humid_mix_constants` et les deux méthodes statiques de `FluidPort`.
#
# ÉCART CONNU, ÉCRIT PLUTÔT QUE MASQUÉ (invariant n°4) : ces cp, lambda et mu
# sont des valeurs moyennes CONSTANTES, sans citation au registre des sources
# (invariant n°1 non satisfait ici) et sans dépendance à la température. Elles
# conviennent à un bilan de fumées entre 100 et 300 °C, pas à un calcul fin.
# --------------------------------------------------------------------------- #

HUMID_GAS_SPECIES = ('CO2', 'H2O', 'N2', 'O2', 'Ar')

_HUMID_GAS_M = {'CO2': 44.01, 'H2O': 18.015, 'N2': 28.013, 'O2': 32.0, 'Ar': 39.948}
_HUMID_GAS_CP = {'CO2': 900.0, 'H2O': 1860.0, 'N2': 1040.0, 'O2': 920.0, 'Ar': 520.0}
_HUMID_GAS_LAMBDA = {'CO2': 0.017, 'H2O': 0.025, 'N2': 0.026, 'O2': 0.026, 'Ar': 0.017}
_HUMID_GAS_MU = {'CO2': 1.47e-5, 'H2O': 1.00e-5, 'N2': 1.76e-5, 'O2': 2.07e-5, 'Ar': 2.23e-5}


class UnknownHumidGasSpeciesError(KeyError):
    """Une espèce du mélange humide n'est pas dans la table des cinq connues.

    Sous-classe de KeyError pour rester rattrapable, mais nomme la cause. Le cas
    qui l'a motivée : une composition contenant 10 % de CO était acceptée en
    silence, l'espèce inconnue recevant des propriétés INVENTÉES (M = 28 g/mol,
    cp = 1000 J/kg·K, lambda = 0,02, mu = 1,7e-5). Un gaz pauvre ou un syngas
    était donc calculé comme de l'azote humide sans que rien ne le signale —
    exactement l'approximation silencieuse que l'invariant n°2 interdit.

    Pour transporter une espèce que ce modèle ne connaît pas, utiliser
    `FluidPort.set_composition(...)` : la composition y voyage comme DONNÉE,
    sans modèle de propriétés, ce qui est honnête plutôt que faux.
    """


def _valider_especes_humides(composition):
    """Refuse toute espèce hors table plutôt que lui inventer des propriétés."""
    inconnues = [sp for sp in (composition or {}) if sp not in _HUMID_GAS_M]
    if inconnues:
        raise UnknownHumidGasSpeciesError(
            "Espèce(s) inconnue(s) du modèle de gaz humide : "
            f"{', '.join(sorted(inconnues))}. "
            f"Espèces admises : {', '.join(HUMID_GAS_SPECIES)}. "
            "Pour transporter une espèce sans modèle de propriétés, utiliser "
            "FluidPort.set_composition(composition, basis='mole'|'mass')."
        )


def _humid_mix_constants(composition):
    _valider_especes_humides(composition)

    total = sum(composition.values())
    if total <= 0:
        raise ValueError('Humid gas composition is empty or invalid')

    comp = {sp: v / total for sp, v in composition.items()}
    m_mix = sum(comp[sp] * _HUMID_GAS_M[sp] for sp in comp)
    if m_mix <= 0:
        raise ValueError('Humid gas molar mass is invalid')

    cp = 0.0
    lam = 0.0
    mu = 0.0
    for sp, x_vol in comp.items():
        w_i = x_vol * _HUMID_GAS_M[sp] / m_mix
        cp += w_i * _HUMID_GAS_CP[sp]
        lam += w_i * _HUMID_GAS_LAMBDA[sp]
        mu += w_i * _HUMID_GAS_MU[sp]

    rho_nm3 = m_mix / 22.414
    r_mass = 8.314510 / (m_mix / 1000.0)
    return comp, m_mix, cp, lam, mu, rho_nm3, r_mass


def PropsHumidGasSI(Pro, I1, ValI1, I2, ValI2, fluid):
    """API type CoolProp.PropsSI pour un mélange gazeux humide.

    Inputs supportés : (P,T), (T,P), (P,H), (H,P)
    Units : SI (Pa, K, J/kg)
    Outputs supportés : H, T, D, C, S, L, V, P
    """
    payload = _humid_payload_from_fluid(fluid)
    if not payload:
        raise ValueError('Humid gas payload is required')

    comp, _, cp, lam, mu, _, r_mass = _humid_mix_constants(payload['composition'])
    t_ref = 298.15
    p_ref = 101325.0

    key_a = str(I1).upper()
    key_b = str(I2).upper()

    p = None
    t = None
    h = None

    if key_a == 'P':
        p = ValI1
    elif key_b == 'P':
        p = ValI2

    if key_a == 'T':
        t = ValI1
    elif key_b == 'T':
        t = ValI2

    if key_a == 'H':
        h = ValI1
    elif key_b == 'H':
        h = ValI2

    if p is None:
        p = p_ref

    if t is None and h is not None:
        t = t_ref + (h / cp)
    if h is None and t is not None:
        h = cp * (t - t_ref)

    if t is None or h is None:
        raise ValueError(
            f'Unsupported humid-gas input pair: ({I1}, {I2}). Use (P,T), (T,P), (P,H), or (H,P).'
        )

    rho = (p / (r_mass * t)) if (r_mass > 0 and t > 0) else None
    s = cp * np.log(max(t, 1.0) / t_ref) - r_mass * np.log(max(p, 1.0) / p_ref)

    out = str(Pro).upper()
    if out == 'CPMASS':
        out = 'C'
    if out == 'H':
        return h
    if out == 'T':
        return t
    if out == 'D':
        return rho
    if out == 'C':
        return cp
    if out == 'S':
        return s
    if out == 'L':
        return lam
    if out == 'V':
        return mu
    if out == 'P':
        return p

    raise ValueError(f'Unsupported humid-gas output property: {Pro}')


def ThermoPropsSI(Pro, I1, ValI1, I2, ValI2, fluid):
    """Routeur unique type PropsSI : CoolProp (fluide pur), mélange humide, ou solution (Choi-Okos)."""
    mix = _mixture_payload_from_fluid(fluid)
    if mix:
        return PropsMixtureSI(Pro, I1, ValI1, I2, ValI2, mix)
    sol = _solution_payload_from_fluid(fluid)
    if sol:
        return PropsSolutionSI(Pro, I1, ValI1, I2, ValI2, sol)
    payload = _humid_payload_from_fluid(fluid)
    if payload and payload.get('backend') == 'humid_gas_mixture':
        return PropsHumidGasSI(Pro, I1, ValI1, I2, ValI2, payload)
    if isinstance(fluid, str) and fluid.startswith(_oil.OIL_PREFIX):
        # Huile minerale de graissage (22/12/2026) : nom 'Oil_...' seulement,
        # aucun fluide CoolProp ne porte ce prefixe (oil_properties.py).
        return _oil.PropsOilSI(Pro, I1, ValI1, I2, ValI2, fluid)
    if fluid == 'composition':
        # Le port porte une composition comme DONNEE, sans modele de proprietes
        # attache (`FluidPort.set_composition`). CoolProp remontait ici une
        # erreur illisible -- << Initialize failed for backend "?", fluid:
        # "composition" >> -- qui ne disait ni d'ou venait le courant ni quoi
        # faire. Le refus nomme desormais la propriete demandee et l'appareil
        # a utiliser.
        raise ValueError(
            "propriete %r demandee sur un courant qui ne porte qu'une "
            'COMPOSITION : aucune equation d etat n est attachee a ces especes. '
            'Utiliser un appareil multi-constituants (par ex. '
            '`FlashTank.MulticomponentFlash` au lieu de `FlashTank`), ou '
            'attacher un modele de proprietes au port.' % Pro)
    if I1 is None:
        return PropsSI(Pro, fluid)
    if PROPS_CACHE_ENABLED:
        try:
            return _props_si_cached(Pro, I1, ValI1, I2, ValI2, fluid)
        except TypeError as exc:
            # Entrée non hachable (tableau numpy, liste) : PropsSI vectorise,
            # le cache ne s'applique pas. Toute autre TypeError vient de
            # CoolProp lui-même et doit remonter telle quelle.
            if 'unhashable' not in str(exc):
                raise
    return PropsSI(Pro, I1, ValI1, I2, ValI2, fluid)


# --------------------------------------------------------------------------- #
# Cache des appels CoolProp (piège « FluidPort.P.setter » de CLAUDE.md).
#
# Chaque écriture de pression relançait six PropsSI (T, S, D, C, L, V) : 1,33 ms
# sur 1,48 ms par écriture, mesuré. Sur les suites ThermodynamicCycles et
# PyqtSimulator (09/11/2026), 79 % des 304 500 appels répétaient EXACTEMENT un
# état déjà calculé.
#
# Le cache est EXACT, pas une approximation : PropsSI est une fonction pure de
# ses arguments (aucun `set_reference_state` ni `set_config` dans le dépôt), la
# clé est le tuple complet des arguments, et la valeur rendue est celle de
# PropsSI, bit pour bit. Une exception n'est jamais mise en cache : elle est
# relevée à chaque appel, comme avant.
#
# La voie « un seul flash AbstractState, six sorties » a été ÉCARTÉE après
# mesure : sur 553 états, elle échouait dans 532 cas où PropsSI réussit, et
# refusait le diphasique — ce n'est pas le même calcul.
#
# `functools.lru_cache` est sûr entre threads. Qui modifierait l'état global de
# CoolProp (état de référence, configuration) doit appeler `clear_props_cache()`.
# --------------------------------------------------------------------------- #

PROPS_CACHE_ENABLED = True
PROPS_CACHE_SIZE = 65536


@functools.lru_cache(maxsize=PROPS_CACHE_SIZE)
def _props_si_cached(Pro, I1, ValI1, I2, ValI2, fluid):
    return PropsSI(Pro, I1, ValI1, I2, ValI2, fluid)


def clear_props_cache():
    """Vide le cache des appels CoolProp (après un changement de l'état global
    de CoolProp, ou pour mesurer un temps de calcul à froid)."""
    _props_si_cached.cache_clear()


def props_cache_info():
    """Statistiques du cache : succès, échecs, taille (`functools` CacheInfo)."""
    return _props_si_cached.cache_info()


#: MELANGES CoolProp (« HEOS::A[x]&B[y] ») : un seul flash P-h par ecriture de
#: port au lieu de six (02/12/2026). PropsSI refait le flash pour CHAQUE
#: propriete : 6 x 0,22 s pour un air humide (FluidPort.humid_air) ; un
#: AbstractState mis a jour une fois rend les six valeurs IDENTIQUES (ecart
#: nul mesure, test_fluidport_melange_un_flash.py) en 0,21 s. Reserve aux
#: melanges : pour les corps purs la voie AbstractState avait ete ecartee
#: (echecs, CLAUDE.md « FluidPort.P.setter »). Tout echec -> None, et le
#: calcul historique propriete par propriete reprend.
_MIXTURE_STATES = {}


def _mixture_props_one_flash(fluid, P, h):
    s = str(fluid) if isinstance(fluid, str) else ''
    if '&' not in s or '::' not in s or '[' not in s:
        return None
    try:
        return _mixture_props_cached(s, float(P), float(h))
    except Exception:
        return None


@functools.lru_cache(maxsize=4096)
def _mixture_props_cached(s, P, h):
    """Cache EXACT (cle = chaine du melange, P, h ; 03/12/2026) : un port
    recopie par Fluid_connect, ou un etat repasse au pas suivant, ne refait
    pas le flash (0,2 a 0,35 s). Exceptions jamais mises en cache (lru_cache
    ne garde que les retours)."""
    backend, rest = s.split('::', 1)
    names, fractions = [], []
    for part in rest.split('&'):
        nom, val = part.split('[')
        names.append(nom)
        fractions.append(float(val.rstrip(']')))
    key = (backend, tuple(names))
    state = _MIXTURE_STATES.get(key)
    if state is None:
        state = CP.AbstractState(backend, '&'.join(names))
        _MIXTURE_STATES[key] = state
    state.set_mole_fractions(fractions)
    try:
        state.update(CP.HmassP_INPUTS, h, P)
        T = state.T()
        # CONTROLE DE PHASE (03/12/2026) : sur un melange DIPHASIQUE, le flash
        # P-h de l'AbstractState peut « reussir » avec un etat METASTABLE
        # monophasique (air humide a 8,09 bar : 312,29 K au lieu de 313,15 K,
        # sans erreur). h est recalculee par PropsSI en P-T (analyse de
        # stabilite) a la T trouvee ; tout ecart -> repli par encadrement.
        if abs(PropsSI('H', 'P', P, 'T', T, s) - h) > 1e-7 * max(abs(h), 1.0):
            raise ValueError("flash P-h metastable")
        return (T, state.smass(), state.rhomass(), _ou_none(state.cpmass),
                _ou_none(state.conductivity), _ou_none(state.viscosity))
    except ValueError:
        # Flash P-h en echec (« HSU_P_flash ... misclassifying the phase ») ou
        # metastable : T cherchee par ENCADREMENT de h(P, T) = h avec PropsSI
        # en P-T (h croissante en T a P fixee, chaleur latente comprise), puis
        # proprietes a (P, T). Toujours CoolProp, aucune equation recodee.
        return _props_par_pt(s, P, h)


def _ou_none(lecture):
    """Propriete non definie a cet etat (ex. transport d'un melange
    diphasique) : None, jamais une valeur inventee."""
    try:
        return lecture()
    except ValueError:
        return None


def _transport_ou_none(Pro, P, h, fluid):
    """Conductivite ('L') ou viscosite ('V') d'un corps pur ; None si CoolProp
    n'a PAS DE MODELE de cette grandeur pour ce fluide (R1233zd(E), R1336mzz(Z),
    siloxanes, CO, H2S... : 73 fluides sur 136, VB66). Le port refusait alors
    tout l'etat, meme pour un cycle qui ne lit ni l'une ni l'autre.
    None aussi quand le modele existe mais n'aboutit pas (etats correspondants
    du R141b, R142b, R124, R218, RC318 : VB132) ; T et rho sont deja resolus
    a cet endroit, c'est donc bien la seule propriete de transport qui manque.
    Toute autre erreur (etat hors domaine, fluide inconnu) remonte."""
    try:
        return ThermoPropsSI(Pro, 'P', P, 'H', h, fluid)
    except ValueError as exc:
        if not any(m in str(exc) for m in (
                'model is not available for this fluid',
                'Conformal state solver failed', 'Not able to get a solution')):
            raise
        return None


def _props_par_pt(s, P, h, T_bas=200.0, T_haut=1500.0):
    from scipy.optimize import brentq
    T = brentq(lambda T: PropsSI('H', 'P', P, 'T', T, s) - h, T_bas, T_haut,
               xtol=1e-9, rtol=1e-14, maxiter=200)

    def lire(cle):
        try:
            return PropsSI(cle, 'P', P, 'T', T, s)
        except ValueError:
            return None
    return (T, lire('S'), lire('D'), lire('C'), lire('L'), lire('V'))

class FluidPort:
    """Etat d'un courant (F, P, h -> T, rho, s, cp...) ; proprietes deleguees
    a CoolProp (invariant n. 6), ou aux backends melange / solution / gaz humide.

    VALIDATION (09/12/2026, VA80) : Wagner & Pruss, J. Phys. Chem. Ref. Data
    31 (2002), IAPWS-95, Table 13.2 p. 495-497 (relue), eau monophasique ;
    P et h publies en entree, T, rho, s et cp calcules :
        0,05 MPa : 300 K, 320 K (liquide), 800 K, 1000 K (vapeur) ;
        0,1 MPa : 500 K (vapeur).
    Ecarts max : T 1,3 mK, rho 2e-5 rel., s 5e-5 kJ/(kg K), cp 2,1e-5 rel.
    (precision des valeurs imprimees). Ecart d'usage : SUR la frontiere de
    saturation (Table 13.1), une pression publiee arrondie place l'etat dans
    le domaine diphasique : rho du liquide sature a 320 K vaut 988,31 pour
    989,387 (titre infime, volume de la vapeur 14 m3/kg).
    Test : test/ThermodynamicCycles/test_fluidport_iapws95_table_13_2.py.
    """
    def __init__(self, fluid='ammonia', P=None, h=None, F=None, T=None, S=None):
        self._F = F
        self._P = P
        self.h = h
        self.fluid = fluid
        self.T = T
        self.S = S
        self.thermo_backend = 'coolprop'
        self.composition = None
        #: Base de la composition : 'mole' ou 'mass'. EXPLICITE et jamais devinee.
        #: Un melange gazeux se donne en mol%, un liquide en wt% (Seader,
        #: *Separation Process Principles*, 3e ed., 2011, section 1.7.2, p.24) :
        #: melanger deux courants sans savoir sur quelle base ils sont exprimes
        #: donnerait un resultat faux sans le dire. Elle voyage avec la
        #: composition a travers `Fluid_connect`.
        self.composition_basis = None
        self.F_Nm3h = None
        self.rho_Nm3 = None
        self.T_condensation = None
        self.rho = None
        self.cp = None
        self.lamda = None
        self.mu = None
        self.callback = None
        # Pour la gestion des nœuds hydrauliques
        self.connected_inlets = []  # Liste des inlets connectés à ce port (pour outlets)
        self.connected_outlets = []  # Liste des outlets connectés à ce port (pour inlets)
        self.node_id = None  # ID du nœud hydraulique si applicable
        self.calculate_properties()

    @property
    def F(self):
        """Getter pour le débit massique."""
        return self._F
    
    def _fire_callback(self):
        """Declenche le callback du port. Si un ordonnanceur de propagation est
        actif, le composant est mis en file (differe/iteratif) ; sinon, appel
        SYNCHRONE historique (retro-compat, zero regression)."""
        cb = self.callback
        if cb is None:
            return
        try:
            from ThermodynamicCycles.FluidPort.propagation import get_active_scheduler
            sched = get_active_scheduler()
        except Exception:
            sched = None
        if sched is not None:
            sched.mark_dirty(cb)
        else:
            cb()

    @F.setter
    def F(self, value):
        """Setter pour le débit massique avec détection de changement."""
        if self._F != value:  # Vérifie si la valeur a changé
            self._F = value
            if DEBUG_FLUIDPORT:
                print(f"FluidPort.F a changé : {value} kg/s")
            self._fire_callback()

    @property
    def P(self):
        """Getter pour la pression."""
        return self._P

    @P.setter
    def P(self, value):
        """Setter pour la pression avec détection de changement."""
        if self._P != value:  # Vérifie si la valeur a changé
            old_value = self._P
            self._P = value
            # Trace de mise au point, comme le setter de F juste au-dessus :
            # inconditionnelle, elle noyait la sortie standard (des centaines de
            # lignes par resolution nodale, ou chaque element ecrit sa sortie).
            if DEBUG_FLUIDPORT:
                print(
                    "[FLUIDPORT-P] fluid=%s node_id=%s old=%r new=%r"
                    % (self.fluid, self.node_id, old_value, value)
                )
            self.calculate_properties()  # Recalcule les propriétés du fluide
            self._fire_callback()  # differe si ordonnanceur actif, sinon synchrone

    # ------------------------------------------------------------------ #
    # `df` : instantané construit à la PREMIÈRE LECTURE, pas à chaque calcul.
    # Construire un DataFrame coûtait 0,12 ms à chaque écriture de P, pour un
    # tableau que presque personne ne lit. Les VALEURS restent celles du
    # moment du calcul (liste relevée dans `calculate_properties`) : une
    # écriture ultérieure de F, qui ne recalcule rien, ne s'y reflète pas —
    # exactement comme avant.
    # ------------------------------------------------------------------ #
    def _snapshot_df(self, data, index):
        self._df_data = (data, index)
        self._df = None

    @property
    def df(self):
        if getattr(self, '_df', None) is None and getattr(self, '_df_data', None) is not None:
            data, index = self._df_data
            self._df = pd.DataFrame(data, index=index)
        return getattr(self, '_df', None)

    @df.setter
    def df(self, value):
        self._df = value
        self._df_data = None

    def propriete(self, Pro, I1, ValI1, I2, ValI2):
        result = ThermoPropsSI(Pro, I1, ValI1, I2, ValI2, self.fluid)
        return result

    def set_humid_gas_mixture(self, composition, P=None, T=None, h=None, F=None, F_Nm3h=None):
        """Active le mode mélange humide sans impacter le mode CoolProp historique.

        Les espèces admises sont les cinq d'une fumée de combustion complète :
        `CO2`, `H2O`, `N2`, `O2`, `Ar`. Toute autre lève
        `UnknownHumidGasSpeciesError` — **à la pose de la composition**, et non
        plus tard au détour d'un calcul, pour que l'erreur soit attribuable.
        La composition est normalisée : on peut la donner en % ou en fractions.
        """
        # Valider AVANT de toucher l'état du port : un port à moitié configuré
        # avec une composition refusée serait plus difficile à diagnostiquer.
        _valider_especes_humides(composition)
        self.thermo_backend = 'humid_gas_mixture'
        self.fluid = 'humid_gas_mixture'
        self.composition = dict(composition or {})
        if P is not None:
            self._P = P
        if T is not None:
            self.T = T
        if h is not None:
            self.h = h
        if F is not None:
            self._F = F
        if F_Nm3h is not None:
            self.F_Nm3h = F_Nm3h
        self.calculate_properties()

    def set_composition(self, composition, basis='mass', P=None, h=None, F=None):
        """Porte une COMPOSITION comme DONNEE, sans modele de proprietes.

        C'est le mode des bilans matiere : un schema multi-constituants doit
        pouvoir transporter et melanger des especes qu'aucune equation d'etat
        detenue ne connait. `basis` vaut 'mass' (wt%) ou 'mole' (mol%) -- il est
        EXPLICITE parce qu'un melange gazeux se donne en mol% et un liquide en
        wt% (Seader, *Separation Process Principles*, 3e ed., 2011, 1.7.2, p.24).
        Les proprietes (rho, cp, T...) restent a None : elles ne sont pas
        connues, et un port ne doit pas pretendre le contraire.
        """
        if basis not in ('mass', 'mole'):
            raise ValueError("basis doit valoir 'mass' ou 'mole', pas %r" % basis)
        self.thermo_backend = 'composition'
        self.fluid = 'composition'
        self.composition = dict(composition or {})
        self.composition_basis = basis
        if P is not None:
            self._P = P
        if h is not None:
            self.h = h
        if F is not None:
            self._F = F
        return self

    def set_mixture(self, composition_mole, P=None, T=None, h=None, F=None, phase='auto',
                    eos='internal'):
        """Active le mode MELANGE reel (EOS Peng-Robinson). `composition_mole` =
        fractions MOLAIRES {espece: y} (especes de peng_robinson.COMPONENTS).
        La composition voyage sur le port ; proprietes reelles (densite, cp, h).

        ``eos`` (2026-12-02, item 24) : 'internal' (defaut, noyau PR du depot,
        inchange) ou 'coolprop:HEOS' / 'coolprop:PR' / 'coolprop:SRK' (CoolProp
        AbstractState, noms d'especes CoolProp : H2S, butane, hexane... que le
        noyau ne connait pas). Voyage avec la composition (Fluid_connect)."""
        if eos != 'internal' and eos not in COOLPROP_MIXTURE_EOS:
            raise ValueError("eos %r inconnu ; admis : 'internal', %s"
                             % (eos, ', '.join(COOLPROP_MIXTURE_EOS)))
        self._mix_eos = eos
        self.thermo_backend = 'mixture'
        self.composition_basis = 'mole'
        self.fluid = 'mixture'
        self.composition = dict(composition_mole or {})
        self._mix_phase = phase
        if P is not None:
            self._P = P
        if T is not None:
            self.T = T
        if h is not None:
            self.h = h
        if F is not None:
            self._F = F
        self.calculate_properties()

    def _calculate_mixture_properties(self):
        if not self.composition:
            return
        if self.P is None:
            self._P = 101325.0
        if self.T is None and self.h is None:
            return
        payload = {'backend': 'mixture', 'composition': self.composition,
                   'phase': getattr(self, '_mix_phase', 'auto'),
                   'eos': getattr(self, '_mix_eos', 'internal')}
        if self.T is None and self.h is not None:
            self.T = PropsMixtureSI('T', 'P', self.P, 'H', self.h, payload)
        if self.h is None and self.T is not None:
            self.h = PropsMixtureSI('H', 'P', self.P, 'T', self.T, payload)
        self.cp = PropsMixtureSI('C', 'P', self.P, 'T', self.T, payload)
        self.rho = PropsMixtureSI('D', 'P', self.P, 'T', self.T, payload)
        self.S = PropsMixtureSI('S', 'P', self.P, 'T', self.T, payload)

    def set_solution(self, composition, P=None, T=None, h=None, F=None):
        """Active le mode SOLUTION / aliment (Choi-Okos) sans impacter les modes
        historiques. `composition` = fractions massiques {water, protein, fat,
        carbohydrate, fiber, ash}. La matiere seche (solute) voyage ainsi SUR le port."""
        self.thermo_backend = 'solution'
        self.composition_basis = 'mass'
        self.fluid = 'solution'
        self.composition = dict(composition or {})
        if P is not None:
            self._P = P
        if T is not None:
            self.T = T
        if h is not None:
            self.h = h
        if F is not None:
            self._F = F
        self.calculate_properties()

    @property
    def x_dry_matter(self):
        """Fraction massique de matiere seche (mode solution) ; None sinon."""
        if self.thermo_backend == 'solution' and self.composition:
            return _food.dry_matter_fraction(self.composition)
        return None

    def _calculate_solution_properties(self):
        if not self.composition:
            return
        if self.P is None:
            self._P = 101325.0
        if self.T is None and self.h is None:
            return
        payload = {'backend': 'solution', 'composition': self.composition}
        if self.T is None and self.h is not None:
            self.T = PropsSolutionSI('T', 'P', self.P, 'H', self.h, payload)
        if self.h is None and self.T is not None:
            self.h = PropsSolutionSI('H', 'P', self.P, 'T', self.T, payload)
        self.cp = PropsSolutionSI('C', 'P', self.P, 'T', self.T, payload)
        self.rho = PropsSolutionSI('D', 'P', self.P, 'T', self.T, payload)
        self.lamda = PropsSolutionSI('L', 'P', self.P, 'T', self.T, payload)
        self.S = PropsSolutionSI('S', 'P', self.P, 'T', self.T, payload)

    @staticmethod
    def _humid_gas_molar_masses():
        """Masses molaires des cinq espèces admises (g/mol). Table unique du module."""
        return dict(_HUMID_GAS_M)

    @staticmethod
    def _humid_gas_cp_fallback():
        """cp moyens des cinq espèces admises (J/kg·K). Table unique du module."""
        return dict(_HUMID_GAS_CP)

    def _calculate_humid_gas_properties(self):
        if not self.composition:
            return

        # Une espèce hors table est refusée, jamais dotée de propriétés inventées.
        _valider_especes_humides(self.composition)

        # Normalisation composition
        total = sum(self.composition.values())
        if total <= 0:
            return
        comp = {sp: v / total for sp, v in self.composition.items()}
        self.composition = comp

        if self.P is None:
            self._P = 101325.0

        # Détermine T/h selon données disponibles
        if self.T is None and self.h is None:
            return

        _, _, cp_mix, _, _, rho_nm3, _ = _humid_mix_constants(comp)
        self.rho_Nm3 = rho_nm3
        self.cp = cp_mix

        if self.T is None and self.h is not None:
            self.T = PropsHumidGasSI('T', 'P', self.P, 'H', self.h, {'composition': comp, 'backend': 'humid_gas_mixture'})

        if self.T is not None and self.h is None:
            self.h = PropsHumidGasSI('H', 'P', self.P, 'T', self.T, {'composition': comp, 'backend': 'humid_gas_mixture'})

        if self.T is not None and self.h is not None:
            payload = {'composition': comp, 'backend': 'humid_gas_mixture'}
            self.S = PropsHumidGasSI('S', 'P', self.P, 'T', self.T, payload)
            self.rho = PropsHumidGasSI('D', 'P', self.P, 'T', self.T, payload)
            self.lamda = PropsHumidGasSI('L', 'P', self.P, 'T', self.T, payload)
            self.mu = PropsHumidGasSI('V', 'P', self.P, 'T', self.T, payload)

        if self.F_Nm3h is not None and self.F is None and self.rho_Nm3 is not None:
            self._F = self.F_Nm3h * self.rho_Nm3 / 3600.0
        elif self.F is not None and self.F_Nm3h is None and self.rho_Nm3 is not None and self.rho_Nm3 > 0:
            self.F_Nm3h = self.F * 3600.0 / self.rho_Nm3

        x_h2o = comp.get('H2O', 0.0)
        if x_h2o > 0 and self.P is not None:
            p_h2o = x_h2o * self.P
            if p_h2o > 610.78:
                ln_r = np.log(p_h2o / 610.78)
                self.T_condensation = 237.29 * ln_r / (17.2694 - ln_r)
            else:
                self.T_condensation = 0.0
        else:
            self.T_condensation = 0.0

    def calculate_properties(self):
        if (self.thermo_backend == 'coolprop' and isinstance(self.fluid, dict)
                and self.fluid.get('backend') == 'composition'):
            # Payload de composition arrive par le format historique des noeuds
            # (un dictionnaire dans l'emplacement `fluid`, meme convention que
            # le melange de gaz humide) : on rebascule sur le mode composition.
            charge = dict(self.fluid)
            self.composition = dict(charge.get('composition') or {})
            self.composition_basis = charge.get('basis')
            self.thermo_backend = 'composition'
            self.fluid = 'composition'
        if self.thermo_backend == 'composition':
            # Le port porte une COMPOSITION et rien d'autre : aucun modele de
            # proprietes n'est attache. Un bilan matiere multi-constituants est
            # valide meme quand aucune equation d'etat ne connait les especes
            # (Seader 2011, Exemple 4.8 : isopropanol / acetone / eau / acetate
            # d'ethyle -- CoolProp n'en connait qu'une). Tenter un flash ici
            # ferait echouer le bilan pour une propriete dont personne n'a
            # besoin ; les proprietes restent a None, ce qui est la verite.
            return
        # Compatibilité: si un payload dict arrive dans fluid, bascule
        # automatiquement en mode mélange humide.
        if self.thermo_backend == 'coolprop' and isinstance(self.fluid, dict):
            payload = dict(self.fluid)
            if 'composition' in payload:
                self.composition = dict(payload.get('composition') or {})
            else:
                # Rétrocompat: dict = composition directe.
                self.composition = payload
            self.fluid = payload.get('fluid', 'humid_gas_mixture')
            self.thermo_backend = payload.get('backend', 'humid_gas_mixture')

        if self.thermo_backend == 'mixture':
            self._calculate_mixture_properties()
            self._snapshot_df(
                {'FluidPort': [self.fluid, self.thermo_backend, self.F, self.T, self.P,
                               self.h, self.cp, self.rho]},
                index=['Fluide', 'Backend', 'Débit(kg/s)', 'Température(k)', 'Pression (Pa)',
                       'Enthalpie (J/kg)', 'Chaleur spécifique (J/kg-K)', 'Densité (kg/m^3)'])
            return

        if self.thermo_backend == 'solution':
            self._calculate_solution_properties()
            self._snapshot_df(
                {'FluidPort': [self.fluid, self.thermo_backend, self.F, self.T, self.P,
                               self.h, self.cp, self.rho, self.lamda, self.x_dry_matter]},
                index=['Fluide', 'Backend', 'Débit(kg/s)', 'Température(k)', 'Pression (Pa)',
                       'Enthalpie (J/kg)', 'Chaleur spécifique (J/kg-K)', 'Densité (kg/m^3)',
                       'Conductivité thermique (W/m-K)', 'Matière sèche (frac. mass.)'])
            return

        if self.thermo_backend == 'humid_gas_mixture':
            self._calculate_humid_gas_properties()
            self._snapshot_df(
                {
                    'FluidPort': [
                        self.fluid,
                        self.thermo_backend,
                        self.F,
                        self.F_Nm3h,
                        self.T,
                        self.P,
                        self.h,
                        self.cp,
                        self.rho,
                        self.rho_Nm3,
                        self.T_condensation,
                    ],
                },
                index=[
                    'Fluide',
                    'Backend',
                    'Débit(kg/s)',
                    'Débit(Nm3/h)',
                    'Température(k)',
                    'Pression (Pa)',
                    'Enthalpie (J/kg)',
                    'Chaleur spécifique (J/kg-K)',
                    'Densité (kg/m^3)',
                    'Densité (kg/Nm^3)',
                    'T_condensation (°C)',
                ],
            )
            return

        # Ensure all needed properties are set (mode CoolProp historique)

        if self.P is not None and self.T is not None and self.h is None:
            self.h = ThermoPropsSI('H', 'T', self.T, 'P', self.P, self.fluid)
            #print("self.h",self.h)
        
        if self.P is not None and self.h is not None:
            #print("self.....P",self.P)
            un_flash = _mixture_props_one_flash(self.fluid, self.P, self.h)
            if un_flash is not None:
                (self.T, self.S, self.rho, self.cp,
                 self.lamda, self.mu) = un_flash
            else:
                self.T = ThermoPropsSI('T', 'P', self.P, 'H', self.h, self.fluid)
                self.S = ThermoPropsSI('S', 'P', self.P, 'H', self.h, self.fluid)
                self.rho = ThermoPropsSI('D', 'P', self.P, 'H', self.h, self.fluid)
                self.cp = ThermoPropsSI('C', 'P', self.P, 'H', self.h, self.fluid)
                self.lamda = _transport_ou_none('L', self.P, self.h, self.fluid)
                self.mu = _transport_ou_none('V', self.P, self.h, self.fluid)

     
    
        self._snapshot_df({
            'FluidPort': [self.fluid, self.F, self.T, self.P, self.h, self.S, self.rho, self.cp, self.lamda, self.mu],
            },
            index=['Fluide', 'Débit(kg/s)', 'Température(k)', 'Pression (Pa)', 'Enthalpie (J/kg)', 'Entropie (J/kg-K)',
                   'Densité (kg/m^3)', 'Chaleur spécifique (J/kg-K)', 'Conductivité thermique (W/m-K)', 'Viscosité dynamique (Pa-s)'])
