"""FlashTankDynamique -- ballon (ou reservoir) rigide a etats internes.

MODELE PHYSIQUE (troisieme classe, cf. regle Zoheir du 2026-12-02) :
    * DESIGN        : ``steam_line_sizing``, ``AirCoolerDesignHEX`` (besoin -> materiel) ;
    * CONSIGNE      : ``FlashTank`` (P/T imposee -> bilans, STATIQUE, inchange) ;
    * PHYSIQUE      : **cette classe** (materiel V -> etat M, U).

Pourquoi un modele dynamique
----------------------------
Un ballon n'est pas un simple melangeur : c'est un volume V ferme dont la
pression monte ou descend selon ce qui entre, ce qui sort et ce qu'on y
apporte. Un modele statique a pression imposee ne peut donc pas repondre a
« quel volume pour amortir cet appel ? », ni a « en combien de temps la
pression retombe ? ». Le modele ci-dessous suit la masse M et l'energie
interne U du contenu (continuite + premier principe pour un volume de
controle rigide), puis en deduit l'etat (P, T, titre, niveau) par CoolProp.
C'est la formulation des exercices de Moran 2003 sect. 4.3 (exemple 4.3
p. 73, probleme 4.13 p. 92), dont on reprend les valeurs comme cas de
controle dans les tests.

Equations (volume rigide V, pas de temps dt)
-------------------------------------------
    dM/dt = somme(m_e) - somme(m_s)                     (continuite)
    dU/dt = somme(m_e h_e) - somme(m_s h_s) + Q         (1er principe)
    etat  = f(M, U, V)  ->  v = V/M, u = U/M  (CoolProp : D et U)

    M(t+dt) = M + dt dM/dt
    U(t+dt) = U + dt dU/dt
    P, T, x, niveau = CoolProp(D = M/V, U = U/M, fluide)

Les enthalpies d'entree sont prises a l'etat amont fourni ; les enthalpies
de sortie a l'etat du ballon **au debut du pas** (schema explicite, stable
tant que dt reste petit devant le temps de sejour V rho / mdot). Le residu
du bilan est expose par ``bilan_energie_W`` : c'est lui qui dit si dt est
assez fin, il n'est jamais masque.

Ce que la classe ne fait pas
----------------------------
* Pas de nouveau ballon pour l'air comprime : ``FlashTank`` (mode consigne)
  reste le defaut des scenes ; cette classe est le modele physique optionnel.
* Pas de donnee constructeur inventee : V, le debit et dt sont des
  **entrees** (aucun defaut « plausible »).
* Mode AIR HUMIDE (``humid_air=True``, 02/12/2026) : etats M_air sec, M_eau,
  U ; air sec = melange N2/O2/Ar (reference coherente avec FluidPort.humid_air :
  l'air pseudo-pur 'Air' de CoolProp en differe de 110-124 kJ/kg) ; vapeur
  plafonnee a la saturation, surplus = condensat au fond (purge ``Drain``) ;
  T resolue sur U ; paroi IMPLICITE Q = UA (T_amb - T) (stable pour tout UA).
  LIMITE MESUREE : chaque ecriture de pression d'un FluidPort d'air humide
  recalcule ses proprietes par des flashs de melange au point de rosee
  (~0,2 s chacun) -- ~1 s par pas ; la physique seule coute 0,14 s.

Soutirages (corrige le 02/12/2026) : ``Outlet`` en HAUT (vapeur saturee
h_g si le contenu est diphasique), ``Drain`` en BAS (liquide sature h_l :
purge) ; debits IMPOSES par l'aval ; ports renseignes (fluide, P, h) a
l'etat de fin de pas. Monophasique : enthalpie du contenu.
``Drain.F`` (10/12/2026) : ecrit, c'est la capacite de purge ; apres
``calculate``, c'est le debit evacue (``purge_flow``). En air humide il est
limite au condensat present ; le port publiait la capacite. La capacite reste
lisible dans ``Drain.capacite``.

VALIDATION (test/ThermodynamicCycles/FlashTank/test_flash_tank_dynamique.py)
--------------------------------------------------------------------------
* Moran 2003 sect. 4.3, exemple 4.3 p. 73 : reservoir rigide de 10 ft3,
  vapeur saturee a 212 degF agitee (W = -31,4 Btu) : u2 = 1161,6 Btu/lb et
  p2 = 20 lbf/in2 retrouves a 2e-3 (200 pas) ; residu de bilan < 5 % de la
  puissance apportee a chaque pas.
* Probleme 4.13 p. 92 (5 kg, 20 bar, x = 0,5) : masse, titre et pression
  initiaux a 1e-6 ; chauffage jusqu'a la vapeur saturee.
* Air humide (test_flash_tank_dynamique_air_humide.py) : Atlas Copco,
  *Compressed Air Manual* 2015, § 5.6 p. 120 -- reservoir de 8,696 m3, 200 l/s
  d'air libre pendant 40 s : chute de 0,92 bar retrouvee a 1,5 % (paroi tres
  conductrice = hypothese isotherme de la formule) ; condensation par
  refroidissement (40 -> 20 degC, 8 bar) contre ASHRAE (HAPropsSI) a 3 % ;
  purge : seul le condensat present est evacue, eau conservee a 1e-12 ;
  ``Drain.F`` = variation de la masse d'eau / dt a chaque pas.
* Soutirages diphasiques (02/12/2026) : vapeur au haut h_g, liquide au bas
  h_l (CoolProp) ; bilan de masse exact ; debit entrant sans h refuse.

References
----------
* Moran 2003, *Introduction to Thermal Systems Engineering*, sect. 4.3 :
  exemple 4.3 p. 73 (reservoir rigide 10 ft3, vapeur saturee a 212 degF,
  agitation jusqu'a 20 lbf/in2 : T2 et W tabules) et probleme 4.13 p. 92
  (5 kg d'eau, 20 bar, x = 50 % -> volume du reservoir, pression finale).
* CoolProp (``PropsSI``) pour l'etat (D, U) : aucune table interne.
"""

