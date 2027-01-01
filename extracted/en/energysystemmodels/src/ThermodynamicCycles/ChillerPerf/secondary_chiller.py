# -*- coding: utf-8 -*-
"""Groupe froid raccorde a ses fluides secondaires : quatre ports (eau ou air).

    Cold_Inlet  --> |EVAPORATEUR| --> Cold_Outlet     (eau glacee ou air refroidi)
    Hot_Inlet   --> |CONDENSEUR | --> Hot_Outlet      (eau de condenseur ou air)

REUTILISE ``ThermodynamicCycles.Chiller`` (evaporateur, compresseur,
desurchauffeur, condenseur, detendeur ; proprietes CoolProp) sans le modifier.
Ce module ne fait que relier le cycle a ses fluides secondaires :

* la temperature d'evaporation vient de la consigne de sortie du fluide froid :
  T_evap = T_sortie_froid - approche_evap ;
* la temperature de condensation vient de la sortie du fluide chaud :
  T_cond = T_sortie_chaud + approche_cond, T_sortie_chaud dependant elle-meme de
  Q_cond = Q_evap + W (bilan) -> point fixe sur T_cond, residu MESURE ;
* le debit de frigorigene est celui qui donne Q_froid = F_froid (h_e - h_s)
  (le cycle de ``Chiller`` est lineaire en debit : EER independant du debit).

HYPOTHESES DECLAREES
--------------------
* L'approche est prise a la SORTIE du fluide secondaire (definition usuelle
  des catalogues : ecart sortie d'eau glacee / evaporation). Le pincement
  interne du condenseur (au point de rosee du frigorigene) n'est pas verifie
  ici : ``pinch_check`` publie l'ecart a l'entree du fluide chaud pour que
  l'utilisateur voie un croisement eventuel (une valeur negative leve).
* Cote air : air SEC (CoolProp ``Air``) -- la condensation de l'humidite sur
  une batterie froide n'est pas modelisee (utiliser ``AHU.CoolingCoil`` pour
  une batterie humide).
* Les pertes de charge secondaires sont nulles (P_sortie = P_entree).

VALIDATION (test/ThermodynamicCycles/test_groupe_froid_secondaires.py, 2026-12-02)
--------------------------------------------------------------------------------
Pas de cas publie detenu pour ce couplage (le cas d'Arora/Stoecker n'est pas
dans la bibliotheque) : controles de COHERENCE, a la precision machine :
* meme T_evap / T_cond => meme EER que ``Chiller`` seul (rel. 1e-12) ;
* bilans : Q_froid = F_f Δh_f, Q_chaud = F_c Δh_c = Q_froid + W (rel. 1e-9) ;
* point fixe : T_cond - (T_sortie_chaud + approche) < 1e-6 K ;
* quatre couplages eau/eau, eau/air, air/eau, air/air.

CONSIGNE DE SORTIE DU FLUIDE CHAUD (option, pompe a chaleur)
------------------------------------------------------------
``T_hot_out_set_C = None`` (defaut) : rien ne change, T_cond resulte du debit
chaud recu (point fixe ci-dessus). ``T_hot_out_set_C`` renseigne :

* T_cond = consigne + approche_cond, IMPOSEE (plus de point fixe) ;
* debit chaud REQUIS pour sortir a la consigne depuis l'entree chaude recue :
  ``F_hot_required_kg_s = Q_chaud / (h(consigne) - h(entree))`` (et m3/h a la
  masse volumique de l'ENTREE chaude) ;
* le debit chaud RECU n'est pas modifie (bilan matiere des appareils amont et
  aval intact) : la sortie chaude est au bilan Q_chaud / F_recu. Elle vaut la
  consigne quand F_recu = F_requis ; sinon ``hot_setpoint_status`` vaut
  'flow_to_adjust' et ``F_hot_gap_kg_s`` = F_recu - F_requis. Le debit requis
  est un resultat scalaire : il se relie par signal au debit de la pompe, du
  bouclage ou de la source qui alimente le condenseur.
* refus (``SecondaryChillerError``) : consigne <= entree chaude, T_cond au-dessus
  de T_critique - ``CRITICAL_MARGIN_K``, T_cond <= T_evap, fluide chaud liquide
  qui atteindrait sa saturation a la consigne.

VALIDATION de l'option (test/ThermodynamicCycles/test_pac_consigne_sortie_chaude.py)
----------------------------------------------------------------------------------
Pas de valeur publiee pour ce couplage : controles de COHERENCE sur un cas
generique (PAC eau / eau a l'ammoniac, source 12 -> 7 degC, eau chaude 40 ->
60 degC) : option vide = calcul historique (egalite stricte) ; T_cond =
consigne + approche (exact) ; Q_chaud = Q_froid + W (rel. 1e-9) ; debit requis
= Q_chaud / dh recalcule avec CoolProp (rel. 1e-12) ; au debit requis, sortie
chaude = consigne (1e-6 K) et meme T_cond que le point fixe historique ; COP
decroissant de 45 a 60 puis 75 degC ; meme COP que ``Chiller`` seul aux memes
T_evap / T_cond (rel. 1e-12).

PILOTAGE PAR LA CHARGE DU COTE CHAUD (option ``control_mode = 'hot_load'``, pompe a chaleur)
-------------------------------------------------------------------------------------------
``control_mode = 'cold_side'`` (defaut) : rien ne change, la machine est pilotee par
le cote froid (elle amene le fluide froid a ``T_cold_out_C``) et sa chaleur en resulte.
``control_mode = 'hot_load'`` : role « consigne » -- le depart chaud est impose, la
puissance resulte du debit et du retour recus, plafonnee par la capacite :

* ``T_hot_out_set_C`` devient OBLIGATOIRE (consigne de depart) ; ``T_cold_out_C``
  devient la sortie froide MINIMALE admise (plancher, antigel), plus une consigne ;
* chaleur demandee ``Q_hot_demand_W = F_chaud (h(consigne) - h(retour))`` ;
* capacite ``Q_hot_capacity_W`` : celle du calcul avec consigne ci-dessus (fluide
  froid amene a son plancher avec le debit froid recu, T_cond = consigne + approche) ;
* chaleur fournie ``Q_hot_W = min(demande, capacite)``, ``load_ratio = Q_hot_W / capacite``,
  manque ``Q_hot_shortfall_W = demande - fournie`` (appoint a prevoir) ;
* ``control_status`` :
  - ``'part_load'`` (demande < capacite) : sortie chaude = consigne. La machine ne
    prend a la source que Q_froid = Q_chaud - W : la sortie froide remonte au-dessus
    du plancher (``T_cold_out_actual_C``, bilan sur le debit froid recu) et
    T_evap = sortie froide - approche_evap remonte avec elle, donc le COP monte.
    Point fixe sur la sortie froide (substitution acceleree par Aitken, residu
    MESURE < ``tol_K``) : a chaque passe le cycle ``Chiller``, inchange, donne
    Q_evap / Q_cond a la T_evap courante ;
  - ``'full_load'`` (demande >= capacite) : c'est EXACTEMENT le calcul avec consigne
    (memes valeurs) ; la sortie chaude est sous la consigne, au bilan du debit recu ;
  - ``'stopped'`` : retour >= consigne (a ``tol_K`` pres), rien a chauffer :
    compresseur 0, sorties = entrees, EER / COP / T_evap / T_cond a None, sans erreur ;
  - ``'stopped_cold_limit'`` : source froide deja a son plancher (ou debit froid nul) :
    capacite 0, machine a l'arret, toute la demande est en manque ;
  - ``'off'`` : pilotage par le cote froid (les resultats ci-dessus valent None).
  ``control_state_code`` donne le meme etat en nombre, transportable par signal :
  0 arret, 1 charge partielle, 2 pleine charge (None en pilotage par le cote froid).
* refus (``SecondaryChillerError``) : consigne absente, debit chaud nul ou negatif,
  et les refus de la consigne chaude (T critique, ebullition, T_cond <= T_evap).

HYPOTHESES du pilotage par la charge
* Rendement isentropique ``eta_is`` et approches INCHANGES a charge partielle : seul
  l'effet thermodynamique de la remontee de T_evap est compte. Les pertes de charge
  partielle d'une machine reelle (rendement du compresseur, cyclage, auxiliaires)
  ne le sont pas : ``ChillerPerf.part_load`` les porte par une courbe PLR du
  constructeur (il ne fournit aucun coefficient par defaut, donc rien a reprendre ici).
* A pleine charge la condensation reste a consigne + approche alors que le depart
  est sous la consigne : capacite et COP sont ceux de la consigne (prudents).
* La machine module sans seuil bas (pas de marche / arret sous un taux minimal).

VALIDATION du pilotage (test/ThermodynamicCycles/test_pac_pilotage_charge_chaude.py,
test/PyqtSimulator/test_pac_pilotage_charge_chaude_node.py, test_pac_boucle_fermee.py)
--------------------------------------------------------------------------------------
Pas de valeur publiee de charge partielle pour ce couplage (les courbes de
``part_load`` sont celles d'un groupe a vis ASHRAE, autre modele) : controles de
COHERENCE sur un cas generique (PAC eau / eau a l'ammoniac, source 12 degC a
10 kg/s, plancher 4 degC, consigne 60 degC) :
* defaut = calcul historique, egalite stricte ;
* 50 % : depart = consigne (1e-6 K), Q_chaud = demande (rel. 1e-12), Q_chaud =
  Q_froid + W (rel. 1e-9), bilans eau des deux cotes, sortie froide au-dessus du
  plancher, T_evap = sortie froide - approche (tol_K), COP > COP de pleine charge,
  meme COP que ``Chiller`` seul aux memes T_evap / T_cond (rel. 1e-12) ;
* 150 % : memes valeurs que le calcul avec consigne (egalite stricte), manque =
  demande - capacite, depart sous la consigne ;
* continuite : demande = capacite -+ 0,1 % -> ecart <= 0,1 % sur Q, W, COP ;
* COP decroissant et sortie froide decroissante quand la charge monte (10 a 100 %) ;
* arret (retour >= consigne, source au plancher) et refus ;
* boucle fermee (Bouclage 965 -> 999 -> emetteur 997 -> collecteur 330) : converge
  au besoin en charge partielle et a la capacite en pleine charge, alors que le
  pilotage par le cote froid ne converge pas.
"""
from __future__ import annotations

