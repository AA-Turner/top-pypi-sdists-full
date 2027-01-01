"""Mixer -- melangeur de N flux (bilan de masse + energie).

LE bilan de melange adiabatique de la librairie : `mixing_enthalpy` et
`mixing_balance` (en tete de ce module) en sont la seule ecriture. Injection de
desurchauffe, port d'economiseur, aspiration commune, barbotage d'une bouteille,
rechauffeur ouvert, noeud de raccordement : meme equation, meme fonction.
`Fittings.Mixer`, `Connect`, `ConvergingTee`, `Valve3Way`, `ScrollExpanderLemort`
et les noeuds 40, 50 et 330 de PyqtSimulator l'appellent
(test/Core/test_bilan_de_melange_unique.py refuse une autre ecriture).

Primitive de flowsheet : reunit plusieurs flux d'un MEME fluide en un seul.
Necessaire aux rechauffeurs d'eau alimentaire a melange (cycle de Rankine
regeneratif), aux collecteurs, a la cogeneration, etc.

Equations (melange adiabatique, sans perte) :
    Outlet.F = somme(Inlet_i.F)
    Outlet.h = somme(Inlet_i.F * Inlet_i.h) / Outlet.F   (bilan enthalpique)
    Outlet.P = min(Inlet_i.P)  (ou P imposee)            (pression du plus faible)
    `pressure_rule = 'inlet_a'` : pression ET fluide de la premiere entree, meme
    sans debit (hypothese Modelica de `Fittings.Mixer`).

VALIDATION (test/Reference/test_moran_2003_cycles_assembles.py::
test_rankine_rechauffeur_ouvert_moran_ex_8_4, rejoue depuis le 10/11/2026 ;
section ecrite le 07/12/2026)
-------------------------------------------------------------------------
Moran, Shapiro, Munson & DeWitt, *Introduction to Thermal Systems
Engineering* (2003) (`moran_2003`), Example 8.4 p. 204-206 : rechauffeur
OUVERT d'un Rankine regeneratif (0,7 MPa) dans le cycle assemble et boucle
par FlowsheetSolver ; la fraction soutiree est fixee par la specification
« liquide sature en sortie » : y = 0,1966 a 3e-4, rendement 0,369 a 1e-3,
debit de vapeur 3,69e5 kg/h a 0,2 %.

MELANGE MULTI-CONSTITUANTS
--------------------------
Quand les courants portent une COMPOSITION, le melangeur en fait le bilan
CONSTITUANT PAR CONSTITUANT et non plus << la composition du premier courant >> :

    base masse : w_o,i = somme(F_k . w_k,i) / somme(F_k)

C'est la conservation de la masse de chaque espece ; le bilan global en est la
somme. La base (molaire ou massique) doit etre la MEME pour tous les courants :
un melange gazeux se donne en mol%, un liquide en wt% (Seader, *Separation
Process Principles*, 3e ed., Wiley 2011, section 1.7.2, p.24). Convertir de
l'une a l'autre exige les masses molaires de chaque espece -- le melangeur REFUSE
plutot que de les inventer.

NOMBRE D'ENTRÉES (25/12/2026)
-----------------------------
Paramétrable, 2 par défaut : `Object(n_inlets=N)` à la construction, puis
`set_n_inlets(N)` (ou `m.n_inlets = N`) à tout moment. Agrandir ajoute des ports
à la fin (`add_inlet`) ; réduire retire les DERNIERS : les ports conservés
restent les mêmes objets, donc leurs liaisons (`Fluid_connect`) tiennent.
N est un entier >= 2 (2,0 accepté, 2,5 / 1 / True / « 3 » refusés par un
ValueError qui cite la valeur reçue). Les alias `Inlet1` … `InletN` lisent et
écrivent la liste `Inlets` (`Inlet3` est `Inlets[2]`) ; au-delà de N,
AttributeError. Une entrée sans débit (non reliée, ou débit nul) ne compte pas
dans le bilan, comme avant.

`df` garde ses six lignes (les scènes enregistrées l'affichent) ; `df_inlets`
donne une ligne par entrée ACTIVE (rang, fluide, débit, pression, enthalpie,
part du débit total).

Les bilans à N = 2, 3 et 5 courants sont vérifiés à la main (somme des débits,
moyenne des enthalpies pondérée par les débits) dans
test/ThermodynamicCycles/Mixer/test_mixer_n_entrees.py ; aucune valeur publiée
à trois courants ou plus n'est citée : aucun test existant n'en rejoue.

Convention Python (patron ThermodynamicCycles) :
    Inlets = liste de FluidPort entrants (n_inlets, set_n_inlets(), add_inlet())
    Inlet1 … InletN = alias de Inlets[0] … Inlets[N-1]
    Outlet = FluidPort sortant (melange)
"""
import re


