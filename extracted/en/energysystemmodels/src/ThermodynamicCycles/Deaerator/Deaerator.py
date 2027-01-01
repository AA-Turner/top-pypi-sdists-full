"""Deaerator -- degazeur thermique de l'eau alimentaire de chaudiere (consigne de pression).

Modele de CONSIGNE (cf. separation design / consigne / comportement) : la
pression du degazeur est imposee ; le modele calcule le debit de vapeur de
degazage qui porte l'eau a saturation a cette pression, evacue l'event et
publie l'eau degazee (liquide sature).

Composition (aucune equation de thermodynamique reecrite ici) :

    Inlet_steam, Inlet_makeup, Inlet_condensate(s)   = ports d'entree du
        ``Mixer`` existant (ThermodynamicCycles.Mixer.Mixer, N entrees, bilans
        masse + energie), dont la pression de sortie est imposee a P_dea ;
    Mixer.Outlet --Fluid_connect--> FlashTank.Inlet  (``FlashTank`` existant,
        P_flash = P_dea : separation liquide sature / vapeur saturee) ;
    Outlet      = FlashTank.Outlet_liquid  (eau degazee, saturee a P_dea) ;
    Outlet_vent = FlashTank.Outlet_vapor   (event, vapeur saturee a P_dea).

Seule inconnue : le debit de vapeur m_s. Il est tel que la vapeur produite par
le flash du melange soit EXACTEMENT l'event demande. Le bilan est lineaire en
m_s (h_f, h_g : liquide et vapeur satures a P_dea, CoolProp via ThermoPropsSI) :

    sum(m_i h_i) + m_s h_s = (M + m_s - m_v) h_f + m_v h_g ,   M = sum(m_i)
    m_v = a m_s + b     (event : 'steam'     -> a = f, b = 0
                                 'feedwater' -> m_v = f * debit d'eau degazee,
                                                a = b/M = f/(1+f))
    => m_s = (M h_f - sum(m_i h_i) + b h_fg) / (h_s - h_f - a h_fg)

puis le melange et le flash sont REELLEMENT calcules par les classes reutilisees
(le residu ``|F_vent - m_v|`` est publie dans ``balance_residual_kg_s``).
Sans event (f = 0), c'est l'equation 2.11.3 / 3.21.1 de Spirax Sarco :
m_s = m (h2 - h1) / (hg - h2).

Si l'eau arrive deja au-dessus de la saturation (retours de condensats tres
chauds), aucune vapeur n'est necessaire : m_s = 0, le flash produit plus de
vapeur que l'event demande (``steam_required = False``, l'exces est publie
dans ``F_flash_excess``). Hypotheses declarees : degazeur adiabatique, gaz
dissous non modelises (l'event est compte comme vapeur saturee pure), pertes
de charge nulles.

Plusieurs retours de condensats : ``Deaerator.Object(n_condensate=3)`` ou
``add_condensate()`` ; ``Inlet_condensate`` est le premier d'entre eux. Une
entree sans debit (F None ou 0) est ignoree par le Mixer.

VALIDATION (test/ThermodynamicCycles/Deaerator/test_deaerator.py, 22/12/2026)
---------------------------------------------------------------------------
1. Spirax Sarco, *The Steam and Condensate Loop* (2007), Module 3.21
   « Pressurised deaerators », Example 3.21.1 p. 3.21.8-3.21.9 (relue sur la
   page rendue) : 9 311 kg/h d'eau a 85 degC (h1 = 356 kJ/kg), degazeur a
   0,2 bar g (105 degC, h2 = 440 kJ/kg), vapeur saturee a 10 bar g
   (hg = 2 781 kJ/kg), event neglige : m_s = 334 kg/h.
   Mesure, degazeur a P_sat(105 degC) : h1 et hg publies imposes -> 335,2 kg/h
   (+0,37 % : h_f CoolProp 440,27 kJ/kg contre 440 imprime) ; etats (P, T)
   recalcules par CoolProp -> 334,5 kg/h (+0,14 %).
2. Ganapathy, *Waste Heat Boiler Deskbook* (1991), ch. 4, p. 241 (relue) :
   degazeur d'un cycle de cogeneration, appoint 1 700 lb/h a 28 Btu/lb,
   retours de condensats (80 000 - X) lb/h a 76 Btu/lb, vapeur a 620 psig
   / 650 degF (1 319 Btu/lb), eau degazee 81 700 lb/h a 208 Btu/lb, event
   neglige : X = 8 741 lb/h. Mesure (deux entrees d'eau, point fixe sur le
   debit de condensats) : 8 741,8 lb/h (+0,009 %), eau degazee 81 700 lb/h.
3. Event : Spirax Sarco, meme module, p. 3.21.5-3.21.6 : 5,9 g d'air
   accompagnes de 16,5 g de vapeur par 1 000 kg d'eau (calcul de Dalton) --
   mais le texte de la p. 3.21.6 donne « 22,4 kg/h de melange par 1 000 kg/h
   de capacite », soit 1 000 fois plus : INCOHERENCE DE LA SOURCE, declaree.
   Le defaut retenu est donc f = 0 (bilan de l'exemple 3.21.1) ; la fraction
   est un parametre (base 'feedwater' ou 'steam'), bilan controle au test.
"""

