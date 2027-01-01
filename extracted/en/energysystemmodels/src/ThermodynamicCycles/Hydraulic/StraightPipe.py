from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic import crane_data
from ThermodynamicCycles.Hydraulic import fluid_regime
import pandas as pd
import math
import numpy as np
from ThermodynamicCycles.results_frame import finalize_df, stamp

#: Traces de propagation de pression. Un `print` inconditionnel dans le
#: chemin de calcul pollue toute suite de tests et tout usage en boucle :
#: meme convention que `FluidPort.DEBUG_FLUIDPORT`.
DEBUG_STRAIGHTPIPE = False

class HeatLossLineError(ValueError):
    """Ligne a deperditions (``heat_loss=True``) : specification incomplete ou
    etat non calculable."""


def line_pressure_drop(fluid, P, h, m_dot, d_i, L, roughness=0.046e-3,
                       two_phase_policy='lockhart_martinelli'):
    """Perte de charge (Pa) d'une ligne droite (appel direct, sans propagation
    de pression par rappel). Vapeur SECHE saturee (titre 1, frontiere de
    phase) : calculee en gaz (h_g + 1 J/kg) -- elle serait lue diphasique avec
    une phase liquide nulle que Lockhart-Martinelli refuse. Vapeur humide
    (titre < 1), liquide, gaz : inchanges."""
    sp = Object()
    sp.Inlet.callback = None          # sinon Outlet.P est efface (rappels)
    sp.Outlet.callback = None
    try:
        h_g = ThermoPropsSI('H', 'P', P, 'Q', 1, fluid)
    except ValueError:                # fluide sans saturation a P (incompressible...)
        h_g = None
    sp.Inlet.fluid, sp.Inlet.F = fluid, m_dot
    sp.Inlet.h = h_g + 1.0 if (h_g is not None and abs(h - h_g) < 1.0) else h
    sp.Inlet.P = P
    sp.Outlet.P = None
    sp.d_hyd, sp.L, sp.K = d_i, L, roughness
    sp.two_phase_policy = two_phase_policy
    sp.calculate()
    return float(sp.delta_P)