from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort import composition as melange
import pandas as pd

#: 'min' = entree active de plus faible pression ; 'inlet_a' = premiere entree
PRESSURE_RULES = ('min', 'inlet_a')

#: nombre d'entrées par défaut et minimal (un mélange réunit au moins deux courants)
DEFAULT_N_INLETS = 2
MIN_N_INLETS = 2

_ALIAS = re.compile(r'^Inlet([1-9][0-9]*)$')


def check_n_inlets(n):
    """Nombre d'entrées validé (entier >= 2), sinon ValueError qui cite la valeur."""
    entier = isinstance(n, int) or (isinstance(n, float) and n == int(n))
    if isinstance(n, bool) or not entier or int(n) < MIN_N_INLETS:
        raise ValueError("Mixer : nombre d'entrées %r invalide ; attendu un entier >= %d"
                         % (n, MIN_N_INLETS))
    return int(n)


def mixing_enthalpy(flows, enthalpies, total_flow=None):
    """Enthalpie massique d'un melange adiabatique : somme(F.h) / somme(F).

    `total_flow` : debit de sortie deja connu de l'appelant (vanne 3 voies), pour
    diviser par lui plutot que par la somme recalculee."""
    if total_flow is None:
        total_flow = sum(flows)
    return sum(F * h for F, h in zip(flows, enthalpies)) / total_flow


def mixing_balance(flows, pressures, enthalpies, pressure_rule='min'):
    """(F, P, h) du melange adiabatique, dans les unites des arguments."""
    if pressure_rule not in PRESSURE_RULES:
        raise ValueError("Mixer : regle de pression %r inconnue ; attendu %s"
                         % (pressure_rule, " ou ".join(PRESSURE_RULES)))
    F = sum(flows)
    h = mixing_enthalpy(flows, enthalpies, F)
    if pressure_rule == 'min':
        return F, min(pressures), h
    return F, next((P for P in pressures if P is not None), None), h