from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.Mixer import Mixer
from ThermodynamicCycles.recalcul import oublier, publier
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Bases admises pour la fraction d'event.
VENT_BASES = ('feedwater', 'steam')


class Object:
    """Degazeur thermique (pression imposee -> debit de vapeur de degazage).

    VALIDATION : voir la docstring du module (Spirax Sarco 2007 ex. 3.21.1
    p. 3.21.9, +0,14 a +0,37 % ; Ganapathy 1991 p. 241, +0,009 %).
    """

    INTERFACE = {
        'titre': 'Dégazeur thermique (pression imposée)',
        'entrees': ['Inlet_steam', 'Inlet_makeup', 'Inlet_condensate'],
        'sorties': ['Outlet', 'Outlet_vent'],
        'exemple_entrees': [
            {'fluide': 'water', 'debit_kg_s': 0.1, 't_c': 190, 'p_bar': 11},
            {'fluide': 'water', 'debit_kg_s': 1.0, 't_c': 15, 'p_bar': 3},
            {'fluide': 'water', 'debit_kg_s': 1.6, 't_c': 85, 'p_bar': 3},
        ],
        'parametres': [
            {'k': 'P_bar', 'l': 'Pression absolue du dégazeur', 'u': 'bar', 'defaut': 1.21325},
            {'k': 'vent_fraction', 'l': "Fraction d'évent (0 = évent négligé)", 'u': '-', 'defaut': 0.0},
        ],
        'choix': [
            {'k': 'vent_basis', 'l': "Base de la fraction d'évent",
             'options': ['feedwater', 'steam'], 'defaut': 'feedwater'},
        ],
        'resultats': [
            {'k': 'F_steam', 'l': 'Débit de vapeur de dégazage', 'u': 'kg/s'},
            {'k': 'F_feedwater', 'l': "Débit d'eau dégazée", 'u': 'kg/s'},
            {'k': 'F_vent', 'l': "Débit d'évent", 'u': 'kg/s'},
            {'k': 'T_sat_degC', 'l': 'Température de saturation du dégazeur', 'u': '°C'},
            {'k': 'Q_steam_W', 'l': 'Chaleur apportée par la vapeur', 'u': 'W'},
            {'k': 'steam_required', 'l': 'Vapeur nécessaire (sinon : eau déjà au-dessus de la saturation)', 'u': ''},
            {'k': 'balance_residual_kg_s', 'l': "Résidu du bilan d'évent", 'u': 'kg/s'},
        ],
    }

    def __init__(self, n_condensate=1):
        self.Timestamp = None
        if n_condensate < 1:
            raise ValueError("Deaerator : n_condensate >= 1 (recu %r)" % (n_condensate,))
        # Sous-modeles reutilises
        self.MIX = Mixer.Object(n_inlets=2 + int(n_condensate))
        self.FLASH = FlashTank.Object()
        # Ports = ports des sous-modeles (aucune recopie)
        self.Inlet_steam = self.MIX.Inlets[0]
        self.Inlet_makeup = self.MIX.Inlets[1]
        self.Inlet_condensates = self.MIX.Inlets[2:]
        self.Inlet_condensate = self.Inlet_condensates[0]
        self.Outlet = self.FLASH.Outlet_liquid
        self.Outlet_vent = self.FLASH.Outlet_vapor

        # Parametres
        self.P_bar = 1.21325          # 0,2 bar g (Spirax Sarco, module 3.21)
        self.vent_fraction = 0.0
        self.vent_basis = 'feedwater'

        # Resultats
        self.F_steam = None
        self.F_feedwater = None
        self.F_vent = None
        self.F_flash_excess = None
        self.T_sat_degC = None
        self.Q_steam_W = None
        self.steam_required = None
        self.balance_residual_kg_s = None
        self.df = None

    def add_condensate(self):
        """Ajoute un retour de condensats (port d'entree du Mixer) et le renvoie."""
        port = self.MIX.add_inlet()
        self.Inlet_condensates.append(port)
        return port

    def _water_inlets(self):
        return [p for p in self.MIX.Inlets[1:] if p.F is not None and p.F > 0]

    @vider_si_refus
    def calculate(self):
        oublier(self)
        if self.vent_basis not in VENT_BASES:
            raise ValueError("Deaerator : vent_basis %r inconnu (%s)"
                             % (self.vent_basis, ', '.join(VENT_BASES)))
        if self.vent_fraction is None or self.vent_fraction < 0:
            raise ValueError("Deaerator : vent_fraction >= 0 (recu %r)" % (self.vent_fraction,))
        if self.P_bar is None or self.P_bar <= 0:
            raise ValueError("Deaerator : P_bar > 0 (recu %r)" % (self.P_bar,))
        eaux = self._water_inlets()
        if not eaux:
            raise ValueError("Deaerator : aucune eau a degazer (appoint et condensats sans debit)")
        steam = self.Inlet_steam
        for nom, port in [('Inlet_steam', steam)] + [('entree d\'eau', p) for p in eaux]:
            if port.h is None or port.fluid is None:
                raise ValueError("Deaerator : %s sans etat (fluid, h)" % nom)
        fluid = eaux[0].fluid

        P = self.P_bar * 1e5
        h_f = ThermoPropsSI('H', 'P', P, 'Q', 0, fluid)
        h_g = ThermoPropsSI('H', 'P', P, 'Q', 1, fluid)
        h_fg = h_g - h_f
        M = sum(p.F for p in eaux)
        H = sum(p.F * p.h for p in eaux)
        f = float(self.vent_fraction)
        if self.vent_basis == 'steam':
            a, b = f, 0.0
        else:   # m_v = f * (M + m_s - m_v)  ->  m_v = f/(1+f) (M + m_s)
            a = f / (1.0 + f)
            b = a * M
        denom = steam.h - h_f - a * h_fg
        if denom <= 0:
            raise ValueError(
                "Deaerator : la vapeur (h = %.1f kJ/kg) ne peut pas chauffer l'eau a "
                "saturation (h_f = %.1f kJ/kg) en fournissant l'event demande"
                % (steam.h / 1e3, h_f / 1e3))
        m_s = (M * h_f - H + b * h_fg) / denom
        self.steam_required = m_s > 0
        if not self.steam_required:
            m_s = 0.0
        publier(self, 'F', m_s, cible=steam)

        # Melange (Mixer existant) puis flash (FlashTank existant) a P_dea
        self.MIX.Po_bar = self.P_bar
        self.MIX.Timestamp = self.Timestamp
        self.MIX.calculate()
        self.FLASH.Inlet.P = None      # sinon Fluid_connect renvoie l'ancienne P a l'amont
        Fluid_connect(self.FLASH.Inlet, self.MIX.Outlet)
        self.FLASH.P_flash = P
        self.FLASH.Timestamp = self.Timestamp
        self.FLASH.calculate()

        m_v_cible = a * m_s + b
        self.F_steam = m_s
        self.F_vent = self.FLASH.Outlet_vapor.F
        self.F_feedwater = self.FLASH.Outlet_liquid.F
        self.F_flash_excess = max(0.0, self.F_vent - m_v_cible)
        self.balance_residual_kg_s = (abs(self.F_vent - m_v_cible)
                                      if self.steam_required else 0.0)
        self.T_sat_degC = self.FLASH.T_sat_degC
        self.Q_steam_W = m_s * (steam.h - h_f)

        self.df = build_df(self, {
            'P_bar': round(self.P_bar, 5),
            'T_sat_degC': round(self.T_sat_degC, 3),
            'F_water_in_kgs': round(M, 6),
            'F_steam_kgs': round(m_s, 6),
            'F_feedwater_kgs': round(self.F_feedwater, 6),
            'F_vent_kgs': round(self.F_vent, 6),
            'Q_steam_kW': round(self.Q_steam_W / 1e3, 3),
            'steam_required': self.steam_required,
        })
        return self