import functools

from ThermodynamicCycles import Chiller
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import sans_tableaux

# --------------------------------------------------------------------------- #
# Cycle a 1 kg/s du point fixe sur T_cond (25/12/2026).
#
# Chaque tour du point fixe (et le calcul du debit de frigorigene qui le suit)
# ne lit du cycle a 1 kg/s que deux nombres : Q_evap_W et Q_condTot. Le cycle
# est une fonction pure de (fluide, T_evap, T_cond, surchauffe,
# sous-refroidissement, rendement) : proprietes CoolProp seules, aucun etat
# garde. Deux economies, SANS changer une valeur :
#   * les tableaux ``df`` de ce cycle jete ne sont pas construits
#     (``results_frame.sans_tableaux``) : c'etait la moitie du temps ;
#   * le couple rendu est memorise (cle = tuple complet des donnees, memoire
#     bornee) : dans une scene bouclee, le meme groupe est recalcule a entrees
#     identiques a chaque passe.
# Le cycle FINAL (``self.cycle``, au debit reel) reste construit en entier,
# tableaux compris. Une erreur n'est jamais memorisee : elle est relevee a
# chaque appel, comme avant.
# --------------------------------------------------------------------------- #
UNIT_CYCLE_CACHE_SIZE = 8192
#: memoire d'un calcul complet (``Object.calculate``) a entrees identiques
CALCULATE_CACHE_SIZE = 512
MEMO_ENABLED = True


