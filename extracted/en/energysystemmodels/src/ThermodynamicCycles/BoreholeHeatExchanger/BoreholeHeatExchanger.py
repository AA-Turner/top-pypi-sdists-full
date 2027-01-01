"""BoreholeHeatExchanger -- sonde geothermique verticale (echangeur sol/fluide).

Coeur du chauffage/rafraichissement geothermique (pompe a chaleur sur sondes) =
levier de decarbonation. Modele de reponse thermique du sol par la source
lineique infinie (Infinite Line Source, Kelvin), avec resistance de forage Rb et
temperature de penalite optionnelle pour un CHAMP de sondes.

Reference : Capozza, De Carli, Zarrella, "Design of borehole heat exchangers for
ground-source heat pumps", Energy and Buildings 55 (2012) 369-379 (revue ILS /
FLS / ICS et methodologie ASHRAE de penalite).

Source lineique infinie (ILS) -- reponse du sol a une source lineique q' (W/m) :
    dT(r, t) = q' / (4 pi lambda) * E1( r^2 / (4 alpha t) )
    E1 = integrale exponentielle ; long terme : E1(x) ~ -gamma - ln(x).
    T_paroi_forage = T_inf + dT(rb, t)
    T_fluide_moyen = T_paroi + q' * Rb            (Rb = resistance de forage m.K/W)
Convention : q' > 0 = chaleur INJECTEE dans le sol (mode rafraichissement) ;
q' < 0 = chaleur EXTRAITE (mode chauffage, PAC).

Champ de sondes (penalite) : superposition ILS de l'influence des NB-1 sondes
voisines a la distance B (Capozza Eq. 18, layout regulier simplifie).

Deux modes :
    - RATING : Q, longueur L, temps t -> temperatures paroi/fluide, T sortie.
    - SIZING : Q, temps t, limite de T fluide -> longueur L requise.

Convention Python (patron ThermodynamicCycles) :
    Inlet  = fluide caloporteur entrant (port_a, F > 0 ; eau ou eau glycolee)
    Outlet = fluide sortant

Option (07/12/2026) : ``load_history(Q_steps_W, durations_s)`` superpose des
creneaux de charge (Chiasson 2016 eq. 5.20) avec la meme reponse ILS ; le
calcul par defaut (``calculate``) est inchange.

VALIDATION (test/ThermodynamicCycles/BoreholeHeatExchanger/test_bhe_chiasson_2016.py, 07/12/2026)
---------------------------------------------------------------------------------------------
Chiasson, *Geothermal Heat Pump and Heat Engine Systems*, Wiley 2016
(`chiasson_2016`), ch. 5, relu dans le PDF : sonde de 100 m, diametre
125 mm, schiste k = 2,0 W/m.K, rho cp = 2 500 x 1 000, Tg = 15 C,
Rb = 0,100 m.K/W, extraction de 5 000 W.
* Ex. 5.1 (d) p. 150-151 : fluide moyen apres 50 h = 1,21 C publie ;
  la classe (ILS, E1 complete) rend 1,2006 C (-0,009 K ; le livre prend
  l'approximation logarithmique g = ln(H/2rb) + 1/2 ln(t/ts)). En
  dimensionnement (limite 1,21 C), la longueur retrouvee est 100,07 m.
* Ex. 5.2 p. 153 (-5 000 W pendant 25 h puis 0) : paroi = fluide = 13,62 C
  publie, 13,634 C par ``load_history`` (+0,014 K).
* Ex. 5.3 p. 153-154 (-5 000 W puis +5 000 W) : paroi 21,03 C et fluide
  26,03 C publies, 21,068 et 26,068 C (+0,04 K).
* **Limite declaree** -- Ex. 5.1 (b, c, e) : regime permanent a
  ts = H^2/(9 alpha) = 44 ans (Tf = -16,6 C, fonction g d'Eskilson) et
  transfert non purement radial au-dela de ts/10 = 4,4 ans. L'ILS n'a PAS de
  regime permanent : elle rend -16,59 C a t = ts (coincidence, non une
  validation) et continue de deriver ensuite ; au-dela de ~4,4 ans (defaut :
  10 ans) elle surestime la derive face a la source finie (FLS, non codee).
  Les Ex. 5.4-5.5 (calcul de Rb) ne s'appliquent pas : Rb est une entree.
* Scene PyqtSimulator « Sonde geothermique (Chiasson 2016 ex. 5.1) »
  (famille « 4 - Composants et utilites »), noeud 720 en dimensionnement.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite
from CoolProp.CoolProp import PropsSI
import math
import pandas as pd
from ThermodynamicCycles.recalcul import oublier, publier, refuser

_GAMMA = 0.5772156649   # constante d'Euler-Mascheroni


def E1(x):
    """Integrale exponentielle E1(x), x>0 -- PYTHON PUR (pas de scipy/OpenBLAS).

    Approximations Abramowitz & Stegun : 5.1.53 (0<x<=1, erreur < 2e-7) et 5.1.56
    (x>1, erreur < 5e-5). Reproduit scipy.special.exp1 au 1e-6 pres sur le domaine
    utile des sondes geothermiques.
    """
    if x <= 0:
        raise ValueError("E1 defini pour x>0")
    if x <= 1.0:
        a = (-0.57721566, 0.99999193, -0.24991055, 0.05519968, -0.00976004, 0.00107857)
        return -math.log(x) + sum(a[k] * x ** k for k in range(6))
    num = x * x + 2.334733 * x + 0.250621
    den = x * x + 3.330657 * x + 1.681534
    return math.exp(-x) / x * (num / den)


def ils_delta_T(q_lin, lam, alpha, r, t):
    """Reponse ILS (Kelvin) : dT du sol (K) a distance r, temps t. q_lin en W/m."""
    if t <= 0:
        return 0.0
    return q_lin / (4.0 * math.pi * lam) * E1(r * r / (4.0 * alpha * t))


class Object:
    INTERFACE = {'titre': 'Sonde géothermique verticale', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'lambda_ground', 'l': 'Conductivité du sol', 'u': 'W/(m·K)', 'defaut': 2.0}, {'k': 'alpha_ground', 'l': 'Diffusivité du sol', 'u': 'm²/s', 'defaut': 1e-06}, {'k': 'T_ground_degC', 'l': 'Température du sol non perturbé', 'u': '°C', 'defaut': 10.0}, {'k': 'borehole_radius_m', 'l': 'Rayon du forage', 'u': 'm', 'defaut': 0.055}, {'k': 'Rb', 'l': 'Résistance de forage', 'u': 'm·K/W', 'defaut': 0.1}, {'k': 'length_m', 'l': 'Longueur de sonde', 'u': 'm', 'defaut': 100.0}, {'k': 'Q_W', 'l': 'Puissance échangée (négative = extraction)', 'u': 'W', 'defaut': -5000.0}, {'k': 'n_boreholes', 'l': 'Nombre de sondes', 'u': '-', 'defaut': 1}, {'k': 'spacing_m', 'l': 'Distance entre sondes', 'u': 'm', 'defaut': 6.0}, {'k': 'T_fluid_limit_degC', 'l': 'Température limite du fluide (dimensionnement)', 'u': '°C', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'q_lin', 'l': 'Puissance linéique', 'u': 'W/m'}, {'k': 'T_wall_degC', 'l': 'Température de paroi du forage', 'u': '°C'}, {'k': 'T_fluid_mean_degC', 'l': 'Température moyenne du fluide', 'u': '°C'}, {'k': 'T_penalty_K', 'l': 'Pénalité de champ', 'u': 'K'}, {'k': 'To_degC', 'l': 'Température de sortie du fluide', 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()    # caloporteur
        self.Outlet = FluidPort()

        # --- Sol ---
        self.lambda_ground = 2.0       # conductivite W/(m.K)
        self.alpha_ground = 1.0e-6     # diffusivite m2/s
        self.T_ground_degC = 10.0      # temperature non perturbee T_inf

        # --- Forage ---
        self.borehole_radius_m = 0.055
        self.Rb = 0.10                 # resistance de forage m.K/W
        self.length_m = 100.0          # longueur (rating) ; calculee en sizing
        self.operating_time_s = 10 * 365 * 24 * 3600.0   # duree (defaut 10 ans)

        # --- Charge thermique (signe : +injection / -extraction) ---
        self.Q_W = -5000.0             # defaut : extraction 5 kW (chauffage)

        # --- Champ de sondes (optionnel) ---
        self.n_boreholes = 1
        self.spacing_m = 6.0           # distance entre sondes B

        # --- Mode SIZING : limite de temperature de fluide ---
        self.T_fluid_limit_degC = None  # si defini -> calcule length_m

        self.citations = [cite('chiasson_2016', chapter=5, page='150-154',
                               note='Ex. 5.1-5.3 : ILS, Rb, superposition eq. 5.20 (validation).')]

        # --- Sorties ---
        self.q_lin = None              # W/m
        self.T_wall_degC = None
        self.T_fluid_mean_degC = None
        self.T_penalty_K = None        # penalite de champ
        self.Ti_degC = None            # T fluide entree (donnee si Inlet.T, sinon deduite)
        self.To_degC = None            # T fluide sortie (calculee)
        self.df = []

    def _bracket(self, t):
        """Coefficient K tel que T_fluide_moyen = T_inf + q' * K (lineaire en q')."""
        rb = self.borehole_radius_m
        K = E1(rb * rb / (4.0 * self.alpha_ground * t)) / (4.0 * math.pi * self.lambda_ground) + self.Rb
        if self.n_boreholes > 1:
            K += (self.n_boreholes - 1) * (
                E1(self.spacing_m ** 2 / (4.0 * self.alpha_ground * t)) / (4.0 * math.pi * self.lambda_ground))
        return K

    def _penalty(self, q_lin, t):
        """Temperature de penalite d'un champ regulier (superposition ILS des voisines)."""
        if self.n_boreholes <= 1:
            return 0.0
        # approximation : chaque sonde subit l'influence des (NB-1) autres a ~B
        # (layout carre : moyenne des contributions ILS a la distance de maille)
        return (self.n_boreholes - 1) * ils_delta_T(
            q_lin, self.lambda_ground, self.alpha_ground, self.spacing_m, t)

    def load_history(self, Q_steps_W, durations_s):
        """Creneaux de charge superposes (Chiasson 2016 eq. 5.20, reponse ILS).

        ``Q_steps_W[i]`` (W, + injection / - extraction) s'applique pendant
        ``durations_s[i]`` (s). Rend ``(T_paroi, T_fluide_moyen)`` en C a la fin
        du dernier creneau : T_paroi = T_inf + somme (q_i - q_(i-1)) dT_ILS(t_fin
        - t_debut_i) ; T_fluide = T_paroi + q_n Rb (Rb en regime permanent,
        comme dans le livre). Sonde unique : un champ (n_boreholes > 1) est
        refuse. N'ecrit aucun attribut : ``calculate`` reste inchange.
        """
        if self.n_boreholes > 1:
            raise ValueError("load_history : sonde unique seulement (pas de penalite de champ)")
        if len(Q_steps_W) != len(durations_s) or not Q_steps_W:
            raise ValueError("load_history : autant de charges que de durees, au moins une")
        if any(d <= 0 for d in durations_s):
            raise ValueError("load_history : durees > 0")
        L = float(self.length_m)
        t_fin = float(sum(durations_s))
        T_wall = float(self.T_ground_degC)
        q_prec, t_debut = 0.0, 0.0
        for Q, d in zip(Q_steps_W, durations_s):
            q = float(Q) / L
            T_wall += ils_delta_T(q - q_prec, self.lambda_ground, self.alpha_ground,
                                  self.borehole_radius_m, t_fin - t_debut)
            q_prec, t_debut = q, t_debut + float(d)
        return T_wall, T_wall + q_prec * self.Rb

    def calculate(self):
        oublier(self)           # Ti_degC deduite au tour precedent (VB61)
        lam, alpha = self.lambda_ground, self.alpha_ground
        rb, t = self.borehole_radius_m, self.operating_time_s
        Tinf = self.T_ground_degC

        for nom in ('lambda_ground', 'alpha_ground', 'borehole_radius_m', 'operating_time_s') + (
                () if self.T_fluid_limit_degC is not None else ('length_m',)) + (
                ('spacing_m',) if self.n_boreholes > 1 else ()):
            if not getattr(self, nom) > 0:
                refuser(self, "BoreholeHeatExchanger : %s = %r, valeur > 0 attendue"
                        % (nom, getattr(self, nom)))
        if self.n_boreholes < 1 or self.Rb < 0:
            refuser(self, "BoreholeHeatExchanger : n_boreholes >= 1 et Rb >= 0 attendus, recu %r et %r"
                    % (self.n_boreholes, self.Rb))

        K = self._bracket(t)
        P = self.Inlet.P if self.Inlet.P is not None else 2e5
        inlet_driven = self.Inlet.T is not None and self.Inlet.F is not None and self.Inlet.F > 0

        if self.T_fluid_limit_degC is not None:
            # --- MODE SIZING : longueur requise pour tenir la limite de T fluide ---
            # T_limit - Tinf = (Q/L)*K  ->  L = Q*K/(T_limit - Tinf)
            ecart = self.T_fluid_limit_degC - Tinf
            if not self.Q_W * ecart > 0:
                refuser(self, "BoreholeHeatExchanger : limite de fluide T_fluid_limit_degC = %g degC "
                        "incompatible avec Q_W = %g W et un sol a %g degC. Extraction (Q_W < 0) : "
                        "limite sous la temperature du sol ; injection (Q_W > 0) : au-dessus."
                        % (self.T_fluid_limit_degC, self.Q_W, Tinf))
            self.length_m = self.Q_W * K / ecart
        elif inlet_driven:
            # --- MODE SIMULATION (pilote par l'Inlet) : Q deduit de T_entree ---
            # ILS lineaire en Q : T_in - Tinf = Q*[1/(2 m cp) + K/L]  ->  Q direct.
            publier(self, 'Ti_degC', self.Inlet.T - 273.15)
            cp = PropsSI('C', 'T', self.Inlet.T, 'P', P, self.Inlet.fluid)
            self.Q_W = (self.Ti_degC - Tinf) / (1.0 / (2.0 * self.Inlet.F * cp) + K / self.length_m)

        L = self.length_m
        self.q_lin = self.Q_W / L
        self.T_penalty_K = self._penalty(self.q_lin, t)
        self.T_wall_degC = Tinf + ils_delta_T(self.q_lin, lam, alpha, rb, t) + self.T_penalty_K
        self.T_fluid_mean_degC = self.T_wall_degC + self.q_lin * self.Rb

        # --- Ports : Outlet calcule (Inlet = frontiere, jamais ecrite) ---
        self.Outlet.fluid = self.Inlet.fluid
        self.Outlet.F = self.Inlet.F
        self.Outlet.P = self.Inlet.P
        if self.Inlet.F is not None and self.Inlet.F > 0:
            cp = PropsSI('C', 'T', self.T_fluid_mean_degC + 273.15, 'P', P, self.Inlet.fluid)
            dT_fluid = self.Q_W / (self.Inlet.F * cp)   # >0 injection : le fluide se refroidit
            if self.Ti_degC is None:
                publier(self, 'Ti_degC', self.T_fluid_mean_degC + dT_fluid / 2.0)
            self.To_degC = self.Ti_degC - dT_fluid
            self.Outlet.h = PropsSI('H', 'T', self.To_degC + 273.15, 'P', P, self.Outlet.fluid)
        else:
            publier(self, 'Ti_degC', self.T_fluid_mean_degC)
            self.To_degC = self.T_fluid_mean_degC

        self.df = pd.DataFrame(
            {'BoreholeHeatExchanger': [
                self.Timestamp,
                round(self.Q_W / 1000.0, 3),
                round(L, 2),
                round(self.q_lin, 3),
                round(self.operating_time_s / (365 * 24 * 3600.0), 3),
                round(Tinf, 2),
                round(self.T_wall_degC, 3),
                round(self.T_fluid_mean_degC, 3),
                round(self.Ti_degC, 3),
                round(self.To_degC, 3),
                round(self.T_penalty_K, 3),
                self.n_boreholes,
            ]},
            index=['Timestamp', 'Q_kW', 'Longueur_m', 'q_lineique_W_m', 'Duree_ans',
                   'T_sol_degC', 'T_paroi_degC', 'T_fluide_moyen_degC',
                   'T_fluide_entree_degC', 'T_fluide_sortie_degC', 'T_penalite_K', 'Nb_sondes'])