class Object :
    """Conduite droite : pertes de charge (liquide, gaz réel par tronçons,
    vapeur humide par Lockhart-Martinelli), déperditions optionnelles.

    VALIDATION -- vapeur surchauffée (test/Reference/test_crane_7_10_vapeur.py, 2026-12-02)
    ------------------------------------------------------------------------------------
    Crane TP-410 (éd. 2009), Example 7-10 « Piping Systems - Steam », p. 7-6 :
    600 psig, 850 °F, 90 000 lb/h, 400 ft de 6" Sch 80 (d = 5,761 in). Conduite
    seule : 32,00 psi contre 32,03 psi par la méthode de Crane (même f de
    Colebrook 0,0153, v̄ de la table A-18) -- écart 0,09 % ; avec le f = 0,015
    de Crane : 31,31 psi (+2,2 %, dû au seul f). ÉCART DE LA SOURCE : l'exemple
    prend v̄ = 1,430 ft³/lb « page A-18 by linear interpolation » alors que sa
    propre table A-18 donne 1,217 à 614,7 psia et 850 °F (CoolProp 1,2157) :
    le ΔP publié (47,1 psi) est surestimé de 17,5 % (40,1 psi avec la table).

    VALIDATION -- vapeur humide, ``two_phase_policy='muller_steinhagen_heck'``
    (test/Hydraulic/test_muller_steinhagen_heck.py, 2026-12-02)
    -----------------------------------------------------------------------
    Müller-Steinhagen & Heck, Chem. Eng. Process. 20 (1986) 297-308, éq. 2 à 7
    et 10, p. 298-299 : vérifiée terme à terme (1e-12) et aux limites x = 0
    (liquide seul) / x = 1 (gaz seul) ; l'article ne publie AUCUN cas chiffré
    (figures et statistiques du Tableau 2 seulement). Codée d'après l'article :
    ``fluids.two_phase.Muller_Steinhagen_Heck`` prend Colebrook au lieu de
    Blasius (éq. 3-4) -- +16,8 % mesuré sur l'exemple de sa documentation
    (ÉCART DOCUMENTÉ). Tube lisse ; Re_lo <= 100 refusé (éq. 10).

    VALIDATION -- déperditions, ``heat_loss=True`` (fusion de SteamLine,
    test/Hydraulic/test_ligne_vapeur.py et test_straightpipe_deperditions.py, 2026-12-02)
    -------------------------------------------------------------------------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. SI (2015), Example 3-8
    « Heat Loss through an Insulated Steam Pipe », p. 166-167 : 121 W/m
    publiés (R_total 2,61 K/W), retrouvés à l'arrondi de la source près
    (120,80 W/m). Bilans fermés à 1e-9 (vapeur) et 1e-12 (eau chaude :
    h_s = h_e − Q/m, aucun condensat). Sans l'option : calcul historique
    inchangé (toute la suite StraightPipe et Crane 7-10).

    VALIDATION -- liquide (test/Reference/test_vb179_perte_de_charge_eau_cengel.py, 25/12/2026, VB179)
    ------------------------------------------------------------------------------------------------
    Çengel & Ghajar 2015 (``cengel_2015``), Example 8-4 « Pressure Drop in a
    Water Tube », p. 501-502 : eau à 60 °F, 0,2 ft³/s, 200 ft de tube inox de
    2 in (ε = 0,000007 ft). Calculé / publié : 9,167 / 9,17 ft/s ; Re 126 507 /
    126 400 ; 11,75 / 11,8 psi ; puissance de pompage 458,7 / 461 W.
    ÉCART CONNU −0,5 % : le facteur de frottement de la classe vaut 0,01731,
    entre le Colebrook de l'ouvrage (0,0174) et le Haaland qu'il cite (0,0172) ;
    l'ouvrage arrondit en outre f à trois chiffres et ΔP à 1 700 lbf/ft².
    Propriétés CoolProp (ρ à 0,02 %, μ à 0,05 % de celles de l'énoncé).
    """

    INTERFACE = {
        'titre': 'Conduite droite', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.04}, {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': 1}, {'k': 'K', 'l': 'Rugosité absolue', 'u': 'm', 'defaut': 1.5e-06}, {'k': 'alpha', 'l': 'Inclinaison par rapport à l’horizontale', 'u': 'rad', 'defaut': None}, {'k': 'delta_Z', 'l': 'Dénivelé', 'u': 'm', 'defaut': None}], 'choix': [{'k': 'include_static_head', 'l': 'Compter la hauteur statique', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}, {'k': 'delta_H', 'l': 'Perte de charge', 'u': 'm'}]}

    def __init__(self):

        self.Timestamp=None

        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()
        self.Outlet.callback = self.on_pressure_change  # Callback pour changement de pression sortie
        self.Inlet.callback = self.on_inlet_pressure_change  # Callback pour changement de pression entrée
        self.df = []
       

        #Paramètres 
        self.Ti = None  # Modelica.Units.SI.Temperature Ti
        self.To = None  # Modelica.Units.SI.Temperature To
        #self.Inlet.fluid = None  # replaceable package fluidEau = Package_thermal.Toolbox.Media.MyThBlD.H2O
        self.roughness = True # Choice of considering surface roughness
        #   //Valeurs usuelles indices de rugosite (K) en mm
        #   //Nature de la surface interieure , Indice rugosite k
        #   //cuivre, plomb, laiton, inox  0,001 a 0,002
        #   //Tube PVC                     0,0015
        #   //Acier inox                   0,015
        #   //tube acier du commerce       0,045 a 0,09
        #   //Acier etire                  0,015
        #   //Acier soude                  0,045
        #   //acier galvanise              0,15
        #   //Acier rouille                0,1 a 1
        #   //fonte neuve                  0,25 a 0,8
        #   //fonte usagee                 0,8 a 1,5
        #   //fonte incrustee              1,5 a 2,5
        #   //tôle ou fonte asphaltee      0,01 a 0,015
        #   //ciment bien lisse            0,3
        #   //Beton ordinaire              1
        #   //beton grossier               5
        #   //bois bien rabote             5
        #   //bois ordinaire               1

        self.d_hyd = 0.04  # Modelica.Units.SI.Diameter d_hyd=0.04 Hydraulic diameter
        self.L = 1  # Modelica.Units.SI.Length L=1 Length
        self.K = 0.0015 * 10**(-3)  # Modelica.Units.SI.Length K=0.0015*10^(-3) Roughness (average height of surface asperities)
        # Story 80-10 : nommer le materiau au lieu de saisir K a la main.
        # None -> K garde EXACTEMENT sa valeur ci-dessus (comportement inchange).
        # Renseigne -> K est repris de Rennels, Pipe Flow, 2e ed., Wiley 2022, ch.8,
        # p.94, Table 8.1, via ThermodynamicCycles.Hydraulic.crane_data.
        # Cles disponibles : crane_data.list_materials().
        self.material = None
        self.material_bound = None  # 'min' | 'max', requis quand la table donne un intervalle
        self.alpha = math.pi / 2  # Modelica.Units.SI.Angle alpha=pi/2 inclinaison du tube par rapport a l horizontale
        self.delta_Z = None  # Modelica.Units.SI.Height delta_Z hauteur du tuyau
        # 2026-09 : terme HYDROSTATIQUE rho.g.delta_Z (delta_Z = L sin alpha,
        # positif quand le tube MONTE dans le sens de l'ecoulement). OPT-IN :
        # False conserve le comportement historique (frottement seul), bien que
        # delta_Z fut deja calcule et jamais utilise. Avec True :
        #     P_out = P_in - delta_P_frottement - rho.g.delta_Z
        # ⚠️ alpha vaut pi/2 par defaut (tube VERTICAL) : renseigner alpha
        # avant d'activer le terme.
        self.include_static_head = False
        # Retard de transport (opt-in, defaut False = comportement historique
        # bit a bit). Le fluide met V/Qv a traverser le tuyau : c'est le « dead
        # time » d'une boucle de regulation (ASHRAE Fundamentals 2021, ch.7
        # p.7.2). Ecoulement piston, sans echange de chaleur avec la paroi
        # (ThermodynamicCycles.Signals.dynamics.PlugFlowDelay). Actif seulement
        # quand l'appelant impose une horloge `Timestamp` en secondes ou en date.
        self.transport_delay = False
        #: memoire du transport ; un appelant qui recree le modele a chaque pas
        #: (noeud PyqtSimulator) lui repasse la meme instance.
        self.transport_state = None
        #: convention de tenue de l'entree (PlugFlowDelay.hold) : 'forward'
        #: (defaut, regulateur echantillonne) ou 'backward' (rejeu d'une serie
        #: chronologique dont l'horloge est la FIN de chaque pas)
        self.transport_hold = "forward"
        #: temps de transit V/Qv au debit courant (s), publie dans tous les cas
        self.transport_delay_s = None
        self.delta_P_static = 0.0  # Pa, rho.g.delta_Z (0 si desactive)
        self.delta_H = None  # Modelica.Units.SI.Height delta_H perte de pression en m
        self.eta = None  # Modelica.Units.SI.DynamicViscosity eta Dynamic viscosity of fluid
        self.rho = 998.2  # Modelica.Units.SI.Density rho(start=998.2) Density of fluid
        self.delta_P = 80  # Modelica.Units.SI.Pressure delta_P(start=80) perte de pression du aux frottements
        self.diff_P = None  # Modelica.Units.SI.Pressure diff_P dif de pression entre Inlet et Outlet
        self.IN_con = None  # Package_thermal.PressureLoss.StraightPipe.dp_overall_IN_con IN_con
        self.IN_var = None # Modelica.Fluid.Dissipation.PressureLoss.StraightPipe.dp_overall_IN_var IN_var
        self.m_flow = 1  # Modelica.Units.SI.MassFlowRate m_flow(start=1)
        self.perimeter = None
        self.A = None  # Real A(unit="m2") section du tube
        self.V = None  # Real V(unit="m/s")
        self.Re = None  # Real Re
        self.h = 10000  # Real h( start=10000);

        # Nature du fluide recu (voir `fluid_regime`). Un LIQUIDE garde le
        # calcul historique au bit pres ; un gaz n'est recalcule qu'au-dela de
        # 10 % de perte (Crane TP-410 p.1-8) ; une vapeur humide passe par
        # Lockhart-Martinelli (Perry 2008 eq. 6-134).
        #: 'adiabatic' (tube court calorifuge, defaut) ou 'isothermal'
        #: (longue conduite non calorifugee : gazoduc), Crane p.1-8
        self.compressible_process = 'adiabatic'
        #: 'lockhart_martinelli' (defaut), 'muller_steinhagen_heck' (1986,
        #: tube lisse, 02/12/2026) ou 'homogeneous' (hypothese declaree,
        #: = calcul historique)
        self.two_phase_policy = 'lockhart_martinelli'
        # sorties
        self.fluid_regime = None        # 'liquid' | 'gas' | 'two_phase' | 'undetermined'
        self.quality = None             # titre vapeur a l'entree (diphasique)
        self.quality_out = None         # titre vapeur a la sortie (diphasique)
        self.flow_method = None         # methode effectivement appliquee
        self.mach_out = None            # Mach en sortie (gaz recalcule)
        self.delta_P_incompressible = None  # perte du calcul historique (Pa)
        self.regime_citations = []
        # --- Ligne a deperditions (fusion de SteamLine, 02/12/2026) -------
        # OPTION, desactivee par defaut : sans elle, le calcul ci-dessus est
        # inchange au bit pres (liquide, gaz, vapeur humide). Avec elle :
        # marche par segments couplant deperditions (ThermalNetwork) et perte
        # de charge ; une vapeur qui condense sort HUMIDE (condensat
        # entraine) -- la purge est un composant a part, place en ligne
        # (decision de Zoheir, 02/12/2026). Voir `_calculate_heat_loss_line`.
        self.heat_loss = False
        self.d_o = None                    # m, diametre exterieur du tube
        self.k_pipe = None                 # W/m.K
        self.insulation_thickness = 0.0    # m ; 0 = conduite nue
        self.k_insulation = None           # W/m.K
        self.h_in = None                   # W/m2K ; None = film interieur neglige
        self.h_out = None                  # W/m2K combine ; None = calcule
        self.emissivity = 0.9              # si h_out est None
        self.T_amb_C = None
        self.RH_amb = 40.0
        # Milieu extérieur de la ligne à déperditions (25/12/2026, demande de Zoheir) :
        # 'air' (défaut, calcul inchangé) ou 'buried' : conduite ENTERRÉE, résistances des
        # couches et du sol de ``HeatTransfer.BuriedPipe`` (ASHRAE HVAC S&E 2024, ch. 12,
        # p. 12.17 à 12.26), la classe validée étant appelée telle quelle à chaque segment.
        self.environment = 'air'
        self.burial_depth = None           # m, profondeur de l'AXE de la conduite
        self.k_soil = None                 # W/m.K
        self.T_soil_C = None               # °C, sol non perturbé
        self.h_ground_surface = None       # W/m2K ; None = surface du sol à T_soil_C
        #: couches autour du tube, de l'intérieur vers le sol, syntaxe de BuriedPipe
        #: (« 64|0,027 ; 4|0,4 » ou [(épaisseur_m, k)]) ; None = insulation_thickness / k_insulation
        self.buried_layers = None
        self.n_segments = 20
        self.with_pressure_drop = True
        #: 'global' (DeltaP de toute la ligne a l'etat d'entree) ou
        #: 'segmented' (DeltaP de chaque segment a son etat local)
        self.pressure_drop_mode = 'global'
        self.Q_loss_W = None
        self.q_loss_W_m = None
        self.condensate_flow = None        # kg/s
        self.T_surface_C = None
        self.profile = None                # [(x, P, h, T_C, titre, Q_cum)]
        
   

    def on_pressure_change(self):
        """Callback appelé lorsque self.Outlet.P change."""
        # Trace gardee par DEBUG_STRAIGHTPIPE (inconditionnelle jusqu'au
        # 28/09/2026 : 20 lignes pour deux tubes en serie, defaut releve par
        # le guide).
        if DEBUG_STRAIGHTPIPE:
            print("Détection d'un changement de Outlet.P. Recalcul en cours...")
        self.calculate()

    def on_inlet_pressure_change(self):
        """Appelée automatiquement quand Inlet.P change (remontée de circuit aval)"""
        try:
            if hasattr(self, 'Inlet') and hasattr(self, 'Outlet'):
                if self.Inlet.P is not None and self.Outlet.P is None:
                    # Mode direct : P_entrée connue, calcul P_sortie
                    if DEBUG_STRAIGHTPIPE:
                        # valeur en Pa (etiquetee « bar » jusqu'au 28/09/2026)
                        print(f"StraightPipe: P_entrée détectée {self.Inlet.P:.1f} Pa -> calcul P_sortie")
                    self.calculate()
                elif self.Inlet.P is not None and self.Outlet.P is not None:
                    # Mode vérification : recalculer P_sortie avec nouvelle P_entrée
                    old_p_out = self.Outlet.P
                    self.Outlet.P = None  # Forcer recalcul
                    self.calculate()
                    if DEBUG_STRAIGHTPIPE:
                        print(f"StraightPipe: P_entrée mise à jour {self.Inlet.P:.1f} Pa -> P_sortie recalculée {self.Outlet.P:.1f} Pa (ancienne: {old_p_out:.1f} Pa)")
        except Exception as e:
            # Comportement conserve : une erreur de recalcul declenchee par
            # callback n'interrompt pas la propagation. Elle n'est plus un
            # simple print mais un avertissement, visible et filtrable.
            import warnings
            warnings.warn(f"StraightPipe : recalcul sur changement de P_entrée "
                          f"impossible : {e}", RuntimeWarning, stacklevel=2)

    
    def _sortie_imposee(self):
        """Outlet.P est-elle IMPOSEE (calcul inverse) ? Une sortie que ce modele
        a calculee au tour precedent ne l'est pas : sinon, changer L puis
        recalculer remontait Inlet.P (VB65 ; meme regle que
        ``TwoPortPressureMixin._pp_prefer_upstream``)."""
        if self.Outlet.P is None:
            return False
        return self.Inlet.P is None or self.Outlet.P != getattr(
            self, '_pp_outlet_value', None)

    def _transport(self, volume):
        """Memoire du transport (creee au premier besoin, conservee ensuite)."""
        from ThermodynamicCycles.Signals.dynamics import PlugFlowDelay
        if not isinstance(self.transport_state, PlugFlowDelay):
            self.transport_state = PlugFlowDelay(volume)
        self.transport_state.volume_m3 = volume
        self.transport_state.hold = self.transport_hold
        return self.transport_state

    def calculate(self):
        if self.heat_loss:
            return self._calculate_heat_loss_line()
        # horloge imposee par l'appelant (avant l'horodatage automatique)
        clock = self.Timestamp
        stamp(self)  # horodatage commun (results_frame)
        # sorties de la nature du fluide, recalculees a chaque passe
        self.fluid_regime = None
        self.quality = None
        self.quality_out = None
        self.flow_method = None
        self.mach_out = None
        self.m=self.Inlet.F
        self.Ti_degC=-273.15+ThermoPropsSI('T','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)
        
        # Potentiel (Inlet.h - Outlet.h = 0)  (pas traduit car cela semble être une équation d'énergie)
        self.h = self.Inlet.h
        # isenthalpic state transformation (no storage and no loss of energy)
        self.Outlet.h = self.Inlet.h
        # Le fluide AVANT toute pression : le port de sortie porte sinon son
        # fluide par defaut ('ammonia') quand on ecrit P, et l'erreur CoolProp
        # qui en resulte parle d'ammoniac dans un reseau d'eau (2026-09-24).
        self.Outlet.fluid = self.Inlet.fluid

        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        #print( "self.rho", self.rho)
        self.eta = ThermoPropsSI('V', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
    
        #print("self.eta",self.eta)
        self.Ti = ThermoPropsSI('T', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        #self.To = PropsSI('T', 'P', self.Outlet.P, 'H', self.Outlet.h, self.Inlet.fluid)


        # Story 80-10 : rugosite nommee. Sans materiau, K reste tel qu'il a ete fixe.
        if self.material is not None:
            self.K = crane_data.absolute_roughness(self.material, bound=self.material_bound)

        self.delta_Z = self.L * math.sin(self.alpha)  # geom et autre

        self.A = (math.pi * self.d_hyd**2) / 4
        self.V = self.Inlet.F / (self.rho * self.A)

        self.Re = self.calculate_reynolds_number(self.rho,self.V,self.d_hyd, self.eta)

        self.delta_P=self.calculate_pressure_loss(self.L, self.d_hyd, self.rho, self.V, self.Re, self.roughness, self.K)



        self.Outlet.F=self.Inlet.F

        # Temps de transit (volume interieur / debit volumique)
        q_v = self.Inlet.F / self.rho if self.rho else 0.0
        volume = self.A * self.L
        self.transport_delay_s = (volume / q_v) if q_v > 0 else float('inf')
        if self.transport_delay:
            # l'enthalpie de sortie est celle qui est entree il y a V/Qv ;
            # sans horloge imposee : regime permanent (sortie = entree)
            self.Outlet.h = self._transport(volume).update(clock, self.Inlet.h, q_v)
            self.h = self.Outlet.h

        # Terme hydrostatique (opt-in, voir __init__).
        self.delta_P_static = (self.rho * 9.80665 * self.delta_Z
                               if self.include_static_head else 0.0)
        self.diff_P = self.delta_P + self.delta_P_static  # P_in - P_out

        # Nature du fluide recu (fluid_regime) : un LIQUIDE ne change rien ;
        # un gaz au-dela de 10 % de perte, ou une vapeur humide, est recalcule.
        self._adapt_to_fluid_regime()

        # Gérer le mode direct (P_entrée connue) ou inverse (P_sortie connue)
        if self._sortie_imposee():
            # Mode inverse : P_sortie connue → calcul P_entrée
            self.Inlet.P=self.diff_P+self.Outlet.P
            # le rappel d'entree vient de reecrire Outlet.P : elle reste imposee
            self._pp_outlet_value = None
            if DEBUG_STRAIGHTPIPE:
                print("Mode inverse - self.Outlet.P",self.Outlet.P)
        else:
            # Mode direct : P_entrée connue → calcul P_sortie
            if self.Inlet.P is not None:
                p_out = self.Inlet.P - self.diff_P
                if p_out <= 0.0:
                    raise ValueError(
                        "StraightPipe : pression de sortie non physique (%.0f Pa) -- "
                        "la perte de charge (%.0f Pa a %.3g kg/s, %.2f m/s) depasse "
                        "la pression d'entree (%.0f Pa)."
                        % (p_out, self.diff_P, self.Inlet.F, self.V, self.Inlet.P))
                self._pp_outlet_value = p_out
                self.Outlet.P = p_out
                if DEBUG_STRAIGHTPIPE:
                    print("Mode direct - self.Inlet.P",self.Inlet.P)
            else:
                raise ValueError("StraightPipe : ni P_entrée ni P_sortie ne sont définies")
        
        self.Outlet.fluid=self.Inlet.fluid
            ##################"fonctions"

        self.df = pd.DataFrame({'StraightPipe': [self.Timestamp,self.Inlet.fluid,round(self.Ti_degC,1),round(self.Inlet.F,3),round(self.Inlet.h,0),round(self.Outlet.h,0),round(self.A,3),round(self.V,3),round(self.Re,0),round(self.delta_P,1),round(self.Inlet.P,0),round(self.Outlet.P,0)], },
                      index = ['Timestamp','fluid','Ti_degC','Inlet.F (kg/s)','Inlet.h (j/kg)','Outlet.h (j/kg)','A (m2)','V (m/s)','Re','delta_P(Pa)'
                               ,'Inlet.P(Pa)','Outlet.P(Pa)'])
        if self.fluid_regime not in ('liquid', None):
            # lignes ajoutees hors liquide seulement : le tableau d'un liquide
            # reste celui d'avant, ligne pour ligne
            self.df.loc['regime fluide'] = [self.fluid_regime]
            self.df.loc['titre vapeur'] = [None if self.quality is None
                                           else round(self.quality, 4)]
            self.df.loc['methode dP'] = [self.flow_method]
            if self.mach_out is not None:
                self.df.loc['Mach sortie'] = [round(self.mach_out, 3)]
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    # ------------------------------------------------------------------
    # Nature du fluide : gaz, vapeur, vapeur humide (fluid_regime)
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Ligne a deperditions (heat_loss=True) -- ex-SteamLine
    # ------------------------------------------------------------------
    def _diam_ext(self):
        return self.d_o + 2.0 * (self.insulation_thickness or 0.0)

    def _q_segment(self, T_fluid_C, dL):
        """Deperdition (W) d'un segment de longueur dL au fluide T_fluid_C :
        film interieur -> tube -> isolant -> surface (``ThermalNetwork``)."""
        if self.environment == 'buried':
            return self._q_segment_buried(T_fluid_C, dL)
        from HeatTransfer.ThermalNetwork import (
            FixedTemperature, CylindricalLayer, Convection, Radiation,
            NaturalConvectionHorizontalCylinder, Heat_connect, solve)
        chaine = []
        fluide, amb = FixedTemperature(T_fluid_C), FixedTemperature(self.T_amb_C)
        if self.h_in is not None:
            chaine.append(Convection(self.h_in, math.pi * self.d_hyd * dL))
        chaine.append(CylindricalLayer(self.d_hyd, self.d_o, self.k_pipe, dL))
        if self.insulation_thickness:
            chaine.append(CylindricalLayer(self.d_o, self._diam_ext(), self.k_insulation, dL))
        prec = fluide.port
        for el in chaine:
            Heat_connect(prec, el.port_a)
            prec = el.port_b
        D = self._diam_ext()
        if self.h_out is not None:
            ext = [Convection(self.h_out, math.pi * D * dL)]
        else:
            ext = [NaturalConvectionHorizontalCylinder(D, dL, RH=self.RH_amb),
                   Radiation(self.emissivity, math.pi * D * dL)]
        for el in ext:
            Heat_connect(prec, el.port_a)
            Heat_connect(el.port_b, amb.port)
        net = solve(fluide)
        if net.status != "converged":
            raise HeatLossLineError("reseau thermique non converge (residu %r W)"
                                    % net.residual_W)
        self.T_surface_C = ext[0].Ta_degC
        return fluide.Q_W          # flux fourni par le fluide = deperdition

    def _buried_pipe(self, T_fluid_C, L):
        """``HeatTransfer.BuriedPipe.Object`` de cette conduite, non calculé : paroi du tube
        (d_hyd -> d_o, k_pipe) puis ``buried_layers``, sinon l'isolant unique."""
        from HeatTransfer import BuriedPipe
        couches = [((self.d_o - self.d_hyd) / 2.0, self.k_pipe)]
        if self.buried_layers is not None:
            couches += list(BuriedPipe.parse_layers(self.buried_layers))
        elif self.insulation_thickness:
            couches.append((self.insulation_thickness, self.k_insulation))
        b = BuriedPipe.Object()
        b.T_fluid, b.D, b.layers, b.L = T_fluid_C, self.d_hyd, couches, L
        b.depth, b.k_soil, b.T_soil = self.burial_depth, self.k_soil, self.T_soil_C
        b.h_surface = self.h_ground_surface
        return b

    def _q_segment_buried(self, T_fluid_C, dL):
        """Déperdition (W) d'un segment ENTERRÉ au fluide T_fluid_C, vers le sol."""
        from HeatTransfer.BuriedPipe import BuriedPipeError
        b = self._buried_pipe(T_fluid_C, dL)
        try:
            b.calculate()
        except BuriedPipeError as exc:
            raise HeatLossLineError("conduite enterree : %s" % exc)
        self.T_surface_C = b.T_surface
        self.R_soil, self.R_total = b.R_soil, b.R_total      # m.K/W
        return b.Q

    @staticmethod
    def _saturation(f, P):
        """(h_l, h_g) a P, ou None si le fluide n'a pas de saturation a P."""
        try:
            return (ThermoPropsSI('H', 'P', P, 'Q', 0, f),
                    ThermoPropsSI('H', 'P', P, 'Q', 1, f))
        except ValueError:
            return None

    _REFUS_HAUTEUR_HUMIDE = (
        "terme hydrostatique en vapeur humide non calcule : aucune correlation de taux "
        "de vide (Perry 2008 p.6-27) ; include_static_head=False, ou purger la ligne")

    def _calculate_heat_loss_line(self):
        """Marche par segments (``n_segments``) : la deperdition de chaque
        segment est calculee a la temperature locale (P, h) puis retranchee a
        l'enthalpie. VAPEUR (entree au-dessus du liquide sature) : sous h_g le
        condensat reste ENTRAINE (vapeur humide en sortie, titre au profil).
        Soutirage en ligne (``drain=True``) seulement pour la classe
        historique ``SteamLine``, qui porte un port ``Condensate_Outlet``.
        LIQUIDE ou gaz sans saturation : refroidissement seul.
        HAUTEUR (``include_static_head``, VB65) : rho g dL sin(alpha) a la masse
        volumique locale de chaque segment ; refusee en vapeur humide (taux de
        vide inconnu), comme sans deperditions. L'energie potentielle est
        negligee dans l'enthalpie, comme dans le calcul sans deperditions.
        ``transport_delay_s`` : somme des temps de passage des segments.
        ``transport_delay=True`` est refuse : retard et refroidissement ne sont
        pas couples.
        Hypotheses et validation : docstring de ``Hydraulic.SteamLine``."""
        stamp(self)
        if self.transport_delay:
            raise HeatLossLineError(
                "transport_delay=True n'est pas calcule avec heat_loss=True (retard et "
                "refroidissement non couples) ; transport_delay_s reste publie")
        if self.environment not in ('air', 'buried'):
            raise HeatLossLineError("environment : 'air' ou 'buried' (recu %r)" % (self.environment,))
        requis = (('d_hyd', 'd_o', 'L', 'k_pipe', 'T_amb_C') if self.environment == 'air'
                  else ('d_hyd', 'd_o', 'L', 'k_pipe', 'burial_depth', 'k_soil', 'T_soil_C'))
        manquants = [k for k in requis if getattr(self, k) is None]
        if self.environment == 'buried' and self.h_in is not None:
            raise HeatLossLineError(
                "conduite enterree : le film interieur h_in n'est pas compte (BuriedPipe "
                "prend la paroi interieure a la temperature du fluide) ; laisser h_in = None")
        if self.insulation_thickness and self.k_insulation is None:
            manquants.append('k_insulation')
        if None in (self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F):
            manquants.append('Inlet (fluid, P, h, F)')
        if manquants:
            raise HeatLossLineError("Ligne a deperditions : a specifier : %s"
                                    % ", ".join(manquants))
        if self.pressure_drop_mode not in ('global', 'segmented'):
            raise HeatLossLineError("pressure_drop_mode : 'global' ou 'segmented'")
        f, P1, h1, m = self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F
        port_cond = getattr(self, 'Condensate_Outlet', None)
        drain = bool(getattr(self, 'drain', False))
        if drain and port_cond is None:
            raise HeatLossLineError("drain=True demande un port Condensate_Outlet "
                                    "(classe SteamLine) ; sinon purgeur en ligne")
        self.delta_Z = self.L * math.sin(self.alpha)
        dz = self.delta_Z if self.include_static_head else 0.0
        if dz and self.h_out is None:
            import warnings
            warnings.warn(
                "StraightPipe : tube incline, mais la convection naturelle exterieure est "
                "celle d'un cylindre HORIZONTAL ; imposer h_out pour s'en affranchir",
                RuntimeWarning, stacklevel=3)
        sat1 = self._saturation(f, P1)
        if dz and sat1 is not None and sat1[0] < h1 < sat1[1] - 1.0:
            raise HeatLossLineError(self._REFUS_HAUTEUR_HUMIDE)
        vapeur = sat1 is not None and h1 > sat1[0]
        segmente = self.with_pressure_drop and self.pressure_drop_mode == 'segmented'
        dP = (line_pressure_drop(f, P1, h1, m, self.d_hyd, self.L, self.K,
                                 self.two_phase_policy)
              if self.with_pressure_drop and not segmente else 0.0)
        n = max(1, int(self.n_segments))
        dL = self.L / n
        h, m_vap, m_cond, Q_tot, H_cond = h1, m, 0.0, 0.0, 0.0
        prof = [(0.0, P1, h1, ThermoPropsSI('T', 'P', P1, 'H', h1, f) - 273.15, None, 0.0)]
        P_seg = P1
        section = math.pi * self.d_hyd ** 2 / 4.0
        statique, transit = 0.0, 0.0
        for i in range(1, n + 1):
            if segmente:
                try:
                    dP_i = line_pressure_drop(f, P_seg, h, m_vap, self.d_hyd, dL,
                                              self.K, self.two_phase_policy)
                except fluid_regime.FluidRegimeError as exc:
                    raise HeatLossLineError(
                        "segment %d : %s -- two_phase_policy='homogeneous' pour "
                        "l'hypothese homogene declaree" % (i, exc))
                P_mid, P_seg = P_seg - dP_i / 2.0, P_seg - dP_i
            else:
                P_mid = P1 - dP * (i - 0.5) / n - statique
            rho = ThermoPropsSI('D', 'P', P_mid, 'H', h, f)
            transit += rho * section * dL / m_vap if m_vap else float('inf')
            dP_stat = rho * 9.80665 * dz / n
            statique += dP_stat
            if segmente:
                P_seg -= dP_stat
            T_C = ThermoPropsSI('T', 'P', P_mid, 'H', h, f) - 273.15
            q = self._q_segment(T_C, dL)
            Q_tot += q
            h -= q / m_vap
            P = P_seg if segmente else P1 - dP * i / n - statique
            if not P > 0.0:
                raise HeatLossLineError(
                    "pression non physique (%.0f Pa) au segment %d : frottement et "
                    "hauteur depassent la pression d'entree (%.0f Pa)" % (P, i, P1))
            titre = None
            if vapeur:
                h_l, h_g = self._saturation(f, P)
                if h < h_g:
                    if drain:
                        dm = m_vap * (h_g - h) / (h_g - h_l)   # condense puis soutire
                        m_cond += dm
                        H_cond += dm * h_l
                        m_vap -= dm
                        h = h_g
                    elif dz:
                        raise HeatLossLineError(self._REFUS_HAUTEUR_HUMIDE)
                    else:
                        titre = (h - h_l) / (h_g - h_l)
            prof.append((i * dL, P, h, ThermoPropsSI('T', 'P', P, 'H', h, f) - 273.15,
                         titre, Q_tot))
        P2 = P_seg if segmente else P1 - dP - statique
        self.diff_P = P1 - P2
        self.delta_P_static = statique
        self.delta_P = self.diff_P - statique if dz else self.diff_P  # frottement seul
        self.transport_delay_s = transit
        self.profile = prof
        self.Q_loss_W, self.q_loss_W_m = Q_tot, Q_tot / self.L
        self.condensate_flow = m_cond
        self.Outlet.fluid, self.Outlet.P, self.Outlet.h, self.Outlet.F = f, P2, h, m_vap
        self.quality_out = prof[-1][4]
        if port_cond is not None:
            c = port_cond
            c.fluid, c.P, c.F = f, P2, m_cond
            if m_cond > 0:
                c.h = H_cond / m_cond    # melange des condensats soutires
            else:
                sat2 = self._saturation(f, P2)
                c.h = sat2[0] if sat2 else None
        self.df = pd.DataFrame(
            {'StraightPipe': [self.Timestamp, f, round(prof[0][3], 1),
                              round(prof[-1][3], 1), round(m, 3), round(h1, 0), round(h, 0),
                              round(Q_tot, 1), round(self.delta_P, 1), round(statique, 1),
                              round(P1, 0), round(P2, 0), round(transit, 1)]},
            index=['Timestamp', 'fluid', 'Ti_degC', 'To_degC', 'Inlet.F (kg/s)',
                   'Inlet.h (j/kg)', 'Outlet.h (j/kg)', 'Q_loss (W)', 'delta_P(Pa)',
                   'delta_P_static(Pa)', 'Inlet.P(Pa)', 'Outlet.P(Pa)', 'transit (s)'])
        finalize_df(self)
        return self

    def _friction_factor(self, Re):
        """Coefficient de Darcy de la loi du tube (lambda = dp a L = D,
        rho = 2, V = 1)."""
        return self.calculate_pressure_loss(self.d_hyd, self.d_hyd, 2.0, 1.0, Re,
                                            self.roughness, self.K)

    def _solve_inlet_pressure(self, march, p_out, dp_guess):
        """Mode inverse : P_entree telle que march(P_entree) = p_out."""
        from scipy.optimize import brentq

        def gap(p_in):
            try:
                return march(p_in)[0] - p_out
            except fluid_regime.FluidRegimeError:
                return -p_out  # debit bloque : P_entree trop basse

        # La pression d'entree en place redonne deja cette sortie (elle vient
        # d'un calcul direct) : la garder telle quelle. Une valeur resolue a
        # 1e-9 pres, differente de quelques ulp, rappellerait le callback
        # d'entree, qui relancerait le calcul direct -- ping-pong sans fin.
        p_cur = self.Inlet.P
        if p_cur is not None and p_cur > p_out:
            try:
                p_chk, info_chk = march(p_cur)
                if abs(p_chk - p_out) <= 1e-9 * p_out:
                    return p_cur, info_chk
            except fluid_regime.FluidRegimeError:
                pass

        lo = p_out
        hi = p_out + max(dp_guess, 1.0)
        for _ in range(60):
            if gap(hi) >= 0.0:
                break
            lo, hi = hi, p_out + 2.0 * (hi - p_out)
        else:
            raise fluid_regime.FluidRegimeError(
                "StraightPipe : aucune pression d'entree ne fait passer ce debit")
        p_in = brentq(gap, lo, hi, xtol=1e-9 * hi, rtol=1e-13, maxiter=200)
        return p_in, march(p_in)[1]

    def _adapt_to_fluid_regime(self):
        """Adapte la perte de charge au fluide recu par le port d'entree.

        Liquide (ou regime non determine) : rien n'est modifie -- le calcul
        d'avant est rendu au bit pres. Gaz ou vapeur : regle de Crane p.1-8,
        tube recalcule par troncons en gaz reel au-dela de 10 % de perte.
        Vapeur humide : Lockhart-Martinelli (Perry 2008 eq. 6-134).
        Voir `fluid_regime`.
        """
        self.delta_P_incompressible = self.delta_P
        self.mach_out = None
        self.quality_out = None
        reg = fluid_regime.detect_regime(self.Inlet.fluid, self.Inlet.P, self.Inlet.h)
        self.fluid_regime = reg.regime
        self.quality = reg.quality
        self.flow_method = 'incompressible (calcul existant)'
        self.regime_citations = []
        if reg.regime in ('liquid', 'undetermined'):
            return
        # Perte historique RECALCULEE ici : l'ecriture de Outlet.F plus haut
        # peut relancer un calcul imbrique (callback) qui a deja remplace
        # self.delta_P par sa propre valeur adaptee. Sans effet pour un
        # liquide (toutes les passes donnent la meme valeur), faux sinon.
        legacy = self.calculate_pressure_loss(self.L, self.d_hyd, self.rho, self.V,
                                              self.Re, self.roughness, self.K)
        self.delta_P_incompressible = self.delta_P = legacy
        self.diff_P = legacy + self.delta_P_static
        fluid, h1, m_dot = self.Inlet.fluid, self.Inlet.h, self.Inlet.F
        inverse = self._sortie_imposee()
        dz = self.delta_Z if self.include_static_head else 0.0

        if reg.regime == 'gas':
            p1_est = (self.Outlet.P + self.diff_P) if inverse else self.Inlet.P
            ratio = self.diff_P / p1_est if p1_est else float('inf')
            self.regime_citations = [fluid_regime.CITATION_CRANE_RULE]
            if ratio <= fluid_regime.INCOMPRESSIBLE_LIMIT:
                self.flow_method = 'incompressible, DeltaP/P1 <= 10 % (Crane p.1-8)'
                return

            def march(p_in):
                return fluid_regime.march_gas_pipe(
                    fluid, p_in, h1, m_dot, self.d_hyd, self.L,
                    self._friction_factor, dz=dz, process=self.compressible_process)
        else:
            if self.two_phase_policy == 'homogeneous':
                self.flow_method = ("homogene (hypothese DECLAREE : "
                                    "two_phase_policy='homogeneous')")
                return
            if self.two_phase_policy not in ('lockhart_martinelli',
                                             'muller_steinhagen_heck'):
                raise ValueError("two_phase_policy : 'lockhart_martinelli', "
                                 "'muller_steinhagen_heck' ou 'homogeneous'")
            if dz:
                raise fluid_regime.FluidRegimeError(
                    "StraightPipe : terme hydrostatique en vapeur humide non "
                    "calcule -- la fraction de vide reelle differe de la "
                    "fraction injectee (Perry 2008 p.6-27) et aucune "
                    "correlation de taux de vide n'est implementee.")
            if (self.two_phase_policy == 'lockhart_martinelli'
                    and self.d_hyd > fluid_regime.LM_MAX_DIAMETER_M):
                import warnings
                warnings.warn(
                    "StraightPipe : Lockhart-Martinelli au-dela de D = 0,1 m "
                    "(D = %.3f m) -- Perry 2008 p.6-27 n'en garantit plus la "
                    "precision (deja ~50 %%)." % self.d_hyd,
                    RuntimeWarning, stacklevel=3)

            def friction_dp(dL, rho, V, Re):
                return self.calculate_pressure_loss(dL, self.d_hyd, rho, V, Re,
                                                    self.roughness, self.K)

            def march(p_in):
                return fluid_regime.march_two_phase_pipe(
                    fluid, p_in, h1, m_dot, self.d_hyd, self.L, friction_dp,
                    method=self.two_phase_policy)

        if inverse:
            p_in, info = self._solve_inlet_pressure(march, self.Outlet.P, self.diff_P)
            p_out = self.Outlet.P
        else:
            p_in = self.Inlet.P
            p_out, info = march(p_in)
        total = p_in - p_out
        if reg.regime == 'gas':
            self.mach_out = info['mach_out']
            if self.include_static_head:
                rho_avg = 0.5 * (self.rho + info['rho_out'])
                self.delta_P_static = rho_avg * 9.80665 * self.delta_Z
            if self.compressible_process == 'isothermal':
                # temperature constante : la conduite echange de la chaleur
                self.Outlet.h = info['h_out']
        else:
            self.quality_out = info['quality_out']
        self.diff_P = total
        self.delta_P = total - self.delta_P_static
        self.flow_method = info['method']
        self.regime_citations = info['citations']
        
    def calculate_reynolds_number(self,rho, V,d_hyd, eta):
        # Nombre de Reynolds
        Re = (rho*V*d_hyd)/eta
        #print("Re = (rho*V*d_hyd)/eta =","(",rho,"*",V,"*",d_hyd,")/",eta)
        return Re
    
    def calculate_pressure_loss(self,L, d_hyd, rho, velocity, Reynolds_number, roughness, K):
        k = K/d_hyd
        #print("Reynolds_number:", Reynolds_number)

        Re_lam_min = 1e3  # Minimum Reynolds number for laminar regime
        Re_lam_max = 2090 * (1 / max(0.007, k)) ** 0.0635  # Maximum Reynolds number for laminar regime
        Re_turb_min = 4000
        Re_lam_leave = min(Re_lam_max, max(Re_lam_min, 754 * math.exp(0.0065 / 0.007 if k <= 0.007 else 0.0065 / k)))

        if roughness == "Neglected":
            # Blasius, lambda = 0.3164 Re^-0.25, exprime comme lambda.Re^2 pour
            # rester homogene avec la branche rugueuse (division par Re^2 plus
            # bas, forme Modelica dp_overall_MFLOW).
            # ⚠️ Correction 2026-09 : l'ancienne ligne ecrivait 0.3164 Re^-0.25
            # (lambda nu) puis divisait par Re^2 -> perte de charge NULLE en
            # regime turbulent (bug verifie : 0.0 Pa au lieu de 2190 Pa a
            # Re = 5e4, DN50, 10 m).
            lambda_FRI = 0.3164 * max(Reynolds_number, Re_lam_leave) ** 1.75
        else:
            lambda_FRI = 0.25 * (max(Reynolds_number, Re_lam_leave) / (math.log10(k/3.7 + 5.74 / max(Reynolds_number, Re_lam_leave) ** 0.9))) ** 2

        if Reynolds_number < Re_lam_leave:
            lambda_FRI_cal = 64 / Reynolds_number
        elif Reynolds_number > Re_turb_min:
            lambda_FRI_cal = lambda_FRI / (Reynolds_number ** 2)
        else:
            # You'll need to implement the cubic interpolation function here
            lambda_FRI_cal = self.cubic_interpolation_lambda(Reynolds_number, Re_lam_leave, Re_turb_min, k) / Reynolds_number ** 2

        #print("lambda_FRI:", lambda_FRI)

        # Calculate pressure loss using the formula
        dp = lambda_FRI_cal * (L / d_hyd) * (rho / 2) * velocity ** 2

        return dp

    import math

    def cubic_interpolation_lambda(self,Re, Re1, Re2, k):
        # Point x1=lg(Re1) with derivative yd1=1 at y1=lg(lambda2(Re1))
        x1 = math.log10(Re1)
        y1 = math.log10(64 * Re1)
        yd1 = 1

        # Point x2=lg(Re2) with derivative yd2 at y2=lg(lambda2(Re2))
        aux1 = (0.5 / math.log(10)) * 5.74 * 0.9
        aux2 = k / 3.7 + 5.74 / Re2**0.9
        aux3 = math.log10(aux2)
        L2 = 0.25 * (Re2 / aux3)**2
        aux4 = 2.51 / math.sqrt(L2) + 0.27 * k
        aux5 = -2 * math.sqrt(L2) * math.log10(aux4)
        x2 = math.log10(Re2)
        y2 = math.log10(L2)
        yd2 = 2 + 4 * aux1 / (aux2 * aux3 * (Re2)**0.9)

        # Constants: Cubic polynomial between x1=lg(Re1) and x2=lg(Re2)
        diff_x = x2 - x1
        m = (y2 - y1) / diff_x
        c2 = (3 * m - 2 * yd1 - yd2) / diff_x
        c3 = (yd1 + yd2 - 2 * m) / (diff_x * diff_x)
        dx = math.log10(Re / Re1)

        # Calculate lambda2 using the cubic Hermite spline interpolation formula
        lambda2 = 64 * Re1 * (Re / Re1)**(yd1 + dx * (c2 + dx * c3))
        
        return lambda2

    def network_plot_kwargs(self):
        """Arguments de la courbe de reseau (trace embarque temps reel du noeud) :
        MEME habillage que Plot() -> lignes d'iso-vitesse, Pa, encadre, regime."""
        dn = int(self.d_hyd * 1000)
        Re = self.Re or 0.0
        regime = "Laminaire" if Re < 2300 else ("Turbulent" if Re > 4000 else "Transitoire")
        section = (self.A if self.A else math.pi * self.d_hyd ** 2 / 4)
        info = [
            "DN: %d mm" % dn,
            "Longueur: %s m" % self.L,
            "Section: %.2f cm²" % (section * 1e4),
            "Rugosité: %.4f mm" % (self.K * 1000),
            "Vitesse actuelle: %.2f m/s" % (self.V or 0.0),
            "Reynolds: %.0f (%s)" % (Re, regime),
        ]
        return dict(
            dp_series=[("delta_P", "Tuyau droit")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A,
            title="Courbe de réseau - Tuyau droit DN%d" % dn,
            curve_label="Courbe de réseau DN%d (L=%sm, K=%.4fmm, Re=%.0f)"
                        % (dn, self.L, self.K * 1000, Re),
            info=info,
            regime=regime,
        )

    def Plot(self):
        """
        Trace le point de fonctionnement du tuyau droit sur la courbe de réseau.
        La courbe de réseau montre delta_P (Pa) en fonction du débit (m3/h)
        pour des vitesses d'écoulement de 0 à 3 m/s basées sur le diamètre hydraulique.
        """
        if self.d_hyd is None or self.L is None:
            raise ValueError("Le diamètre hydraulique (d_hyd) et la longueur (L) doivent être définis avant de tracer le graphique")
        
        if self.delta_P is None or self.V is None:
            raise ValueError("Calculer d'abord le point de fonctionnement avec calculate()")
        
        # Section de passage en m²
        section = (math.pi * self.d_hyd ** 2) / 4
        
        # Générer la courbe de réseau pour des vitesses de 0 à 3 m/s
        vitesses = np.linspace(0.01, 3, 100)  # Vitesses de 0.01 à 3 m/s (éviter 0 pour éviter division par zéro)
        debits_reseau = vitesses * section * 3600  # Débit en m3/h
        
        # Calculer les pertes de charge pour chaque débit
        delta_p_reseau = []
        for v in vitesses:
            # Calculer le nombre de Reynolds pour cette vitesse
            Re = self.calculate_reynolds_number(self.rho, v, self.d_hyd, self.eta)
            # Calculer la perte de charge pour cette vitesse
            dp = self.calculate_pressure_loss(self.L, self.d_hyd, self.rho, v, Re, self.roughness, self.K)
            delta_p_reseau.append(dp)
        
        delta_p_reseau = np.array(delta_p_reseau)
        
        # Point de fonctionnement actuel
        q_actuel = self.Inlet.F / self.rho * 3600  # Débit volumique en m3/h
        delta_p_actuel = self.delta_P
        
        # Créer le graphique
        # Import LOCAL (invariant n.5, 2026-11-09) : le calcul ne charge pas pyplot.
        import matplotlib.pyplot as plt
        fig, ax1 = plt.subplots(figsize=(10, 6))
        
        # Tracer la courbe de réseau (Pa)
        ax1.plot(debits_reseau, delta_p_reseau, 'b-', linewidth=2, 
                label=f'Courbe de réseau DN{int(self.d_hyd*1000)} (L={self.L}m, K={self.K*1000:.4f}mm, Re={self.Re:.0f})')
        
        # Tracer le point de fonctionnement
        ax1.plot(q_actuel, delta_p_actuel, 'ro', markersize=10, 
                label=f'Point de fonctionnement ({q_actuel:.2f} m³/h, {delta_p_actuel:.0f} Pa)')
        
        # Ajouter des lignes de référence pour les vitesses
        vitesses_ref = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
        for v in vitesses_ref:
            q_ref = v * section * 3600
            if q_ref <= max(debits_reseau):
                ax1.axvline(x=q_ref, color='gray', linestyle='--', alpha=0.3)
                # Placer le texte au 1/3 de la hauteur du graphique
                y_pos = ax1.get_ylim()[0] + (ax1.get_ylim()[1] - ax1.get_ylim()[0]) * 0.33
                ax1.text(q_ref, y_pos, f'{v} m/s', rotation=90, 
                        verticalalignment='center', fontsize=8, color='gray')
        
        # Axe des ordonnees en Pa (unite commune des pertes de charge)
        ax1.set_xlabel('Débit (m³/h)', fontsize=12)
        ax1.set_ylabel('Perte de charge (Pa)', fontsize=12, color='b')
        ax1.tick_params(axis='y', labelcolor='b')
        
        # Déterminer le régime d'écoulement
        if self.Re < 2300:
            regime = "Laminaire"
        elif self.Re > 4000:
            regime = "Turbulent"
        else:
            regime = "Transitoire"
        
        ax1.set_title(f'Courbe de réseau - Tuyau droit DN{int(self.d_hyd*1000)} ({regime})', 
                     fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc='upper left', fontsize=10)
        
        
        # Afficher les informations techniques en bas à droite
        info_text = (f'DN: {int(self.d_hyd*1000)} mm\n'
                    f'Longueur: {self.L} m\n'
                    f'Section: {section*10000:.2f} cm²\n'
                    f'Rugosité: {self.K*1000:.4f} mm\n'
                    f'Vitesse actuelle: {self.V:.2f} m/s\n'
                    f'Reynolds: {self.Re:.0f} ({regime})')
        ax1.text(0.98, 0.02, info_text, transform=ax1.transAxes, 
                fontsize=9, verticalalignment='bottom', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        fig.tight_layout()
        plt.show()
        
        return fig