def _construire_cycle(fluid, T_evap, T_cond, F, superheat, subcooling, eta_is):
    c = Chiller.Object(fluid,
                       {'Ti_degC': T_evap, 'surchauff': superheat, 'F': F},
                       {'Tcond_degC': T_cond, 'eta_is': eta_is,
                        'Tdischarge_target': None},
                       {'subcooling': subcooling})
    c.COMP.Tdischarge_target = None          # refoulement adiabatique
    c.calculate_cycle()
    return c


def _cycle_unitaire_calcule(fluid, T_evap, T_cond, superheat, subcooling, eta_is):
    with sans_tableaux():
        c = _construire_cycle(fluid, T_evap, T_cond, 1.0, superheat, subcooling, eta_is)
    return c.Q_evap_W, c.Q_condTot


_cycle_unitaire_memo = functools.lru_cache(maxsize=UNIT_CYCLE_CACHE_SIZE, typed=True)(
    _cycle_unitaire_calcule)

_CALCULS = {}       # cle complete des donnees -> resultats d'un ``calculate`` reussi


def clear_memo():
    """Vide les memoires de ce module (mesure a froid, changement de l'etat global de CoolProp)."""
    _cycle_unitaire_memo.cache_clear()
    _CALCULS.clear()


def memo_info():
    """(statistiques ``lru_cache`` du cycle a 1 kg/s, nombre de calculs complets memorises)."""
    return _cycle_unitaire_memo.cache_info(), len(_CALCULS)


#: attributs hors de la cle et hors de la recopie : les ports (leur etat est lu a part) et l'horodatage
_HORS_CLE = ('Cold_Inlet', 'Cold_Outlet', 'Hot_Inlet', 'Hot_Outlet', 'Timestamp')


class SecondaryChillerError(ValueError):
    """Specification incomplete, point non physique ou non converge."""


