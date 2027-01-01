"""StratifiedStorageTank — ballon de stockage d'eau chaude stratifié.

Traduction Python du modele Modelica `StratifiedStorageTank.mo`
(2 entrees / 2 sorties, N couches, convection upwind + conduction + pertes
ambiantes). Integration temporelle explicite (Euler) avec sous-pas pour
garantir la stabilite du terme diffusif/advectif sur un pas global self.t.

Convention des connecteurs (FluidPort)
--------------------------------------
- port_cold_a : entree froide (bas)        F > 0 si entrante
- port_hot_a  : entree chaude (haut)       F > 0 si entrante
- port_hot_b  : sortie chaude (haut)       F > 0 si sortante
- port_cold_b : sortie froide (bas)        F > 0 si sortante

Bilan masse a volume constant (a respecter par l'utilisateur) :
    F_cold_a + F_hot_a = F_cold_b + F_hot_b

Horodatage et quasi-dynamique
-----------------------------
`Timestamp` n'est pas une decoration : c'est l'horloge de simulation qui permet
de chainer des modeles STATIQUES autour d'un modele a STOCKAGE comme celui-ci.
L'appelant l'impose AVANT chaque `calculate()` (le noeud PyqtSimulator y ecrit
le temps simule ecoule, et l'avance ensuite de `self.t`) ; le modele le respecte
et se contente de l'horodater lui-meme quand personne ne l'a fait -- convention
commune `ThermodynamicCycles/results_frame.py`.

Conduction entre couches -- CORRIGE le 09/12/2026 (demande de la loop doc -fr)
---------------------------------------------------------------------------
L'ancien calcul donnait a l'interface haute deux conductances differentes :
lambda.S/Hstr_1 cote couche 1, lambda.S/Hstr cote couche 2 (idem en bas). Le
flux recu par l'une n'etait pas celui cede par l'autre : U = 0, sans debit,
profil stratifie 60 -> 15 degC, le ballon gagnait +1,85 kWh en 48 h, sans
aucun apport. ``conduction_model`` :

* ``'conservatif'`` (defaut) : une conductance unique par interface,
  lambda.S / d, d = distance entre les centres des deux couches
  ((H_i + H_i+1)/2) ; le flux est antisymetrique, l'energie est conservee
  au rond pres ;
* ``'legacy'`` : l'ancien calcul, pour rejouer une scene anterieure.

Limite connue, non traitee : pas de melange d'inversion (couche chaude
sous une froide).
Test : test/ThermodynamicCycles/test_stratified_tank_conservation.py.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import stamp
import pandas as pd
import math
import logging

logger = logging.getLogger(__name__)


class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Ballon de stockage stratifié (N couches)',
        'entrees': ['port_cold_a', 'port_hot_a'], 'sorties': ['port_cold_b', 'port_hot_b'],
        'parametres': [
            {'k': 'Hball', 'l': 'Hauteur du ballon', 'u': 'm', 'defaut': 2.0},
            {'k': 'Dball', 'l': 'Diamètre du ballon', 'u': 'm', 'defaut': 1.78412396043743},
            {'k': 'N', 'l': 'Nombre de couches', 'u': '-', 'defaut': 10},
            {'k': 'U', 'l': 'Coefficient global de transmission', 'u': 'W/m2/K', 'defaut': 1.0},
            {'k': 'Tamb_degC', 'l': 'Température ambiante', 'u': '°C', 'defaut': 12.0},
            {'k': 'Tinit_degC', 'l': 'Température initiale uniforme', 'u': '°C', 'defaut': 12.0},
            {'k': 't', 'l': 'Pas de temps', 'u': 's', 'defaut': 3600},
            {'k': 'n_substeps', 'l': 'Sous-pas (Euler explicite)', 'u': '-', 'defaut': 100},
        ],
        'choix': [{'k': 'conduction_model', 'l': 'Modèle de conduction', 'options': ['conservatif', 'legacy'], 'defaut': 'conservatif'}],
        'resultats': [{'k': 'T', 'l': 'Températures des couches', 'u': 'K'}],
    }
    # Contrat des paramètres que les intégrations (dont PyqtSimulator) peuvent
    # proposer à l'utilisateur. Les autres attributs sont des constantes ou
    # des valeurs géométriques calculées par le modèle.
    CONFIGURABLE_INPUTS = (
        'Hball', 'Dball', 'N', 'U', 'Tamb_degC', 'Tinit_degC', 't',
        'n_substeps',
    )

    def __init__(self):
        self.Timestamp = None

        # Connecteurs (convention Modelica : _a = inlet, _b = outlet)
        self.port_cold_a = FluidPort()
        self.port_cold_b = FluidPort()
        self.port_hot_a = FluidPort()
        self.port_hot_b = FluidPort()

        # ---- Geometrie ----
        self.Hball = 2.0                    # hauteur ballon (m)
        self.Dball = 1.78412396043743       # diametre ballon (m)
        self.N = 10                         # nombre de couches
        self.Hstr_1 = None                  # hauteur couche 1 (top), defaut 2*Hball/N
        self.Hstr_N = None                  # hauteur couche N (bottom), defaut 2*Hball/N

        # ---- Parametres physiques ----
        self.rho = 1000.0                   # masse volumique eau (kg/m3)
        self.C = 4192.22                    # chaleur massique eau (J/kg/K)
        self.U = 1.0                        # coefficient global de transmission (W/m2/K)
        self.lamda = 0.62                   # conductivite thermique eau (W/m/K)
        self.Tamb_degC = 12.0               # temperature ambiante (degC)
        self.Tinit_degC = 12.0              # temperature initiale uniforme (degC)

        # ---- Pas de temps & integration ----
        self.t = 3600                       # pas de temps global (s)
        self.n_substeps = 100               # sous-pas Euler explicite
        self.conduction_model = 'conservatif'  # 'conservatif' | 'legacy' (avant le 09/12/2026)

        # ---- Etat interne ----
        self.T = None                       # vecteur temperatures couches (K)
        self.T_degC = None                  # idem en degC
        self._Tinit_K_const = None          # Tinit fixe pour Delta_u (style Modelica)
        self._initialized = False

        # ---- Geometrie calculee ----
        self.V = None
        self.Vstr_1 = None
        self.Vstr_N = None
        self.Vstr = None
        self.Hstr = None
        self.A1 = None
        self.An = None
        self.Ai = None

        # ---- Sorties energetiques ----
        self.P = None                       # puissance par couche (W) en fin de pas
        self.P_ballon = None                # somme(P[i]) en W
        self.Qstr_J = None                  # energie echangee sur le pas (J)
        self.Qstr_kWh = None
        self.Qstr_kW = None
        self.cumul_Qstr_kWh = 0.0
        self.Delta_u_J = None               # energie stockee absolue / Tinit (J)
        self.Delta_u_kWh = None

        self.df = []

    # ------------------------------------------------------------------
    # Initialisation geometrie + temperature
    # ------------------------------------------------------------------
    def _init_geometry(self):
        pi = math.pi
        N = self.N
        if N < 3:
            raise ValueError("N doit etre >= 3 (couches top, milieu, bottom)")

        if self.Hstr_1 is None:
            self.Hstr_1 = 2.0 * self.Hball / N
        if self.Hstr_N is None:
            self.Hstr_N = 2.0 * self.Hball / N

        # Garde (corrigee le 28/09/2026) : les couches d'extremite valent
        # chacune 2*Hball/N par defaut, il reste donc Hball*(1 - 4/N) aux N-2
        # couches intermediaires -- NEGATIF pour N = 3 (volume de couche
        # -1,667 m3 accepte sans message, temperatures sous 0 degC ensuite) et
        # NUL pour N = 4 (ZeroDivisionError plus loin). Une couche
        # intermediaire doit avoir une hauteur strictement positive.
        if self.Hstr_1 <= 0 or self.Hstr_N <= 0:
            raise ValueError(
                "StratifiedStorageTank : hauteurs des couches d'extremite "
                "Hstr_1 = %r m, Hstr_N = %r m -- elles doivent etre > 0."
                % (self.Hstr_1, self.Hstr_N))
        if self.Hstr_1 + self.Hstr_N >= self.Hball:
            raise ValueError(
                "StratifiedStorageTank : N = %d couches, couches d'extremite "
                "Hstr_1 + Hstr_N = %.4g m >= Hball = %.4g m -- les %d couches "
                "intermediaires auraient une hauteur nulle ou negative. Avec "
                "les hauteurs d'extremite par defaut (2*Hball/N chacune), il "
                "faut N >= 5 ; sinon reduire Hstr_1/Hstr_N."
                % (N, self.Hstr_1 + self.Hstr_N, self.Hball, N - 2))

        self.V = pi * self.Dball ** 2 / 4.0 * self.Hball
        self.Vstr_1 = pi * self.Hstr_1 * (self.Dball / 2.0) ** 2
        self.Vstr_N = pi * self.Hstr_N * (self.Dball / 2.0) ** 2
        self.Vstr = (self.V - (self.Vstr_1 + self.Vstr_N)) / (N - 2)
        self.Hstr = (self.Hball - (self.Hstr_1 + self.Hstr_N)) / (N - 2)

        self.Ai = 2.0 * pi * (self.Dball / 2.0) * self.Hstr
        self.A1 = pi * (self.Dball / 2.0) ** 2 + 2.0 * pi * (self.Dball / 2.0) * self.Hstr_1
        self.An = pi * (self.Dball / 2.0) ** 2 + 2.0 * pi * (self.Dball / 2.0) * self.Hstr_N

    def _init_temperatures(self):
        Tinit_K = self.Tinit_degC + 273.15
        self.T = [Tinit_K] * self.N
        self._Tinit_K_const = Tinit_K

    # ------------------------------------------------------------------
    # Pas de calcul (avance la solution de self.t secondes)
    # ------------------------------------------------------------------
    def couple_flows(self):
        """Couplage CROISE (echangeur a paroi contre-courant), INSTANTANE.

        Coherent avec la disposition CROISEE des sockets du noeud (4 coins) :
          - COTE DROIT : sortie haute-droite (port_hot_b) = entree basse-droite (port_cold_a)
          - COTE GAUCHE : sortie basse-gauche (port_cold_b) = entree haute-gauche (port_hot_a)
        => "le debit qui rentre a gauche = le debit qui sort a gauche" (idem droite) :
        chaque cote conserve son propre debit ; la masse totale du ballon
        (volume fixe) reste constante.

        TOUJOURS pose (0 si entree non connectee), et A APPELER A CHAQUE EVAL — meme
        sans pas de temps dynamique — pour que les debits de sortie suivent
        immediatement les entrees.
        """
        self.port_hot_b.F = self.port_cold_a.F if self.port_cold_a.F is not None else 0.0
        self.port_cold_b.F = self.port_hot_a.F if self.port_hot_a.F is not None else 0.0

    def calculate(self):
        # Horloge de simulation : un Timestamp impose par l'appelant est
        # CONSERVE (c'est lui qui date le pas quasi-dynamique) ; sans lui, le
        # modele s'horodate pour que l'export porte tout de meme un index.
        stamp(self)
        if not self._initialized:
            self._init_geometry()
            self._init_temperatures()
            self._initialized = True

        pi = math.pi
        N = self.N
        C = self.C
        rho = self.rho
        lamda = self.lamda
        D = self.Dball
        Tamb = self.Tamb_degC + 273.15

        # Couplage MEME NIVEAU des debits (buffer boucle unique) — voir couple_flows().
        self.couple_flows()

        # ---- Lecture des debits (kg/s, positifs) ----
        F_hot_a = self.port_hot_a.F if self.port_hot_a.F is not None else 0.0
        F_cold_a = self.port_cold_a.F if self.port_cold_a.F is not None else 0.0
        F_hot_b = self.port_hot_b.F if self.port_hot_b.F is not None else 0.0
        F_cold_b = self.port_cold_b.F if self.port_cold_b.F is not None else 0.0

        # Reconstruction des m_flow signes (convention Modelica : >0 entrant)
        m_hot_a = +F_hot_a
        m_cold_a = +F_cold_a
        m_hot_b = -F_hot_b
        m_cold_b = -F_cold_b

        # Verification bilan masse a volume constant
        bilan = m_hot_a + m_cold_a + m_hot_b + m_cold_b
        if abs(bilan) > 1e-9:
            logger.warning("[StratifiedTank] ATTENTION bilan masse non nul : %.4g kg/s "
                           "(F_cold_a=%s, F_hot_a=%s, F_cold_b=%s, F_hot_b=%s)",
                           bilan, F_cold_a, F_hot_a, F_cold_b, F_hot_b)

        # ---- Temperatures d'entree (depuis enthalpies + pression) ----
        if self.port_hot_a.h is not None and self.port_hot_a.P is not None:
            T_hot_a = ThermoPropsSI('T', 'P', self.port_hot_a.P, 'H', self.port_hot_a.h,
                                    self.port_hot_a.fluid)
        else:
            T_hot_a = self.T[0]  # fallback : pas de flux entrant chaud

        if self.port_cold_a.h is not None and self.port_cold_a.P is not None:
            T_cold_a = ThermoPropsSI('T', 'P', self.port_cold_a.P, 'H', self.port_cold_a.h,
                                     self.port_cold_a.fluid)
        else:
            T_cold_a = self.T[N - 1]

        # ---- Variations de debits ascendant/descendant (signe Modelica) ----
        m_plus = m_cold_a + m_cold_b      # > 0 : flux ascendant net
        m_moins = m_hot_a + m_hot_b       # > 0 : flux descendant net
        PP = 1.0 if m_plus > 0 else 0.0
        MM = 1.0 if m_moins > 0 else 0.0

        # ---- Sauvegarde T pour calcul Qstr de pas ----
        T_before = list(self.T)

        # ---- Integration Euler explicite avec sous-pas ----
        # Le nombre saisi par l'utilisateur est un minimum. Pour un débit élevé,
        # on impose automatiquement un critère CFL advectif afin qu'une couche
        # ne soit pas renouvelée plusieurs fois pendant un sous-pas.
        S = D ** 2 * pi / 4.0
        coef_diff_i = lamda * S / self.Hstr
        if self.conduction_model == 'legacy':
            coef_diff_1 = lamda * D ** 2 * pi / self.Hstr_1 / 4.0
            coef_diff_N = lamda * D ** 2 * pi / self.Hstr_N / 4.0
            # cote couches 2 et N-1 : lambda.S/Hstr (non conservatif)
            g_haut, g_bas = coef_diff_i, coef_diff_i
        elif self.conduction_model == 'conservatif':
            coef_diff_1 = lamda * S / ((self.Hstr_1 + self.Hstr) / 2.0)
            coef_diff_N = lamda * S / ((self.Hstr_N + self.Hstr) / 2.0)
            g_haut, g_bas = coef_diff_1, coef_diff_N
        else:
            raise ValueError("conduction_model %r inconnu ('conservatif' ou 'legacy')."
                             % (self.conduction_model,))
        cap_1 = rho * C * self.Vstr_1
        cap_N = rho * C * self.Vstr_N
        cap_i = rho * C * self.Vstr

        min_layer_mass = rho * min(self.Vstr_1, self.Vstr, self.Vstr_N)
        max_transport_flow = max(
            abs(m_hot_a) + abs(m_hot_b) + abs(m_plus) + abs(m_moins),
            abs(m_cold_a) + abs(m_cold_b) + abs(m_plus) + abs(m_moins),
            1e-12,
        )
        cfl_substeps = int(math.ceil(
            self.t * max_transport_flow / (0.45 * min_layer_mass)
        ))
        self.effective_substeps = max(1, int(self.n_substeps), cfl_substeps)
        # Empêche un schéma manifestement irréaliste de monopoliser l'interface.
        if self.effective_substeps > 200000:
            raise ValueError(
                "Débit trop élevé pour le ballon et le pas de temps configuré : "
                "réduire le pas physique ou vérifier la cylindrée de la pompe"
            )
        dt = self.t / float(self.effective_substeps)

        P = [0.0] * N
        for _ in range(self.effective_substeps):
            T_new = [0.0] * N

            # Couche 1 (top) -- port_hot_a (entree) et port_hot_b (sortie).
            # Bilan CONSERVATIF en DIFFERENCES (Kelvin-safe) : les termes advectifs
            # s'ecrivent m*C*(T_source - T_couche), donc l'offset 273.15 K s'annule
            # exactement, meme si le debit traversant la couche n'est pas nul (couplage
            # croise). Sorties (hot_b + descendant) evacuees a T1 -> absorbees par le
            # bilan de masse, pas de terme en T absolue.
            T1 = self.T[0]
            T2 = self.T[1]
            P[0] = (m_hot_a * C * (T_hot_a - T1)         # entree chaude
                    + PP * m_plus * C * (T2 - T1)        # advection ascendante (couche 2)
                    + coef_diff_1 * (T2 - T1)            # diffusion
                    + self.U * self.A1 * (Tamb - T1))    # pertes
            T_new[0] = T1 + dt * P[0] / cap_1

            # Couche N (bottom) -- port_cold_a (entree) et port_cold_b (sortie). Idem,
            # bilan conservatif en differences.
            TN = self.T[N - 1]
            TNm1 = self.T[N - 2]
            P[N - 1] = (m_cold_a * C * (T_cold_a - TN)       # entree froide
                        + MM * m_moins * C * (TNm1 - TN)     # advection descendante (couche N-1)
                        + coef_diff_N * (TNm1 - TN)          # diffusion
                        + self.U * self.An * (Tamb - TN))    # pertes
            T_new[N - 1] = TN + dt * P[N - 1] / cap_N

            # Couches intermediaires
            for i in range(1, N - 1):
                Ti = self.T[i]
                Tip1 = self.T[i + 1]
                Tim1 = self.T[i - 1]
                if self.conduction_model == 'legacy':
                    diff = coef_diff_i * (Tip1 + Tim1 - 2.0 * Ti)
                else:
                    g_up = g_haut if i == 1 else coef_diff_i
                    g_dn = g_bas if i == N - 2 else coef_diff_i
                    diff = g_up * (Tim1 - Ti) + g_dn * (Tip1 - Ti)
                P[i] = (PP * m_plus * C * (Tip1 - Ti)
                        + MM * m_moins * C * (Tim1 - Ti)
                        + diff
                        + self.U * self.Ai * (Tamb - Ti))
                T_new[i] = Ti + dt * P[i] / cap_i

            self.T = T_new

            if not all(math.isfinite(value) and value > 0.0 for value in self.T):
                self.T = T_before
                raise ValueError(
                    "Etat thermique non physique dans le ballon : vérifier les "
                    "débits, températures, pas de temps et unités de cylindrée"
                )

        # ---- Sorties ----
        self.T_degC = [Ti - 273.15 for Ti in self.T]
        self.P = P
        self.P_ballon = sum(P)

        T_hot_b_K = self.T[0]
        T_cold_b_K = self.T[N - 1]

        # Energie echangee sur le pas (somme par couche avec son volume reel)
        V_layer = [self.Vstr_1] + [self.Vstr] * (N - 2) + [self.Vstr_N]
        delta_J = sum(rho * V_layer[i] * C * (self.T[i] - T_before[i]) for i in range(N))
        self.Qstr_J = delta_J
        self.Qstr_kWh = delta_J / 3.6e6
        self.Qstr_kW = self.Qstr_kWh / (self.t / 3600.0)
        self.cumul_Qstr_kWh += self.Qstr_kWh

        # Energie stockee absolue / Tinit, ponderee par les VOLUMES REELS des
        # couches (V_layer) -> coherent avec Qstr/cumul_Qstr (grille non uniforme :
        # les couches haut/bas sont plus epaisses). Auparavant V/N (uniforme)
        # introduisait ~13% d'ecart avec l'energie reellement stockee.
        self.Delta_u_J = sum(rho * V_layer[i] * C * (self.T[i] - self._Tinit_K_const)
                             for i in range(N))
        self.Delta_u_kWh = self.Delta_u_J / 3.6e6

        # ---- Connecteurs sortants ----
        # Pression : ballon a pression unique. GARDE-FOU : jamais None ni <=0, sinon
        # densite non-physique (vapeur) en aval -> debit volumique aberrant. Repli atm.
        P_tank = None
        for _p in (self.port_hot_a.P, self.port_cold_a.P):
            if _p is not None and _p > 0:
                P_tank = _p
                break
        if P_tank is None or P_tank <= 0:
            P_tank = 101325.0
        fluid = self.port_hot_a.fluid or self.port_cold_a.fluid

        self.port_hot_b.fluid = fluid
        self.port_hot_b.P = P_tank
        if P_tank is not None:
            self.port_hot_b.h = ThermoPropsSI('H', 'P', P_tank, 'T', T_hot_b_K, fluid)

        self.port_cold_b.fluid = fluid
        self.port_cold_b.P = P_tank
        if P_tank is not None:
            self.port_cold_b.h = ThermoPropsSI('H', 'P', P_tank, 'T', T_cold_b_K, fluid)

        # ---- DataFrame de reporting ----
        self.df = pd.DataFrame(
            {'StratifiedStorageTank': [
                self.Timestamp, fluid,
                T_hot_a - 273.15, T_cold_a - 273.15,
                F_hot_a, F_cold_a, F_hot_b, F_cold_b,
                T_hot_b_K - 273.15, T_cold_b_K - 273.15,
                self.Qstr_kWh, self.Qstr_kW, self.cumul_Qstr_kWh,
                self.Delta_u_kWh, self.P_ballon,
            ]},
            index=[
                'Timestamp', 'fluid',
                'T_hot_a_degC', 'T_cold_a_degC',
                'F_hot_a', 'F_cold_a', 'F_hot_b', 'F_cold_b',
                'T_hot_b_degC', 'T_cold_b_degC',
                'Qstr_kWh', 'Qstr_kW', 'cumul_Qstr_kWh',
                'Delta_u_kWh', 'P_ballon_W',
            ])