class Object:
    INTERFACE = {
        'titre': 'Mélangeur de N flux',
        # ports du nombre d'entrées par défaut ; n_inlets = N ouvre Inlet3 … InletN
        'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'n_inlets', 'l': "Nombre d'entrées (entier >= 2)", 'u': '-', 'defaut': 2},
            {'k': 'Po_bar', 'l': 'Pression de sortie imposée (None = minimum des entrées)', 'u': 'bar', 'defaut': None},
        ],
        'choix': [
            {'k': 'pressure_rule', 'l': 'Pression de sortie', 'options': ['min', 'inlet_a'], 'defaut': 'min'},
        ],
        'resultats': [
            {'k': 'To', 'l': 'Température de sortie', 'u': '°C'},
            {'k': 'composition', 'l': 'Composition du mélange', 'u': '-'},
        ],
    }

    def __init__(self, n_inlets=DEFAULT_N_INLETS):
        self.Timestamp = None
        # ports d'entree (2 par defaut ; set_n_inlets / add_inlet pour en changer).
        # Inlet1 … InletN sont des alias de cette liste (__getattr__ / __setattr__).
        self.Inlets = [FluidPort() for _ in range(check_n_inlets(n_inlets))]
        self.Outlet = FluidPort()

        self.Po_bar = None   # pression de sortie imposee (sinon pressure_rule)
        #: 'min' (defaut) ou 'inlet_a' (pression et fluide de la premiere entree)
        self.pressure_rule = 'min'

        # Sorties
        self.To = None
        self.composition = None
        self.df = None
        self.df_inlets = None

    # -- alias Inlet1 … InletN ------------------------------------------------
    def __getattr__(self, name):
        # appelé seulement quand l'attribut n'existe pas : Inlet<k> lit la liste
        m = _ALIAS.match(name)
        if m and 'Inlets' in self.__dict__:
            k = int(m.group(1))
            if k <= len(self.Inlets):
                return self.Inlets[k - 1]
            raise AttributeError("Mixer : pas d'entrée %s, le mélangeur en a %d "
                                 "(set_n_inlets(%d) pour l'ouvrir)" % (name, len(self.Inlets), k))
        raise AttributeError("%r object has no attribute %r" % (type(self).__name__, name))

    def __setattr__(self, name, value):
        m = _ALIAS.match(name)
        if m and 'Inlets' in self.__dict__:
            k = int(m.group(1))
            if k > len(self.Inlets):
                raise AttributeError("Mixer : pas d'entrée %s, le mélangeur en a %d "
                                     "(set_n_inlets(%d) pour l'ouvrir)" % (name, len(self.Inlets), k))
            self.Inlets[k - 1] = value
            return
        object.__setattr__(self, name, value)

    # -- nombre d'entrées -----------------------------------------------------
    @property
    def n_inlets(self):
        """Nombre de ports d'entrée (longueur de `Inlets`)."""
        return len(self.Inlets)

    @n_inlets.setter
    def n_inlets(self, n):
        self.set_n_inlets(n)

    def set_n_inlets(self, n):
        """Porte le nombre d'entrées à `n` (entier >= 2) et renvoie la liste des ports.

        Les ports déjà là ne sont ni recréés ni déplacés : agrandir en ajoute à la
        fin, réduire retire les derniers (leurs liaisons partent avec eux)."""
        n = check_n_inlets(n)
        while len(self.Inlets) < n:
            self.add_inlet()
        del self.Inlets[n:]
        return self.Inlets

    def add_inlet(self):
        """Ajoute un port d'entree et le renvoie (pour > 2 flux)."""
        p = FluidPort()
        self.Inlets.append(p)
        return p

    def _active(self):
        """Entrees qui comptent dans le bilan. Regle 'inlet_a' : un debit negatif
        (courant sortant) entre dans la somme algebrique, comme dans Modelica."""
        ports = [p for p in self.Inlets if p is not None and p.F]
        active = ports if self.pressure_rule == 'inlet_a' else [p for p in ports if p.F > 0]
        if not active:
            raise ValueError("Mixer: aucun flux d'entree actif")
        return active

    def balance(self):
        """(fluide, F, P, h) du melange, sans rien ecrire sur la sortie."""
        active = self._active()
        reference = self.Inlets if self.pressure_rule == 'inlet_a' else active
        fluid = active[0].fluid if reference is active else next(
            (p.fluid for p in reference if p is not None and p.fluid), None)
        pressures = ([self.Po_bar * 1e5] if self.Po_bar is not None
                     else [p.P for p in reference if p is not None])
        return (fluid, *mixing_balance([p.F for p in active], pressures,
                                       [p.h for p in active], self.pressure_rule))

    def calculate(self):
        active = self._active()
        # La regle de melange vit dans `FluidPort/composition.py` : le te
        # convergent et le collecteur la partagent, au lieu que chacun la
        # reecrive (et en derive).
        resultat = melange.merge(active, None)
        composition, base = resultat if resultat else (None, None)
        fluid, F_tot, P_out, h_mix = self.balance()

        self.Outlet.fluid = fluid
        self.Outlet.F = F_tot
        self.composition = composition
        if composition:
            self.Outlet.composition = dict(composition)
            self.Outlet.composition_basis = base
            backend = next((getattr(p, 'thermo_backend', None) for p in active
                            if getattr(p, 'thermo_backend', None)
                            not in (None, 'coolprop')), None)
            if backend:
                self.Outlet.thermo_backend = backend
        self.Outlet.P = P_out
        self.Outlet.h = h_mix
        # La temperature de sortie demande un MODELE DE PROPRIETES ; le bilan
        # matiere, lui, n'en demande aucun. Quand le courant ne porte qu'une
        # composition (especes inconnues des equations d'etat detenues), `To`
        # reste None -- elle n'est pas calculee, elle ne vaut donc pas zero.
        if str(fluid) in ('composition', 'mixture', 'solution'):
            self.To = None
        else:
            self.To = ThermoPropsSI('T', 'P', P_out, 'H', h_mix, fluid) - 273.15

        self.df = pd.DataFrame(
            {'Mixer': [self.Timestamp, fluid, len(active), round(F_tot, 5),
                       round(P_out / 1e5, 4),
                       None if self.To is None else round(self.To, 3)]},
            index=['Timestamp', 'fluid', 'nb_flux', 'F_totale_kgs',
                   'P_sortie_bar', 'T_sortie_degC'])
        # une ligne par entrée ACTIVE ; `df` ci-dessus est laissé tel quel
        rangs = [next(k for k, q in enumerate(self.Inlets, 1) if q is p) for p in active]
        self.df_inlets = pd.DataFrame(
            {'fluid': [p.fluid for p in active],
             'F_kgs': [p.F for p in active],
             'P_bar': [None if p.P is None else p.P / 1e5 for p in active],
             'h_kJkg': [None if p.h is None else p.h / 1e3 for p in active],
             'part_debit': [p.F / F_tot if F_tot else None for p in active]},
            index=['Inlet%d' % k for k in rangs])