class Object:
    INTERFACE = {
        'titre': 'Groupe froid sur boucles secondaires',
        'entrees': ['Cold_Inlet', 'Hot_Inlet'], 'sorties': ['Cold_Outlet', 'Hot_Outlet'],
        'parametres': [
            {'k': 'fluid', 'l': 'Frigorigène (CoolProp)', 'u': '-', 'defaut': 'R134a'},
            {'k': 'T_cold_out_C', 'l': 'Consigne de sortie du fluide froid', 'u': '°C', 'defaut': 7.0},
            {'k': 'approach_evap_K', 'l': "Pincement à l'évaporateur", 'u': 'K', 'defaut': 3.0},
            {'k': 'approach_cond_K', 'l': 'Pincement au condenseur', 'u': 'K', 'defaut': 4.0},
            {'k': 'superheat_K', 'l': 'Surchauffe', 'u': 'K', 'defaut': 5.0},
            {'k': 'subcooling_K', 'l': 'Sous-refroidissement', 'u': 'K', 'defaut': 3.0},
            {'k': 'eta_is', 'l': 'Rendement isentropique du compresseur', 'u': '-', 'defaut': 0.75},
            {'k': 'tol_K', 'l': 'Tolérance de convergence', 'u': 'K', 'defaut': 1e-06},
            {'k': 'T_hot_out_set_C', 'l': 'Consigne de sortie du fluide chaud (vide = résulte du débit reçu)',
             'u': '°C', 'defaut': None},
        ],
        'choix': [
            {'k': 'control_mode', 'l': "Pilotage (hot_load : suit la charge du côté chaud, consigne de départ)",
             'options': ['cold_side', 'hot_load'], 'defaut': 'cold_side'},
        ],
        'resultats': [
            {'k': 'Q_cold_W', 'l': 'Puissance frigorifique', 'u': 'W'},
            {'k': 'Q_hot_W', 'l': 'Puissance au condenseur', 'u': 'W'},
            {'k': 'W_comp_W', 'l': 'Puissance du compresseur', 'u': 'W'},
            {'k': 'EER', 'l': 'EER', 'u': '-'},
            {'k': 'T_evap_C', 'l': "Température d'évaporation", 'u': '°C'},
            {'k': 'T_cond_C', 'l': 'Température de condensation', 'u': '°C'},
            {'k': 'T_hot_out_C', 'l': 'Température de sortie du fluide chaud', 'u': '°C'},
            {'k': 'status', 'l': 'État de convergence', 'u': '-'},
            {'k': 'F_hot_required_kg_s', 'l': 'Débit de fluide chaud requis pour tenir la consigne', 'u': 'kg/s'},
            {'k': 'F_hot_required_m3_h', 'l': "Débit de fluide chaud requis (à l'entrée chaude)", 'u': 'm³/h'},
            {'k': 'F_hot_gap_kg_s', 'l': 'Écart débit chaud reçu − requis', 'u': 'kg/s'},
            {'k': 'hot_setpoint_status', 'l': 'État de la consigne chaude', 'u': '-'},
            {'k': 'Q_hot_demand_W', 'l': 'Chaleur demandée par le côté chaud', 'u': 'W'},
            {'k': 'Q_hot_capacity_W', 'l': 'Capacité maximale de chauffage', 'u': 'W'},
            {'k': 'Q_hot_shortfall_W', 'l': 'Manque de chaleur (appoint à prévoir)', 'u': 'W'},
            {'k': 'load_ratio', 'l': 'Taux de charge (chaleur fournie / capacité)', 'u': '-'},
            {'k': 'T_cold_out_actual_C', 'l': 'Température de sortie du fluide froid obtenue', 'u': '°C'},
            {'k': 'control_status', 'l': 'État du pilotage par la charge', 'u': '-'},
            {'k': 'control_state_code', 'l': 'État du pilotage en nombre (0 arrêt, 1 charge partielle, 2 pleine charge)', 'u': '-'},
        ],
    }

    #: marge sous la temperature critique du frigorigene, cote condensation (K)
    CRITICAL_MARGIN_K = 5.0
    #: ecart relatif de debit en-deca duquel la consigne chaude est dite tenue
    HOT_FLOW_REL_TOL = 1e-6
    #: pilotages : par le cote froid (historique) ou par la charge du cote chaud
    CONTROL_COLD_SIDE, CONTROL_HOT_LOAD = 'cold_side', 'hot_load'

    def __init__(self):
        self.Timestamp = None
        self.Cold_Inlet = FluidPort()
        self.Cold_Outlet = FluidPort()
        self.Hot_Inlet = FluidPort()
        self.Hot_Outlet = FluidPort()
        # donnees
        self.fluid = 'R134a'             # frigorigene (CoolProp)
        self.T_cold_out_C = None         # consigne de sortie du fluide froid
        self.approach_evap_K = None
        self.approach_cond_K = None
        self.superheat_K = None
        self.subcooling_K = None
        self.eta_is = None
        self.max_iter = 100
        self.tol_K = 1e-6
        self.T_hot_out_set_C = None      # option : consigne de sortie du fluide chaud (None = resulte du debit recu)
        # resultats
        self.Q_cold_W = self.Q_hot_W = self.W_comp_W = None
        self.EER = self.COP = None
        self.T_evap_C = self.T_cond_C = None
        self.T_hot_out_C = None
        self.refrigerant_flow = None
        self.pinch_check_K = None
        self.status = 'unknown'
        self.residual = None
        self.iterations = None
        self.cycle = None
        # resultats de l'option « consigne de sortie du fluide chaud »
        self.F_hot_required_kg_s = None  # debit chaud qui sort a la consigne
        self.F_hot_required_m3_h = None  # idem, a la masse volumique de l'entree chaude
        self.F_hot_gap_kg_s = None       # debit recu - debit requis
        self.hot_setpoint_status = 'off'  # 'off' | 'held' | 'flow_to_adjust'
        # option « pilotage par la charge du cote chaud »
        self.control_mode = self.CONTROL_COLD_SIDE   # 'cold_side' (historique) | 'hot_load'
        self.Q_hot_demand_W = None       # F_chaud (h(consigne) - h(retour))
        self.Q_hot_capacity_W = None     # chaleur maximale (fluide froid a son plancher)
        self.Q_hot_shortfall_W = None    # demande - fournie (appoint a prevoir)
        self.load_ratio = None           # fournie / capacite
        self.T_cold_out_actual_C = None  # sortie froide obtenue (>= T_cold_out_C)
        self.control_status = 'off'      # 'off' | 'part_load' | 'full_load' | 'stopped' | 'stopped_cold_limit'
        self.control_state_code = None   # meme etat en nombre (signal) : 0 arret, 1 charge partielle, 2 pleine charge

    def _condensation_imposee(self, T_evap, T_hot_in):
        """T_cond et h de sortie chaude a la consigne ``T_hot_out_set_C`` ; refuse l'inatteignable."""
        from CoolProp.CoolProp import PropsSI
        ch, T_set = self.Hot_Inlet, float(self.T_hot_out_set_C)
        if T_set <= T_hot_in:
            raise SecondaryChillerError(
                "consigne de sortie du fluide chaud %.2f C <= entree du fluide chaud %.2f C : "
                "rien a chauffer, consigne inatteignable" % (T_set, T_hot_in))
        T_cond = T_set + self.approach_cond_K
        T_max = PropsSI('Tcrit', self.fluid) - 273.15 - self.CRITICAL_MARGIN_K
        if T_cond > T_max:
            raise SecondaryChillerError(
                "consigne de sortie du fluide chaud %.2f C inatteignable avec %s : T condensation "
                "%.2f C au-dessus de T critique - %g K = %.2f C"
                % (T_set, self.fluid, T_cond, self.CRITICAL_MARGIN_K, T_max))
        if T_cond <= T_evap:
            raise SecondaryChillerError(
                "consigne de sortie du fluide chaud %.2f C : T condensation %.2f C <= T evaporation %.2f C"
                % (T_set, T_cond, T_evap))
        try:        # fluide chaud liquide a l'entree : il doit le rester a la consigne
            T_sat = ThermoPropsSI('T', 'P', ch.P, 'Q', 0, ch.fluid) - 273.15
        except Exception:
            T_sat = None        # pas de saturation a cette pression (gaz, melange) : rien a verifier
        if T_sat is not None and T_hot_in < T_sat <= T_set:
            raise SecondaryChillerError(
                "consigne de sortie du fluide chaud %.2f C >= saturation du fluide chaud %.2f C "
                "a %.3f bar : il bouillirait" % (T_set, T_sat, ch.P / 1e5))
        return T_cond, ThermoPropsSI('H', 'P', ch.P, 'T', T_set + 273.15, ch.fluid)

    def _cycle(self, T_evap, T_cond, F):
        return _construire_cycle(self.fluid, T_evap, T_cond, F, self.superheat_K,
                                 self.subcooling_K, self.eta_is)

    def _cycle_unitaire(self, T_evap, T_cond):
        """(Q_evap_W, Q_condTot) du cycle a 1 kg/s : memes nombres que ``_cycle(T_evap, T_cond, 1.0)``,
        sans ses tableaux, memorises a donnees identiques."""
        donnees = (self.fluid, T_evap, T_cond, self.superheat_K, self.subcooling_K, self.eta_is)
        if MEMO_ENABLED:
            try:
                return _cycle_unitaire_memo(*donnees)
            except TypeError as exc:             # donnee non hachable : calcul direct
                if 'unhashable' not in str(exc):
                    raise
        return _cycle_unitaire_calcule(*donnees)

    def _cle_calcul(self):
        """Tuple COMPLET des donnees de ``calculate``, ou None s'il n'est pas hachable.

        Y entrent TOUS les attributs de l'objet (donnees ET resultats du calcul precedent, types
        compris), les deux constantes de classe lues par le calcul et l'etat des deux ports
        d'entree. Un attribut ajoute a la classe (nouveau mode, nouvelle consigne) entre donc dans
        la cle sans rien changer ici ; seule une donnee lue AILLEURS que dans ``vars(self)`` ou
        dans les ports d'entree (constante de classe, variable de module) doit etre ajoutee a
        ``externes`` ci-dessous."""
        cf, ch = self.Cold_Inlet, self.Hot_Inlet
        externes = (self.CRITICAL_MARGIN_K, self.HOT_FLOW_REL_TOL,
                    cf.fluid, cf.P, cf.h, cf.F, ch.fluid, ch.P, ch.h, ch.F)
        propres = tuple((k, v) for k, v in sorted(vars(self).items()) if k not in _HORS_CLE)
        cle = (propres, externes, tuple(type(v) for _, v in propres), tuple(type(v) for v in externes))
        try:
            hash(cle)
        except TypeError:
            return None
        return cle

    def _reset_hot_load(self):
        self.Q_hot_demand_W = self.Q_hot_capacity_W = self.Q_hot_shortfall_W = None
        self.load_ratio = self.T_cold_out_actual_C = None
        self.control_status, self.control_state_code = 'off', None

    def _arret(self, etat, Q_dem, Q_max):
        """Machine a l'arret : aucun echange, sorties = entrees ; le manque est toute la demande."""
        cf, ch = self.Cold_Inlet, self.Hot_Inlet
        self.cycle = None
        self.refrigerant_flow = 0.0
        self.Q_cold_W = self.W_comp_W = self.Q_hot_W = 0.0
        self.EER = self.COP = self.T_evap_C = self.T_cond_C = self.pinch_check_K = None
        self.T_hot_out_C = ThermoPropsSI('T', 'P', ch.P, 'H', ch.h, ch.fluid) - 273.15
        self.iterations, self.residual, self.status = 0, 0.0, 'converged'
        self.F_hot_required_kg_s = self.F_hot_required_m3_h = self.F_hot_gap_kg_s = None
        self.hot_setpoint_status = 'off'
        self.Q_hot_demand_W, self.Q_hot_capacity_W, self.Q_hot_shortfall_W = Q_dem, Q_max, Q_dem
        self.load_ratio = 0.0
        self.T_cold_out_actual_C = ThermoPropsSI('T', 'P', cf.P, 'H', cf.h, cf.fluid) - 273.15
        self.control_status, self.control_state_code = etat, 0
        for src, dst in ((cf, self.Cold_Outlet), (ch, self.Hot_Outlet)):
            dst.fluid, dst.F, dst.P, dst.h = src.fluid, src.F, src.P, src.h
        return self

    def _calculate_hot_load(self):
        """Pilotage par la charge du cote chaud : Q_chaud = min(demande, capacite) (voir la docstring)."""
        manquants = [k for k in ('T_hot_out_set_C', 'T_cold_out_C', 'approach_evap_K', 'approach_cond_K',
                                 'superheat_K', 'subcooling_K', 'eta_is')
                     if getattr(self, k) is None]
        for nom, p in (('Cold_Inlet', self.Cold_Inlet), ('Hot_Inlet', self.Hot_Inlet)):
            if None in (p.fluid, p.P, p.h, p.F):
                manquants.append(nom)
        if manquants:
            raise SecondaryChillerError(
                "Groupe froid, pilotage par la charge du cote chaud : a specifier : %s" % ", ".join(manquants))
        cf, ch = self.Cold_Inlet, self.Hot_Inlet
        if ch.F <= 0:
            raise SecondaryChillerError(
                "pilotage par la charge du cote chaud : debit de fluide chaud nul ou negatif (%g kg/s)" % ch.F)
        T_set = float(self.T_hot_out_set_C)
        T_min = self.T_cold_out_C                    # plancher de sortie froide
        T_evap_min = T_min - self.approach_evap_K
        T_hot_in = ThermoPropsSI('T', 'P', ch.P, 'H', ch.h, ch.fluid) - 273.15
        h_cold_min = ThermoPropsSI('H', 'P', cf.P, 'T', T_min + 273.15, cf.fluid)
        Q_cold_max = cf.F * (cf.h - h_cold_min)      # froid preleve en amenant la source a son plancher
        if T_hot_in >= T_set - self.tol_K:
            # retour deja a la consigne (a tol_K pres) : arret. Capacite publiee quand elle est calculable.
            try:
                unit = self._cycle(T_evap_min, T_set + self.approach_cond_K, 1.0)
                Q_max = max(0.0, Q_cold_max) * unit.Q_condTot / unit.Q_evap_W
            except Exception:
                Q_max = None
            self._arret('stopped', 0.0, Q_max)
            self.Q_hot_shortfall_W = 0.0
            return self
        T_cond, h_hot_set = self._condensation_imposee(T_evap_min, T_hot_in)
        Q_dem = ch.F * (h_hot_set - ch.h)
        if Q_cold_max <= 0:
            return self._arret('stopped_cold_limit', Q_dem, 0.0)
        unit = self._cycle(T_evap_min, T_cond, 1.0)
        Q_max = Q_cold_max * unit.Q_condTot / unit.Q_evap_W
        if Q_dem >= Q_max:
            # pleine charge : exactement le calcul pilote par le cote froid, avec consigne
            self.control_mode = self.CONTROL_COLD_SIDE
            try:
                self.calculate()
            finally:
                self.control_mode = self.CONTROL_HOT_LOAD
            self.Q_hot_demand_W, self.Q_hot_capacity_W = Q_dem, self.Q_hot_W
            self.Q_hot_shortfall_W = max(0.0, Q_dem - self.Q_hot_W)
            self.load_ratio = 1.0
            self.T_cold_out_actual_C = ThermoPropsSI('T', 'P', cf.P, 'H', self.Cold_Outlet.h, cf.fluid) - 273.15
            self.control_status, self.control_state_code = 'full_load', 2
            return self
        # charge partielle : Q_chaud = demande ; point fixe sur la sortie froide (elle remonte)
        T_cold_in = ThermoPropsSI('T', 'P', cf.P, 'H', cf.h, cf.fluid) - 273.15
        T_out = T_cold_in - (T_cold_in - T_min) * Q_dem / Q_max      # depart : proportionnel a la charge
        residu, k, passes = None, 0, []
        for k in range(1, self.max_iter + 1):
            T_evap = T_out - self.approach_evap_K
            if T_cond <= T_evap:
                raise SecondaryChillerError(
                    "consigne de sortie du fluide chaud %.2f C : T condensation %.2f C <= T evaporation %.2f C"
                    % (T_set, T_cond, T_evap))
            unit = self._cycle(T_evap, T_cond, 1.0)
            Q_cold = Q_dem * unit.Q_evap_W / unit.Q_condTot
            T_new = ThermoPropsSI('T', 'P', cf.P, 'H', cf.h - Q_cold / cf.F, cf.fluid) - 273.15
            residu = abs(T_new - T_out)
            if residu < self.tol_K:
                break               # ``unit`` et T_evap sont ceux de la sortie froide retenue
            passes.append((T_out, T_new))
            T_out = T_new
            if len(passes) == 2:
                # deux substitutions successives : extrapolation d'Aitken (convergence lineaire)
                (a, b), (_, c2) = passes
                passes = []
                if c2 - 2.0 * b + a != 0.0:
                    T_out = min(max(a - (b - a) ** 2 / (c2 - 2.0 * b + a), T_min), T_cold_in)
        self.iterations, self.residual = k, residu
        self.status = 'converged' if residu is not None and residu < self.tol_K else 'not_converged'
        if self.status != 'converged':
            raise SecondaryChillerError("sortie froide a charge partielle non convergee (residu %.2e K)" % residu)
        c = self._cycle(T_evap, T_cond, Q_dem / unit.Q_condTot)
        self.cycle = c
        self.refrigerant_flow = c.EVAP.Inlet.F
        self.Q_cold_W, self.W_comp_W, self.Q_hot_W = c.Q_evap_W, c.W_comp_W, c.Q_condTot
        self.EER, self.COP = c.EER, c.COP
        self.T_evap_C, self.T_cond_C = T_evap, T_cond
        h_cold_out, h_hot_out = cf.h - self.Q_cold_W / cf.F, ch.h + self.Q_hot_W / ch.F
        self.T_hot_out_C = ThermoPropsSI('T', 'P', ch.P, 'H', h_hot_out, ch.fluid) - 273.15
        self.T_cold_out_actual_C = ThermoPropsSI('T', 'P', cf.P, 'H', h_cold_out, cf.fluid) - 273.15
        self.pinch_check_K = T_cond - T_hot_in
        self.F_hot_required_kg_s = self.Q_hot_W / (h_hot_set - ch.h)
        self.F_hot_required_m3_h = (self.F_hot_required_kg_s * 3600.0
                                    / ThermoPropsSI('D', 'P', ch.P, 'H', ch.h, ch.fluid))
        self.F_hot_gap_kg_s = ch.F - self.F_hot_required_kg_s
        self.hot_setpoint_status = 'held'
        self.Q_hot_demand_W, self.Q_hot_capacity_W = Q_dem, Q_max
        self.Q_hot_shortfall_W = 0.0
        self.load_ratio = self.Q_hot_W / Q_max
        self.control_status, self.control_state_code = 'part_load', 1
        for src, dst, h in ((cf, self.Cold_Outlet, h_cold_out), (ch, self.Hot_Outlet, h_hot_out)):
            dst.fluid, dst.F, dst.P, dst.h = src.fluid, src.F, src.P, h
        return self

    def calculate(self):
        """Calcule le groupe. A donnees strictement identiques a un calcul deja reussi (memes
        nombres, memes types), TOUS les attributs ecrits par ce calcul sont recopies : memes
        flottants, meme objet ``cycle``. Un calcul refuse n'est jamais memorise."""
        cle = self._cle_calcul() if MEMO_ENABLED and type(self).calculate is Object.calculate else None
        memo = _CALCULS.get(cle) if cle is not None else None
        if memo is not None:
            for k, v in memo[0].items():
                setattr(self, k, v)
            for dst, etat in ((self.Cold_Outlet, memo[1]), (self.Hot_Outlet, memo[2])):
                dst.fluid, dst.F, dst.P, dst.h = etat
            return self
        self._calculer()
        if cle is not None:
            if len(_CALCULS) >= CALCULATE_CACHE_SIZE:
                _CALCULS.pop(next(iter(_CALCULS)))           # le plus ancien
            _CALCULS[cle] = ({k: v for k, v in vars(self).items() if k not in _HORS_CLE},
                             (self.Cold_Outlet.fluid, self.Cold_Outlet.F, self.Cold_Outlet.P, self.Cold_Outlet.h),
                             (self.Hot_Outlet.fluid, self.Hot_Outlet.F, self.Hot_Outlet.P, self.Hot_Outlet.h))
        return self

    def _calculer(self):
        self._reset_hot_load()
        if self.control_mode == self.CONTROL_HOT_LOAD:
            return self._calculate_hot_load()
        if self.control_mode != self.CONTROL_COLD_SIDE:
            raise SecondaryChillerError("pilotage inconnu : %r (attendu 'cold_side' ou 'hot_load')"
                                        % (self.control_mode,))
        manquants = [k for k in ('T_cold_out_C', 'approach_evap_K', 'approach_cond_K',
                                 'superheat_K', 'subcooling_K', 'eta_is')
                     if getattr(self, k) is None]
        for nom, p in (('Cold_Inlet', self.Cold_Inlet), ('Hot_Inlet', self.Hot_Inlet)):
            if None in (p.fluid, p.P, p.h, p.F):
                manquants.append(nom)
        if manquants:
            raise SecondaryChillerError("Groupe froid : a specifier : %s" % ", ".join(manquants))
        cf, ch = self.Cold_Inlet, self.Hot_Inlet
        h_cold_out = ThermoPropsSI('H', 'P', cf.P, 'T', self.T_cold_out_C + 273.15, cf.fluid)
        Q_cold = cf.F * (cf.h - h_cold_out)
        if Q_cold <= 0:
            raise SecondaryChillerError("consigne de sortie froide >= entree : aucun froid demande")
        T_evap = self.T_cold_out_C - self.approach_evap_K
        T_hot_in = ThermoPropsSI('T', 'P', ch.P, 'H', ch.h, ch.fluid) - 273.15
        self.F_hot_required_kg_s = self.F_hot_required_m3_h = self.F_hot_gap_kg_s = None
        self.hot_setpoint_status = 'off'
        h_hot_set = None
        if self.T_hot_out_set_C is not None:
            # consigne cote chaud : T_cond imposee, aucun point fixe a resoudre
            T_cond, h_hot_set = self._condensation_imposee(T_evap, T_hot_in)
            k, residu, iterer = 0, 0.0, ()
        else:
            T_cond = T_hot_in + self.approach_cond_K + 5.0
            residu = None
            iterer = range(1, self.max_iter + 1)
        for k in iterer:
            q_evap_1, q_cond_1 = self._cycle_unitaire(T_evap, T_cond)
            F_ref = Q_cold / q_evap_1
            Q_hot = q_cond_1 * F_ref
            h_hot_out = ch.h + Q_hot / ch.F
            T_hot_out = ThermoPropsSI('T', 'P', ch.P, 'H', h_hot_out, ch.fluid) - 273.15
            T_new = T_hot_out + self.approach_cond_K
            residu = abs(T_new - T_cond)
            T_cond = T_new
            if residu < self.tol_K:
                break
        self.iterations, self.residual = k, residu
        self.status = 'converged' if residu < self.tol_K else 'not_converged'
        if self.status != 'converged':
            raise SecondaryChillerError("T_cond non convergee (residu %.2e K)" % residu)
        c = self._cycle(T_evap, T_cond, Q_cold / self._cycle_unitaire(T_evap, T_cond)[0])
        self.cycle = c
        self.refrigerant_flow = c.EVAP.Inlet.F
        self.Q_cold_W, self.W_comp_W, self.Q_hot_W = c.Q_evap_W, c.W_comp_W, c.Q_condTot
        self.EER, self.COP = c.EER, c.COP
        self.T_evap_C, self.T_cond_C = T_evap, T_cond
        h_hot_out = ch.h + self.Q_hot_W / ch.F
        self.T_hot_out_C = ThermoPropsSI('T', 'P', ch.P, 'H', h_hot_out, ch.fluid) - 273.15
        self.pinch_check_K = T_cond - T_hot_in
        if self.pinch_check_K <= 0:
            raise SecondaryChillerError("T_cond %.2f C <= entree du fluide chaud %.2f C"
                                        % (T_cond, T_hot_in))
        if h_hot_set is not None:
            self.F_hot_required_kg_s = self.Q_hot_W / (h_hot_set - ch.h)
            self.F_hot_required_m3_h = (self.F_hot_required_kg_s * 3600.0
                                        / ThermoPropsSI('D', 'P', ch.P, 'H', ch.h, ch.fluid))
            self.F_hot_gap_kg_s = ch.F - self.F_hot_required_kg_s
            tenu = abs(self.F_hot_gap_kg_s) <= self.HOT_FLOW_REL_TOL * self.F_hot_required_kg_s
            self.hot_setpoint_status = 'held' if tenu else 'flow_to_adjust'
        for src, dst, h in ((cf, self.Cold_Outlet, cf.h - self.Q_cold_W / cf.F),
                            (ch, self.Hot_Outlet, h_hot_out)):
            dst.fluid, dst.F, dst.P, dst.h = src.fluid, src.F, src.P, h
        return self