from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort


class EtatHorsDomaineError(ValueError):
    """Etat (M, U, V) hors du domaine CoolProp : l'appelant doit reduire dt."""


class PortPurge(FluidPort):
    """Port de purge : ``F`` ecrit = capacite demandee, ``F`` lu apres le calcul =
    debit reellement evacue.

    La capacite est gardee a part : elle sert a tous les pas suivants, jusqu'a
    la prochaine ecriture de ``F`` (meme a une valeur egale au debit publie,
    ex. ``F = 0`` pour fermer une purge qui n'evacuait rien)."""

    capacite = None              # kg/s, derniere valeur demandee

    @property
    def _F(self):
        return self.__dict__.get('_F')

    @_F.setter
    def _F(self, valeur):        # ecrit directement par set_composition, set_mixture...
        self.__dict__['_F'] = valeur
        self.capacite = valeur

    @property
    def F(self):
        return self._F

    @F.setter
    def F(self, valeur):
        self.capacite = valeur
        FluidPort.F.fset(self, valeur)

    def publier(self, debit):
        """Debit evacue pendant le pas, sans toucher a la capacite."""
        self.__dict__['_F'] = debit


class Object:
    """Ballon rigide a etats internes (masse M, energie interne U)."""

    INTERFACE = {
        'titre': 'Ballon de détente / réservoir dynamique',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'V', 'l': 'Volume interne', 'u': 'm3', 'defaut': 1.0},
            {'k': 'fluid', 'l': 'Fluide du contenu', 'u': '-', 'defaut': 'water'},
            {'k': 'dt', 'l': 'Pas de temps', 'u': 's', 'defaut': 10.0},
            {'k': 'P0', 'l': 'Pression initiale', 'u': 'Pa', 'defaut': 300000.0},
            {'k': 'T0', 'l': 'Température initiale', 'u': 'K', 'defaut': None},
            {'k': 'x0', 'l': 'Titre initial', 'u': '-', 'defaut': 0.05},
            {'k': 'Chaleur', 'l': 'Puissance thermique reçue', 'u': 'W', 'defaut': None},
            {'k': 'UA_paroi', 'l': "Coefficient d'échange de la paroi (None = adiabatique)", 'u': 'W/K', 'defaut': None},
            {'k': 'T_amb', 'l': 'Température ambiante', 'u': 'K', 'defaut': None},
        ],
        'choix': [
            {'k': 'humid_air', 'l': 'Contenu en air humide', 'options': [False, True], 'defaut': False},
        ],
        'resultats': [
            {'k': 'P', 'l': 'Pression', 'u': 'Pa'},
            {'k': 'T', 'l': 'Température', 'u': 'K'},
            {'k': 'M', 'l': 'Masse contenue', 'u': 'kg'},
            {'k': 'x', 'l': 'Titre massique', 'u': '-'},
            {'k': 'niveau', 'l': 'Fraction de volume en liquide', 'u': '-'},
            {'k': 'purge_flow', 'l': 'Débit purgé', 'u': 'kg/s'},
            {'k': 'Q_W', 'l': 'Puissance thermique reçue', 'u': 'W'},
            {'k': 'dPdt', 'l': 'Vitesse de montée en pression', 'u': 'Pa/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()      # soutirage HAUT (vapeur / gaz)
        # soutirage BAS (purge) : F ecrit = capacite, F lu = debit evacue
        self.Drain = PortPurge()
        self.purge_flow = None         # kg/s evacues pendant le dernier pas (= Drain.F)
        self.Chaleur = None          # puissance thermique recue (W), None = 0
        # --- echange par la paroi (option, 02/12/2026) : Q += UA (T_amb - T) ---
        self.UA_paroi = None         # W/K ; None = paroi adiabatique
        self.T_amb = None            # K
        # --- mode AIR HUMIDE (reservoir d'air comprime, 02/12/2026) ---
        # air sec = melange N2/O2/Ar (meme reference que FluidPort.humid_air) ;
        # eau = 'Water' (vapeur plafonnee a la saturation, surplus = liquide).
        self.humid_air = False
        self.RH0 = None              # humidite relative initiale (0-1)
        self.Ma = None               # kg d'air sec
        self.Mw = None               # kg d'eau (vapeur + liquide)
        self.M_liquide = None        # kg de condensat au fond

        # --- donnees de conception (ENTREES, aucun defaut) ---
        self.V = None                # volume interne (m3)
        self.fluid = None            # fluide du contenu ('Water', ...)
        self.dt = None               # pas de temps (s)

        # --- etat initial (ENTREES) : M0 et U0, ou (P0, T0) ou (P0, x0) ---
        self.M0 = None
        self.U0 = None
        self.P0 = None
        self.T0 = None
        self.x0 = None

        # --- etat courant (sorties) ---
        self.M = None                # kg
        self.U = None                # J (energie interne totale)
        self.P = None                # Pa
        self.T = None                # K
        self.x = None                # titre massique (None si monophasique)
        self.rho = None              # kg/m3
        self.u = None                # J/kg
        self.niveau = None           # fraction de volume en liquide (0..1)

        # --- bilans du dernier pas (sorties) ---
        self.dM = None               # kg
        self.dU = None               # J
        self.mdot_in = None          # kg/s
        self.mdot_out = None         # kg/s
        self.Q_W = None              # W
        self.bilan_energie_W = None  # residu du bilan (W), pour le diagnostic
        self.dPdt = None             # Pa/s

    # ------------------------------------------------------------------
    # initialisation
    # ------------------------------------------------------------------
    def _initialiser(self):
        """Fixe (M0, U0) depuis M0/U0, ou depuis (P0, T0), ou (P0, x0)."""
        if self.V is None or self.V <= 0:
            raise ValueError("FlashTankDynamique : volume V (m3) requis et > 0.")
        if self.fluid is None:
            raise ValueError("FlashTankDynamique : fluide requis.")
        if self.dt is None or self.dt <= 0:
            raise ValueError("FlashTankDynamique : pas de temps dt (s) requis et > 0.")
        if self.M0 is not None and self.U0 is not None:
            return                      # etat deja fixe par (M, U)
        if self.P0 is None:
            raise ValueError("FlashTankDynamique : etat initial requis "
                             "(M0 et U0, ou P0 avec T0 ou x0).")
        if self.T0 is not None:
            rho = PropsSI('D', 'P', self.P0, 'T', self.T0, self.fluid)
            u = PropsSI('U', 'P', self.P0, 'T', self.T0, self.fluid)
        elif self.x0 is not None:
            if not 0.0 <= self.x0 <= 1.0:
                raise ValueError("FlashTankDynamique : x0 doit etre dans [0, 1].")
            rho = PropsSI('D', 'P', self.P0, 'Q', self.x0, self.fluid)
            u = PropsSI('U', 'P', self.P0, 'Q', self.x0, self.fluid)
        else:
            raise ValueError("FlashTankDynamique : avec P0, il faut T0 "
                             "(monophasique) ou x0 (diphasique).")
        self.M0 = rho * self.V
        self.U0 = u * self.M0

    # ------------------------------------------------------------------
    def _etat(self, M, U):
        """Etat (P, T, rho, u, x, niveau) pour (M, U) dans le volume V."""
        if M <= 0:
            raise EtatHorsDomaineError(
                "FlashTankDynamique : masse nulle ou negative (ballon vide).")
        rho = M / self.V
        u = U / M
        try:
            P = PropsSI('P', 'D', rho, 'U', u, self.fluid)
            T = PropsSI('T', 'D', rho, 'U', u, self.fluid)
            rho_l = PropsSI('D', 'P', P, 'Q', 0, self.fluid)
            rho_v = PropsSI('D', 'P', P, 'Q', 1, self.fluid)
        except (ValueError, RuntimeError) as err:
            raise EtatHorsDomaineError(
                "FlashTankDynamique : etat (M=%.6g kg, U=%.6g J) hors domaine "
                "CoolProp pour %s (reduire dt ?) : %s" % (M, U, self.fluid, err))

        # titre massique : uniquement si reellement diphasique
        x = None
        try:
            q = PropsSI('Q', 'D', rho, 'U', u, self.fluid)
            if q is not None and 0.0 <= q <= 1.0:
                x = q
        except (ValueError, RuntimeError):
            x = None

        # niveau : fraction du volume occupee par la phase liquide
        # (v = vf + x (vg - vf) ; volume liquide = M (1 - x) vf)
        niveau = None
        if x is not None and rho_l > rho_v:
            v = 1.0 / rho
            vf = 1.0 / rho_l
            if v > 0:
                niveau = max(0.0, min(1.0, (1.0 - x) * vf / v))
        return P, T, rho, u, x, niveau

    # ------------------------------------------------------------------
    def _q_paroi(self, T):
        if self.UA_paroi is None:
            return 0.0
        if self.T_amb is None:
            raise ValueError("FlashTankDynamique : T_amb requise avec UA_paroi.")
        return self.UA_paroi * (self.T_amb - T)

    # ------------------------------------------------------------------
    # MODE AIR HUMIDE
    # ------------------------------------------------------------------
    def _etats_coolprop(self):
        """AbstractState CoolProp crees UNE fois (air sec N2/O2/Ar, eau) : meme
        modele que PropsSI, sans re-analyse de la chaine de fluide a chaque
        appel (le mode humide fait des milliers d'appels)."""
        if getattr(self, '_as_sec', None) is None:
            import CoolProp.CoolProp as CP
            from ThermodynamicCycles.FluidPort import humid_air as HA
            self._as_sec = CP.AbstractState('HEOS', 'Nitrogen&Oxygen&Argon')
            self._as_sec.set_mole_fractions([HA.Y_DRY['Nitrogen'], HA.Y_DRY['Oxygen'],
                                             HA.Y_DRY['Argon']])
            self._as_eau = CP.AbstractState('HEOS', 'Water')
        return self._as_sec, self._as_eau

    def _humide_etat(self, Ma, Mw, T):
        """Etat a T : (U, P, p_a, p_v, M_v, M_l, h_gaz, h_liq, rho_a, rho_v)."""
        import CoolProp.CoolProp as CP
        sec, eau = self._etats_coolprop()
        eau.update(CP.QT_INPUTS, 0.0, T)
        rho_l, u_l, h_l = eau.rhomass(), eau.umass(), eau.hmass()
        eau.update(CP.QT_INPUTS, 1.0, T)
        rho_vs, u_vs, h_vs, p_sat = eau.rhomass(), eau.umass(), eau.hmass(), eau.p()
        # vapeur plafonnee a la saturation dans le volume gazeux V - M_l/rho_l
        M_v_sat = rho_vs * (self.V - Mw / rho_l) / (1.0 - rho_vs / rho_l)
        M_v = min(Mw, M_v_sat)
        M_l = Mw - M_v
        V_g = self.V - M_l / rho_l
        rho_a = Ma / V_g
        sec.update(CP.DmassT_INPUTS, rho_a, T)
        u_a, p_a, h_a = sec.umass(), sec.p(), sec.hmass()
        if M_l > 0.0:
            u_v, h_v, p_v, rho_v = u_vs, h_vs, p_sat, rho_vs
        elif M_v > 0.0:
            rho_v = M_v / V_g
            eau.update(CP.DmassT_INPUTS, rho_v, T)
            u_v, h_v, p_v = eau.umass(), eau.hmass(), eau.p()
        else:
            rho_v, u_v, h_v, p_v = 0.0, 0.0, 0.0, 0.0
        U = Ma * u_a + M_v * u_v + M_l * u_l
        h_gaz = (Ma * h_a + M_v * h_v) / (Ma + M_v)
        return U, p_a + p_v, p_a, p_v, M_v, M_l, h_gaz, h_l, rho_a, rho_v

    def _humide_resoudre(self, Ma, Mw, U, T_guess, UAdt=0.0, T_amb=None):
        """T de fin de pas : U(T) = U + UA dt (T_amb - T) (paroi IMPLICITE,
        stable quel que soit UA)."""
        from scipy.optimize import brentq
        if UAdt:
            f = lambda T: self._humide_etat(Ma, Mw, T)[0] - (U + UAdt * (T_amb - T))
        else:
            f = lambda T: self._humide_etat(Ma, Mw, T)[0] - U
        a, b = max(250.0, T_guess - 30.0), min(600.0, T_guess + 30.0)
        while f(a) > 0 and a > 200.0:
            a -= 20.0
        while f(b) < 0 and b < 800.0:
            b += 20.0
        T = brentq(f, a, b, xtol=1e-9)
        return T, self._humide_etat(Ma, Mw, T)

    def _humide_calculer(self):
        """Pas de temps du mode air humide (memes bilans, deux especes)."""
        from ThermodynamicCycles.FluidPort import humid_air as HA
        if self.V is None or self.V <= 0 or self.dt is None or self.dt <= 0:
            raise ValueError("FlashTankDynamique (air humide) : V et dt requis et > 0.")
        if self.Ma is None:
            if None in (self.P0, self.T0, self.RH0):
                raise ValueError("FlashTankDynamique (air humide) : P0, T0 et RH0 requis.")
            sec = HA.humid_air_fluid(0.0)
            p_v = self.RH0 * PropsSI('P', 'T', self.T0, 'Q', 1, 'Water')
            self.Ma = PropsSI('D', 'T', self.T0, 'P', self.P0 - p_v, sec) * self.V
            if self.RH0 >= 1.0:              # vapeur saturee (P = p_sat : D(T, P) ambigu)
                self.Mw = PropsSI('D', 'T', self.T0, 'Q', 1, 'Water') * self.V
            elif p_v > 0:
                self.Mw = PropsSI('D', 'T', self.T0, 'P', p_v, 'Water') * self.V
            else:
                self.Mw = 0.0
            self.T = self.T0
            st = self._humide_etat(self.Ma, self.Mw, self.T)
            self.U, self.P = st[0], st[1]
            self._humide_publier(st)
        T_debut, P_debut = self.T, self.P
        _, _, _, _, M_v, M_l, h_gaz, h_liq, _, _ = self._humide_etat(self.Ma, self.Mw, T_debut)
        F_e = self.Inlet.F or 0.0
        F_s = self.Outlet.F or 0.0
        F_p = self.Drain.capacite or 0.0
        if F_e > 0 and self.Inlet.h is None:
            raise ValueError("FlashTankDynamique : Inlet debite sans enthalpie (h = None)")
        if F_e > 0:
            x_e = HA.x_water_from_fluid(self.Inlet.fluid)
            if x_e is None:
                raise ValueError("FlashTankDynamique (air humide) : Inlet doit etre un "
                                 "air humide de FluidPort.humid_air")
            W_e = HA.W_from_x_water(x_e)
            Ma_e, Mw_e = F_e / (1.0 + W_e), F_e * W_e / (1.0 + W_e)
        else:
            Ma_e = Mw_e = 0.0
        w_v_gaz = M_v / (self.Ma + M_v)
        F_p = min(F_p, M_l / self.dt)            # on ne purge que le condensat present
        Q = self.Chaleur or 0.0                  # paroi : implicite, ajoutee a la resolution
        dMa = (Ma_e - F_s * (1.0 - w_v_gaz)) * self.dt
        dMw = (Mw_e - F_s * w_v_gaz - F_p) * self.dt
        dU = (F_e * (self.Inlet.h if F_e > 0 else 0.0) - F_s * h_gaz - F_p * h_liq + Q) * self.dt
        self.Ma += dMa
        self.Mw += dMw
        if self.Ma <= 0:
            raise EtatHorsDomaineError("FlashTankDynamique : reservoir vide d'air (reduire dt ?)")
        UAdt = 0.0
        if self.UA_paroi is not None:
            self._q_paroi(T_debut)               # controle de T_amb
            UAdt = self.UA_paroi * self.dt
        self.T, st = self._humide_resoudre(self.Ma, self.Mw, self.U + dU, T_debut,
                                           UAdt, self.T_amb)
        Q_paroi = UAdt / self.dt * (self.T_amb - self.T) if UAdt else 0.0
        dU += Q_paroi * self.dt
        self.U = st[0]
        self.P = st[1]
        self.mdot_in, self.mdot_out, self.Q_W = F_e, F_s + F_p, Q + Q_paroi
        self.dM, self.dU = dMa + dMw, dU
        self.dPdt = (self.P - P_debut) / self.dt
        self.purge_flow = F_p
        self.Drain.publier(F_p)          # avant P : son ecriture previent l'aval
        self._humide_publier(st)
        return self

    def _humide_publier(self, st):
        from ThermodynamicCycles.FluidPort import humid_air as HA
        _, P, p_a, p_v, M_v, M_l, h_gaz, h_liq, _, _ = st
        self.M = self.Ma + self.Mw
        self.M_liquide = M_l
        self.niveau = None
        x_gaz = (M_v / PropsSI('M', 'Water')) / (M_v / PropsSI('M', 'Water') + self.Ma / HA.M_DRY)
        self.Outlet.fluid, self.Outlet.P, self.Outlet.h = HA.humid_air_fluid(x_gaz), P, h_gaz
        self.Drain.fluid, self.Drain.P, self.Drain.h = 'Water', P, h_liq

    # ------------------------------------------------------------------
    def calculate(self):
        """Avance d'un pas de temps et expose l'etat et les bilans."""
        if self.humid_air:
            return self._humide_calculer()
        self._initialiser()
        if self.M is None:
            self.M, self.U = self.M0, self.U0
            # etat initial : necessaire pour l'enthalpie de sortie du 1er pas
            (self.P, self.T, self.rho, self.u,
             self.x, self.niveau) = self._etat(self.M, self.U)
        P_debut = self.P

        # --- debits et enthalpies ---
        F_e = self.Inlet.F if self.Inlet.F is not None else 0.0
        h_e = self.Inlet.h
        if F_e > 0 and h_e is None:
            # invariant n. 2 (corrige le 02/12/2026) : un debit entrant sans
            # enthalpie etait compte a l'enthalpie du ballon, en silence
            raise ValueError("FlashTankDynamique : Inlet debite %.6g kg/s sans "
                             "enthalpie (h = None)" % F_e)
        F_s = self.Outlet.F if self.Outlet.F is not None else 0.0
        F_p = self.Drain.capacite if self.Drain.capacite is not None else 0.0

        # enthalpies de soutirage a l'etat du ballon en DEBUT de pas (schema
        # explicite). DIPHASIQUE (corrige le 02/12/2026) : le haut livre la
        # vapeur saturee (h_g), le bas le liquide sature (h_l) -- et non le
        # melange moyen ; MONOPHASIQUE : enthalpie du contenu.
        h_ballon = self.u + self.P / self.rho
        h_haut, h_bas = self._enthalpies_soutirage(h_ballon)
        Q = (self.Chaleur if self.Chaleur is not None else 0.0) + self._q_paroi(self.T)

        # --- bilans ---
        self.mdot_in = float(F_e)
        self.mdot_out = float(F_s + F_p)
        self.Q_W = float(Q)
        self.dM = float(F_e - F_s - F_p) * self.dt
        self.dU = float(F_e * (h_e if F_e > 0 else 0.0)
                        - F_s * h_haut - F_p * h_bas + Q) * self.dt

        M_new = self.M + self.dM
        U_new = self.U + self.dU
        P_new, T_new, rho_new, u_new, x_new, niv_new = self._etat(M_new, U_new)

        self.M, self.U = M_new, U_new
        self.P, self.T, self.rho, self.u = P_new, T_new, rho_new, u_new
        self.x, self.niveau = x_new, niv_new
        # --- residu du bilan (W) : soutirages evalues en FIN de pas ; l'ecart
        # au schema explicite dit si dt est assez fin (jamais masque) ---
        h_haut_new, h_bas_new = self._enthalpies_soutirage(u_new + P_new / rho_new)
        self.bilan_energie_W = float(
            self.dU / self.dt
            - ((F_e * h_e if F_e > 0 else 0.0) - F_s * h_haut_new - F_p * h_bas_new + Q))
        self.dPdt = (P_new - P_debut) / self.dt
        # --- ports (etat de fin de pas ; debit avant P, qui previent l'aval) ---
        self.purge_flow = F_p
        self.Drain.publier(F_p)
        for port, h in ((self.Outlet, h_haut_new), (self.Drain, h_bas_new)):
            port.fluid, port.P, port.h = self.fluid, P_new, h
        return self

    def _enthalpies_soutirage(self, h_ballon):
        """(h haut, h bas) : vapeur et liquide satures si le contenu est
        diphasique, sinon l'enthalpie du contenu pour les deux."""
        if self.x is not None and 0.0 < self.x < 1.0:
            return (PropsSI('H', 'P', self.P, 'Q', 1, self.fluid),
                    PropsSI('H', 'P', self.P, 'Q', 0, self.fluid))
        return h_ballon, h_ballon

    # ------------------------------------------------------------------
    def avancer(self, dt=None):
        """Enchaine des pas jusqu'a couvrir ``dt`` (s) ; renvoie le nombre de pas.

        Le pas ``self.dt`` est conserve : on repete ``calculate`` autant de
        fois que necessaire (aucune modification de dt).
        """
        if dt is None:
            self.calculate()
            return 1
        n = max(1, int(round(float(dt) / self.dt)))
        for _ in range(n):
            self.calculate()
        return n


