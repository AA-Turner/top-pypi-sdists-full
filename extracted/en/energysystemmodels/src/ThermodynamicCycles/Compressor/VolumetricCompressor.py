"""VolumetricCompressor -- compresseur volumetrique a taux de compression fixe.

Le debit massique est determine par la cylindree, la frequence de rotation et
la masse volumique d'aspiration : m_flow = epsilon_v * V_s * f_rotor * rho_a

DEUX MODES DE CALCUL
--------------------

1. Rv = None (defaut, comportement historique)
   Compression isentropique directe jusqu'a Outlet.P, corrigee par
   epsilon_s. La machine est supposee s'adapter parfaitement a la pression
   aval, ce qui n'est vrai que d'une machine A CLAPETS (alternatif, a
   membrane) -- Destoop 1989 parle alors de "taux de compression variable".

2. Rv = rapport volumetrique interne (vis, lobes, spiro-orbital, palettes)
   Ces machines refoulent par des LUMIERES a position fixe : elles
   comprennent toujours dans le meme rapport de volume Rv = V1/V2, quelle
   que soit la pression du reseau aval. La pression atteinte en fin de
   compression interne est donc imposee par la construction :

       P_i = P(s = s_a, v = v_a / Rv)          (compression isentrope)

   et le gaz ne rejoint la pression aval P_b qu'ensuite, A VOLUME CONSTANT,
   par un transvasement irreversible au moment de l'ouverture de la lumiere.

   Travail indique specifique (Destoop 1989, B 4 220, fig. 24) :

       w_ind = (h_i - h_a)  +  v_2 * (P_b - P_i)
               ---------- compression interne ----   ---- transvasement ----

   Le second terme est POSITIF en sous-compression (P_i < P_b : le gaz aval
   reflue dans la cellule, il faut le refouler) et NEGATIF en surcompression
   (P_i > P_b : une partie du travail excedentaire est restituee), mais dans
   les deux cas le total depasse le travail isentropique de reference. Le
   rendement theorique

       eta_th = (h_iso_b - h_a) / w_ind

   vaut 1 UNIQUEMENT au point d'adaptation Rv = Rv_optimal, et decroit de
   part et d'autre (Destoop, fig. 25). C'est la perte dominante d'un
   compresseur volumetrique a lumieres et elle est INDEPENDANTE de la
   qualite de fabrication : aucun rendement isentropique constant ne peut la
   representer, puisqu'elle varie avec le point de fonctionnement.

   epsilon_s ne couvre alors plus que les autres pertes (fuites internes,
   frottements, pertes de charge aux lumieres, echanges thermiques).

Equations :
    V_dot   = epsilon_v * V_s * f_rotor           (debit volumique aspiration)
    m_flow  = V_dot * rho(state_a)                (debit massique)
    w_ind   = cf. ci-dessus selon le mode
    h_b     = h_a + w_ind / epsilon_s             (machine adiabatique)
    P_ext   = m_flow * (h_b - h_a)                (puissance arbre)

Convention Python :
    Inlet  -> port_a (aspiration)
    Outlet -> port_b (refoulement)
    L'utilisateur impose : Inlet (fluide, P, h), Outlet.P, V_s, f_rotor
                           et, pour une machine a lumieres, Rv
    Le composant calcule : m_flow, Outlet.h, P_ext, P_i, eta_th, Rv_optimal

Sources
-------
Le modele et sa mise en garde sont tires de :

    T. DESTOOP, "Compresseurs volumetriques", Techniques de l'Ingenieur,
    traite Genie mecanique, B 4 220, 08-1989, section 2.1 "Fonction
    compression", fig. 24 (cycle theorique d'une machine a taux de
    compression fixe) et fig. 25 (rendement theorique).
    -> cle registre : 'ti_b4220'

    N. STOSIC, I. K. SMITH, A. KOVACEVIC, "Screw Compressors: Mathematical
    Modelling and Performance Calculation", Springer, 2005.
    -> cle registre : 'stosic_2005'

LIMITE ASSUMEE : epsilon_v reste une DONNEE d'entree. Stosic (ch. 3.1.3,
p.54, et ch. 3.2, p.60) montre que le rendement volumetrique reel resulte de
l'integration des debits de fuite a travers cinq jeux distincts (lignes
d'etancheite de tete avant/arriere, frontale, interlobe, plus l'aire de
"blow-hole"), et que les effets des fuites, de l'echange thermique et de la
retention de gaz sont TOUS inclus dans ce seul coefficient. Le calculer
exigerait la geometrie des jeux (longueur de ligne d'etancheite, largeur de
jeu), qui n'appartient pas a un modele de composant. On ne l'invente donc
pas : on l'expose.

VALIDATION (09/12/2026, VA74) -- statut PARTIEL
-----------------------------------------------
* Formule fermee de Destoop B 4 220 § 2.1, fig. 24-25 : rendement theorique
  1 au point d'adaptation, decroissant de part et d'autre
  (test_VolumetricCompressor_Rv.py).
* Exemple chiffre de Destoop § 3.4 p. 26 (compresseur a piston double effet,
  air 100 -> 300 kPa, 293 K, 850 tr/min, piston 300 mm, tige 30 mm, course
  120 mm) : NON REJOUABLE, ECART DOCUMENTE. Ses resultats viennent d'un
  modele dynamique des clapets (levees, fuites, echange a la paroi). Avec
  ses rendements publies (volumetrique 81,2 %, isentropique 93 %) et la
  cylindree double effet (16,88 l/tr), la classe donne 11,65 m3/min et
  26,95 kW pour 10,1 m3/min et 28,8 kW publies (+15 %, -6,4 %) ; regle au
  debit publie (epsilon_v = 0,704), 23,4 kW (-19 %). Les definitions des
  rendements de l'ouvrage ne sont donc pas celles du modele.
* Stosic 2005 § 4.2 p. 82 (vis 5-6-128 mm, injection d'huile) : resultats
  d'un logiciel de conception (1,56 l/tr, 7 m3/min a 4800 tr/min, < 40 kW),
  sans rapport volumetrique ni bilan adiabatique : pas rejouable non plus.
Test : test/ThermodynamicCycles/test_volumetric_compressor_destoop_3_4.py.

VALIDATION SUR ESSAIS (23/12/2026, test/Reference/test_vb132_compressor.py)
--------------------------------------------------------------------------
Winandy, Saavedra & Lebrun, Applied Thermal Engineering 22 (2002) 107-120 :
compresseur scroll hermetique, R22, 28 essais (Table 1 p. 110, page 4 du PDF).
Le mode Rv est exactement l'eq. (13) p. 117 de l'article (compression isentrope
puis transvasement a volume constant). Parametres identifies par les auteurs
(p. 117, page 11 du PDF) : V_s = 174 cm3, Rv = 2,78, pertes 200 W + 0,3 W_in ;
epsilon_v = epsilon_s = 1 ; aspiration a l'etat MESURE a l'entree des spirales
(t_su1). Aucun parametre reajuste. Calcule / mesure :
* debit                      : -2,3 a +2,1 % (article : -3,5 a +2,5 %) ;
* puissance 1,3 P_ext + 200 W : -3,8 a +2,0 % (article : -2,5 a +3 %) ;
* temperature en sortie des spirales t_ex1 : -2,0 a +1,9 K.
Rapports de pression 1,63 a 5,1 : sous- et surcompression toutes deux couvertes.
LIMITE : le rechauffage dans la carcasse (9 a 31 K a l'aspiration) n'est pas
calcule ; partir de l'etat a la bride surestime le debit.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd


class Object:
    INTERFACE = {
        'titre': 'Compresseur volumétrique (taux de compression interne)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'epsilon_v', 'l': 'Rendement volumétrique', 'u': '-', 'defaut': 1.0},
            {'k': 'epsilon_s', 'l': 'Rendement isentropique (hors perte Rv)', 'u': '-', 'defaut': 0.7},
            {'k': 'V_s', 'l': 'Cylindrée', 'u': 'm3', 'defaut': 0.0001},
            {'k': 'f_rotor', 'l': 'Fréquence de rotation', 'u': 'Hz', 'defaut': 50.0},
            {'k': 'Rv', 'l': 'Rapport volumétrique interne V1/V2 (None = machine à clapets)', 'u': '-', 'defaut': None},
        ],
        'resultats': [
            {'k': 'm_flow', 'l': 'Débit massique aspiré', 'u': 'kg/s'},
            {'k': 'V_dot_su', 'l': "Débit volumique à l'aspiration", 'u': 'm3/s'},
            {'k': 'P_ext', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'T_out_K', 'l': 'Température de refoulement', 'u': 'K'},
            {'k': 'eta_th', 'l': 'Rendement théorique (perte Rv seule)', 'u': '-'},
            {'k': 'Rv_optimal', 'l': 'Rapport volumétrique adapté au réseau', 'u': '-'},
            {'k': 'regime', 'l': 'Régime (adapté, sous- ou sur-compression)', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.epsilon_v = 1.0          # rendement volumetrique
        self.epsilon_s = 0.7          # rendement isentropique (hors perte Rv)
        self.V_s = 1e-4               # cylindree (m3)
        self.f_rotor = 50.0           # frequence rotor (Hz)
        self.Rv = None                # rapport volumetrique interne V1/V2
                                      # None -> machine a clapets (adaptee)

        # Sorties
        self.V_dot_su = None          # debit volumique aspiration (m3/s)
        self.m_flow = None            # debit massique (kg/s)
        self.P_ext = None             # puissance arbre (W)
        self.Q_losses = None          # chaleur cedee a l'exterieur (W) : 0.0
                                      # apres calcul, la machine est ADIABATIQUE
                                      # (aucun mode refroidi n'est modelise)
        self.F_upstream = None        # debit porte par Inlet avant calcul (kg/s)
        self.T_iso_K = None           # temp refoulement isentropique
        self.T_out_K = None           # temp refoulement reelle
        self.P_i = None               # pression interne fin de compression (Pa)
        self.T_i_K = None             # temp interne fin de compression (K)
        self.w_ind = None             # travail indique specifique (J/kg)
        self.eta_th = None            # rendement theorique (perte Rv seule)
        self.Rv_optimal = None        # Rv qui adapterait la machine au reseau
        self.regime = None            # 'adapte'|'sous-compression'|'sur-compression'
        self.df = []

    # -- etat isentrope a volume specifique impose ------------------------
    def _isentropic_at_volume(self, fluid, S_a, v_2, P_a, h_a):
        """Etat (P, h) atteint par compression isentrope jusqu'a v_2.

        Voie rigoureuse : inversion (s, v) de l'equation d'etat. Si le
        backend ne sait pas resoudre ce couple (melanges, solutions), on
        retombe sur l'exposant isentropique local -- approximation explicite,
        jamais silencieuse : self.regime le signale.
        """
        try:
            P_i = ThermoPropsSI('P', 'S', S_a, 'D', 1.0 / v_2, fluid)
            h_i = ThermoPropsSI('H', 'S', S_a, 'D', 1.0 / v_2, fluid)
            return P_i, h_i, False
        except Exception:
            cp = ThermoPropsSI('C', 'P', P_a, 'H', h_a, fluid)
            cv = ThermoPropsSI('O', 'P', P_a, 'H', h_a, fluid)
            k = cp / cv
            P_i = P_a * self.Rv ** k
            h_i = ThermoPropsSI('H', 'P', P_i, 'S', S_a, fluid)
            return P_i, h_i, True

    def calculate(self):
        fluid = self.Inlet.fluid
        P_a = self.Inlet.P
        h_a = self.Inlet.h
        P_b = self.Outlet.P

        # Etat aspiration
        rho_a = ThermoPropsSI('D', 'P', P_a, 'H', h_a, fluid)
        S_a = ThermoPropsSI('S', 'P', P_a, 'H', h_a, fluid)
        v_a = 1.0 / rho_a

        # Debit
        self.V_dot_su = self.epsilon_v * self.V_s * self.f_rotor
        self.m_flow = self.V_dot_su * rho_a

        # Reference isentropique jusqu'a la pression aval
        h_iso_b = ThermoPropsSI('H', 'P', P_b, 'S', S_a, fluid)
        self.T_iso_K = ThermoPropsSI('T', 'P', P_b, 'S', S_a, fluid)
        w_iso = h_iso_b - h_a

        # Rapport volumetrique qui adapterait la machine.
        # Calcul reel (v_a / v_iso_b) et non Rc**(1/k) : pour un frigorigene
        # l'exposant isentropique n'est pas constant sur la compression.
        rho_iso_b = ThermoPropsSI('D', 'P', P_b, 'S', S_a, fluid)
        self.Rv_optimal = v_a * rho_iso_b

        if self.Rv is None:
            # Machine a clapets : adaptee par construction
            self.w_ind = w_iso
            self.eta_th = 1.0
            self.P_i = P_b
            self.T_i_K = self.T_iso_K
            self.regime = 'adapte'
        else:
            if self.Rv <= 0:
                raise ValueError(
                    f"Rv doit etre strictement positif (recu : {self.Rv!r})")
            v_2 = v_a / self.Rv
            P_i, h_i, approx = self._isentropic_at_volume(
                fluid, S_a, v_2, P_a, h_a)

            # Destoop B 4 220 fig. 24 : compression interne + transvasement
            self.w_ind = (h_i - h_a) + v_2 * (P_b - P_i)
            self.P_i = P_i
            self.T_i_K = ThermoPropsSI('T', 'P', P_i, 'H', h_i, fluid)
            self.eta_th = w_iso / self.w_ind

            # 0.5 % sur la pression interne : en deca, l'ecart de puissance
            # est du second ordre, le rendement theorique passant par un
            # maximum plat au point d'adaptation (Destoop : d(eta_th)/dRc = 0).
            if abs(P_i - P_b) <= 0.005 * P_b:
                self.regime = 'adapte'
            elif P_i < P_b:
                self.regime = 'sous-compression'
            else:
                self.regime = 'sur-compression'
            if approx:
                self.regime += ' (P_i par exposant isentropique local)'

        # Arbre : les autres pertes echauffent le gaz (machine adiabatique)
        w_shaft = self.w_ind / self.epsilon_s
        h_b = h_a + w_shaft
        self.T_out_K = ThermoPropsSI('T', 'P', P_b, 'H', h_b, fluid)
        self.P_ext = self.m_flow * w_shaft
        # Machine adiabatique : toutes les pertes echauffent le gaz, aucune
        # chaleur ne sort. Q_losses etait declare (<< si refroidi >>) mais jamais
        # affecte, laissant croire a un mode refroidi qui n'existe pas
        # (corrige le 28/09/2026). Un compresseur refroidi : Compressor_m
        # (Tdischarge_target).
        self.Q_losses = 0.0

        # Connecteur sortie
        self.Outlet.fluid = fluid
        self.Outlet.h = h_b
        self.Outlet.F = self.m_flow
        # Le debit est IMPOSE par la cylindree : le port d'entree est aligne,
        # et le debit amont qu'il portait reste lisible (F_upstream, df).
        self.F_upstream = self.Inlet.F
        self.Inlet.F = self.m_flow

        Ti_degC = ThermoPropsSI('T', 'P', P_a, 'H', h_a, fluid) - 273.15
        self.df = pd.DataFrame(
            {'VolumetricCompressor': [
                self.Timestamp, fluid, self.f_rotor, self.V_s,
                self.V_dot_su * 3600, self.m_flow, self.F_upstream,
                Ti_degC, self.T_iso_K - 273.15, self.T_out_K - 273.15,
                self.P_ext / 1000.0, P_a / 1e5, P_b / 1e5,
                self.Rv, self.Rv_optimal, self.P_i / 1e5,
                self.eta_th, self.regime, self.Q_losses]},
            index=['Timestamp', 'fluid', 'f_rotor_Hz', 'V_s_m3',
                   'V_dot_m3h', 'm_flow_kgs', 'F_upstream_kgs',
                   'Ti_degC', 'Tiso_degC', 'To_degC',
                   'P_ext_kW', 'Pa_bar', 'Pb_bar',
                   'Rv', 'Rv_optimal', 'Pi_bar', 'eta_th', 'regime',
                   'Q_losses_W'])
