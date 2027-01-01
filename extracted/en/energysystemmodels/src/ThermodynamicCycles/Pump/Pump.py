from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Pump import pump_hydraulics
import pandas as pd
import logging
import warnings

import numpy as np
import random
from scipy.optimize import minimize
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import stamp


logger = logging.getLogger("energysystemmodels.pump")

class _ScaledPolynomialFeatures:
    """Base polynomiale en debit REDUIT q/q_ref (10/11/2026).

    L'ajustement se faisait sur les debits bruts en m3/h. Des quatre points,
    et aux debits d'une pompe industrielle, la matrice [1, Q, Q^2, ... Q^n]
    devient numeriquement singuliere : MESURE sur la KSB Etanorm 150-125-315
    (six points de 100 a 350 m3/h, livret 1311.45/12-FR p.93), son
    conditionnement atteint 9e14 et le polynome ne passait PLUS par ses
    propres points -- 0,18 m d'ecart sur la HMT, 6,6 points sur le rendement,
    jusqu'a 10 % sur la puissance. Reduire le debit par le plus grand debit
    de la courbe ramene le conditionnement a 5e4 et l'ecart aux points a
    3e-14. C'est le MEME polynome, ecrit dans une variable mieux choisie.

    Courbes existantes : a trois points l'ecart entre les deux ecritures est
    de 2e-16 ; sur [7, 50, 100, 150] il est de 2e-11 -- mais le point de
    fonctionnement, cherche par minimisation, en bouge de 2e-9, ce qui
    suffit a deplacer des valeurs figees a 1e-9. Le defaut `'auto'` garde
    donc les debits bruts TANT QUE le polynome passe par ses points, et ne
    reduit le debit que lorsqu'il les manque (voir
    `Object._curve_fit_scale`).

    `scale = 1.0` rend l'ancien calcul bit pour bit.
    """

    def __init__(self, degree, scale=1.0):
        from sklearn.preprocessing import PolynomialFeatures
        self.degree = degree
        self.scale = float(scale) if scale else 1.0
        self._features = PolynomialFeatures(degree=degree)

    def _reduced(self, X):
        if self.scale == 1.0:
            return X
        return np.asarray(X, dtype=float) / self.scale

    def fit_transform(self, X):
        return self._features.fit_transform(self._reduced(X))

    def transform(self, X):
        return self._features.transform(self._reduced(X))


class Object:
    """Pompe centrifuge. Deux modes : la COURBE (débits, HMT, rendements saisis, point de fonctionnement
    cherché sur le réseau) ou le mode THERMODYNAMIQUE des cycles (``Pdischarge_bar`` et ``IsenEff``, ou
    ``F_impose``) : compression du liquide de rendement isentropique donné, température de refoulement
    calculée.

    VALIDATION du mode thermodynamique (test/Reference/test_vb175_rankine_hirn_meunier.py, 25/12/2026)
    F. Meunier, Aide-mémoire Thermodynamique de l'ingénieur, 2e éd., Dunod, 2009, § 5.2, cycle de Rankine
    entre 40 et 300 °C (tableau 5.1 p. 157) : eau liquide saturée à 40 °C portée de 0,0738 à 85,81 bar.
    * compression isentropique : 8,63 kJ/kg pour 8,65 publié (0,2 % ; le livre calcule v ΔP à volume
      massique constant, 0,00101 m3/kg), refoulement à 176,17 kJ/kg pour 176,12, échauffement 0,25 K pour
      0,25 K publié p. 158 ;
    * rendement isentropique 0,85 (p. 164) : 10,16 kJ/kg pour 10,17 publié.
    Tolérance du test : 5e-3 sur le travail, 2e-3 sur l'enthalpie de refoulement.
    Validations antérieures de ce mode : test/Reference/test_moran_2003_cycles_assembles.py (Moran et al.
    2003, ex. 8.1 et 8.2).
    LIMITE : cette validation ne porte PAS sur le mode courbe (point de fonctionnement, NPSH, similitude),
    couvert par ses propres tests (test/ThermodynamicCycles/test_Pump.py, test_pump_npsh_similitude.py).

    VALIDATION du mode courbe, variation de vitesse (test/Reference/test_vb176_pompe_affinite_jayamaha.py,
    25/12/2026, VB176)
    L. Jayamaha, Energy-Efficient Building Systems, McGraw-Hill, 2007, § 4.4, Table 4.1 et Example 4.1
    p. 112 (``jayamaha_2007``) : pompe de 120 L/s et 55 kW à 1 400 tr/min, ramenée à 1 120 tr/min. La
    courbe saisie à 1 400 tr/min rend le point de l'énoncé ; transposée par ``transpose_speed`` et rejouée
    sur le réseau homologue (hauteur × 0,8²), elle rend 96,0 L/s pour 96 publiés et 28,16 kW pour 28
    (arrondi du livre), rendement inchangé. La hauteur au point de fonctionnement, que le livre ne donne
    pas, est sans effet (30 et 45 m rejoués). Tolérances : 1e-6 sur le débit, 1e-2 sur la puissance publiée.
    Les lois d'affinité seules : Crane TP-410, Example 7-33 (test_pump_npsh_similitude.py).

    VALIDATION du mode courbe, point de fonctionnement sur un circuit (test/Reference/
    test_vb176_pompe_vitesse_bernier.py, 25/12/2026, VB176)
    M. Bernier, Design et efficacité énergétique en mécanique du bâtiment, École Polytechnique de Montréal,
    2000, Exemples 3.10 (p. 103-104) et 3.13 (p. 108-109) (``bernier_2000``) : pompe HMT = 14,31 + 0,639 Q −
    0,096 Q², rendement 0,179 + 0,129 Q − 0,0081 Q² (Q en L/s) sur le circuit Hm = 0,171 Q², eau à 15 °C.
    * 1 750 tr/min : 8,614 L/s pour 8,6 lus sur la figure, 12,69 m pour 12,65, rendement 0,689 pour 0,69,
      1,555 kW à l'arbre pour 1,54 (+1,0 %) ;
    * 1 017 tr/min (courbe transposée) : 5,006 L/s pour 5, 4,285 m pour 4,28, 0,305 kW pour 0,302 (+1,0 %).
    Tolérances : 5e-3 sur débits et hauteurs, 1,5e-2 sur les puissances. Non couverts : rendements du moteur
    et du variateur (1,96 et 0,63 kW électriques du livre).

    VALIDATION du mode courbe, circuit OUVERT à hauteur statique (test/Reference/
    test_vb177_pompe_circuit_ouvert_bernier.py, 25/12/2026, VB177)
    M. Bernier 2000, Exemple 3.14 p. 109-111 (``bernier_2000``) : même pompe sur le circuit Hm = 0,145 Q² + 2.
    * 1 750 tr/min : 8,595 L/s pour 8,6 ;
    * 1 017 tr/min (la vitesse de l'exemple 3.13) : 4,284 L/s pour 4,28 et 4,662 m pour 4,67, le débit
      demandé (5 L/s) n'est pas atteint ;
    * courbe fictive Hm = 0,225 Q² (origine et point désiré) : 7,746 L/s pour 7,75 et 13,50 m pour 13,52 ;
    * 1 129 tr/min : 4,996 L/s pour 5, 5,619 m pour 5,63, 0,275 kW théoriques pour 0,276, 0,3975 kW à
      l'arbre pour 0,40.
    Tolérances : 5e-3 sur débits et hauteurs, 1,5e-2 sur les puissances (intersections LUES sur figure par
    le livre). Écart du livre, p. 111 : rendement « 0.696 » attribué à la relation 3.31a, qui ne dépasse
    pas 0,6926 ; la classe rend 0,6922. Les puissances électriques (0,66 et 0,75 kW) sont rejouées dans
    test/Reference/test_vb177_moteur_variateur_bernier.py (``Electrical.VariableSpeedDrive``).
    """
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Pompe centrifuge',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'X_F', 'l': 'Débits de la courbe', 'u': 'm3/h', 'defaut': [2, 15, 30]},
            {'k': 'Y_hmt', 'l': 'HMT de la courbe', 'u': 'm', 'defaut': [44, 35, 20]},
            {'k': 'Y_eta', 'l': 'Rendements de la courbe', 'u': '-', 'defaut': [0.4, 0.8, 0.6]},
            {'k': 'Pdischarge_bar', 'l': 'Pression de refoulement imposée (sinon : courbe)', 'u': 'bar', 'defaut': None},
            {'k': 'F_impose', 'l': 'Débit imposé (sinon : débit amont)', 'u': 'kg/s', 'defaut': None},
            {'k': 'IsenEff', 'l': 'Rendement isentropique (refoulement imposé)', 'u': '-', 'defaut': None},
            {'k': 'z_suction', 'l': 'Hauteur à l\'aspiration (+ en charge)', 'u': 'm', 'defaut': 0.0},
            {'k': 'dh_suction', 'l': 'Perte de charge de la ligne d\'aspiration', 'u': 'm', 'defaut': 0.0},
            {'k': 'npsh_required', 'l': 'NPSH requis (constructeur)', 'u': 'm', 'defaut': None},
            {'k': 'X_npsh', 'l': 'Débits de la courbe de NPSH requis', 'u': 'm3/h', 'defaut': None},
            {'k': 'Y_npsh', 'l': 'NPSH requis de la courbe', 'u': 'm', 'defaut': None},
            {'k': 'omega_ref', 'l': 'Vitesse de la courbe fournie', 'u': 'tr/min', 'defaut': None},
        ],
        'choix': [{'k': 'outlet_state', 'l': 'Température de refoulement (mode courbe)',
                   'options': ['energy_balance', 'isothermal'], 'defaut': 'energy_balance'}],
        'resultats': [
            {'k': 'F', 'l': 'Débit de fonctionnement', 'u': 'kg/s'},
            {'k': 'F_m3h', 'l': 'Débit volumique de fonctionnement', 'u': 'm3/h'},
            {'k': 'hmt', 'l': 'HMT', 'u': 'm'},
            {'k': 'delta_p', 'l': 'Élévation de pression', 'u': 'Pa'},
            {'k': 'eta', 'l': 'Rendement', 'u': '-'},
            {'k': 'W_pump', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'W_hydraulic', 'l': 'Puissance hydraulique utile', 'u': 'W'},
            {'k': 'To', 'l': 'Température au refoulement', 'u': 'K'},
            {'k': 'npsh_available', 'l': 'NPSH disponible', 'u': 'm'},
            {'k': 'npsh_margin', 'l': 'Marge de NPSH', 'u': 'm'},
            {'k': 'cavitation_state', 'l': 'État vis-à-vis de la cavitation', 'u': ''},
            {'k': 'extrapolated', 'l': 'Point hors de la courbe (extrapolé)', 'u': ''},
            {'k': 'eta_warning', 'l': 'Rendement hors de la courbe', 'u': ''},
        ],
    }

    def __init__(self):
        self.Timestamp=None

        #Input and Output Connector
        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()

        # #Input Data
        self.eta=None
        self.Pdischarge_bar=None
        # self.Tcond_degC=None
        self.Pdischarge=None #self.Pdischarge_bar*100000

        # Mode THERMODYNAMIQUE (cycles de puissance Rankine/ORC) : si IsenEff est
        # defini, la pompe calcule l'elevation d'enthalpie par compression liquide
        # isentropique (comme le Turbine, sens compression) au lieu d'utiliser la
        # courbe caracteristique hydraulique. Debit IMPOSE (non deduit de la courbe).
        # IsenEff = 1 -> pompe ideale. Chemin additif : la courbe reste inchangee.
        self.IsenEff=None
        # Option DEBIT IMPOSE (test a debit constant) : si F_impose (kg/s) est defini,
        # la pompe delivre exactement ce debit a la pression Pdischarge SANS se fier a
        # la courbe caracteristique (pompe supposee selectionnee pour ce debit). La T de
        # refoulement reste un RESULTAT de la compression liquide isentropique.
        self.F_impose=None
        self.Ho_is=None
        self.Ho=None
        self.To=None
        self.W_pump=None        # W, puissance A L'ARBRE (= Q_pump, nom historique)
        self.W_hydraulic=None   # W, puissance hydraulique utile (W_pump x rendement)
        # Mode courbe : 'energy_balance' (defaut) ou 'isothermal' (avant le
        # 24/12/2026) ; voir `_etat_de_refoulement`.
        self.outlet_state = 'energy_balance'
        self.eta_curve = None       # rendement lu sur la courbe, meme impossible
        self.eta_warning = None
        # self.Tdischarge_target=None #°C

        #points de fonctionnement de la pompe
        self.X_F = None #débit volumique m3/h X_F = [5,34,40,50]
      
        self.Y_hmt = None # Hauteur manométrique Y_hmt = [12,60,80,68]
        self.Y_eta = None # point de rendement Y_eta = [0.4,0.8,0.9,0.1]

        # Modèles et données pour la courbe
        self.model_hmt = None
        self.model_eta = None
        self.polynomial_features = None
        self.nb_degree = None
        # Variable d'ajustement du polynome (10/11/2026) :
        #   'auto'       (defaut) debits bruts tant que le polynome passe par
        #                ses points -- ancien calcul bit pour bit -- et debit
        #                reduit seulement quand il les manque ;
        #   'normalized' debit reduit par le plus grand debit, toujours ;
        #   'legacy_raw' debits bruts, toujours, meme quand ils echouent.
        # Voir `_ScaledPolynomialFeatures` pour l'ecart mesure.
        self.curve_fit_scaling = 'auto'
        # Sortie de calculate() : echelle REELLEMENT employee, en m3/h
        # (1.0 = debits bruts).
        self.curve_fit_scale_used = None
        self.x_new_min = None
        self.x_new_max = None
        self.Y_hmt_NEW = None
        self.Y_eta_NEW = None

        # #Initial Values
        #self.Inlet.fluid=None
        # self.Inlet.P=101325
        # self.F=0.1
        # self.Inlet.F=self.F

        # self.F_Sm3s=None
        # self.F_Sm3h=None
        self.F_Sm3s=None

        # --- Story 80-16 : NPSH, similitude et domaine de validite ---
        # TOUS OPTIONNELS. Aucun n'entre dans calculate() : la courbe, la HMT,
        # le rendement et la puissance sont inchanges bit a bit.
        self.p_inlet_npsh = None    # Pa, pression ABSOLUE amont. None -> Inlet.P
        self.z_suction = 0.0        # m, POSITIVE EN CHARGE, negative en depression
        self.dh_suction = 0.0       # m, perte de charge de la ligne d'aspiration
        # NPSH requis : DONNEE CONSTRUCTEUR, obtenue experimentalement
        # (TI B 4 313, 1994, p.4). Elle ENTRE ici et n'en sort jamais : aucune
        # methode de cette classe ne la produit, et c'est delibere.
        self.npsh_required = None   # m
        # COURBE du NPSH requis en fonction du debit (10/11/2026), en
        # ALTERNATIVE au scalaire ci-dessus : memes unites que X_F / Y_hmt
        # (m3/h, m). Toujours une donnee constructeur -- elle est RELUE au
        # debit de fonctionnement par compute_npsh(), jamais calculee, et
        # jamais extrapolee hors de ses points. Renseigner le scalaire ET la
        # courbe est refuse : rien ne dirait lequel des deux a servi.
        self.X_npsh = None          # m3/h
        self.Y_npsh = None          # m
        self.omega_ref = None      # tr/min, vitesse de la courbe fournie
        # Sorties, remplies par compute_npsh() -- jamais par calculate()
        self.npsh_available = None
        self.npsh_required_used = None  # m, valeur RETENUE (scalaire ou courbe)
        self.npsh_margin = None
        self.cavitation_state = None    # 'ok' | 'marge_faible' | 'cavitation'
        self.npsh_warning = None
        # Sortie de calculate() : drapeau de domaine (AC7). SIGNALE, ne borne pas.
        self.extrapolated = False
        # Sorties de calculate() a pression de refoulement imposee
        # (10/11/2026) : False quand AUCUN debit de la courbe ne fournit la
        # hauteur demandee -- le debit rendu n'est alors pas un point de
        # fonctionnement. Voir `_check_operating_point`.
        self.operating_point_found = True
        self.operating_point_warning = None

        #Output Data
        self.df=[]

        self.Q_pump=0
    #     self.Q_losses=0
        self.Ti_degC=None
        # Etat d'aspiration (fluide, P, h) auquel Ti_degC a ete calculee :
        # compute_npsh() s'en sert pour ne pas relire une temperature perimee.
        self._etat_aspiration = None
        # Refoulement impose : debit de DEPART de la recherche (m3/h) et debit
        # masse que la pompe a elle-meme ecrit dans Inlet.F. Voir calculate().
        self._debit_depart = None
        self._debit_ecrit = None
        
        # Callback pour détecter les changements de pression en aval
        self.Outlet.callback = self.on_pressure_change
        
    def _rho_inlet(self):
        """Masse volumique a l'aspiration, lue en (P, h) et non en (P, T).

        Un flash P-T est AMBIGU a saturation, et CoolProp le REFUSE : c'est
        exactement l'etat d'un condensat en pied de cycle Rankine (Q = 0,
        T = Tsat(P)). Le cas n'est pas marginal, c'est le cas nominal d'une
        pompe alimentaire -- il faisait lever `ValueError: Saturation
        pressure ... is within 1e-4 % of given p`. L'etat d'aspiration est
        pourtant connu SANS ambiguite en (P, h) : c'est le couple que porte
        le port. Repli sur l'ancien flash P-T si l'enthalpie manque.
        """
        if getattr(self.Inlet, 'h', None) is not None:
            return ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h,
                                 self.Inlet.fluid)
        return ThermoPropsSI('D', 'P', self.Inlet.P, 'T',
                             self.Ti_degC + 273.15, self.Inlet.fluid)

    def on_pressure_change(self):
        """
        Callback appelé lorsque self.Outlet.P change (pression imposée par le réseau en aval).
        Recalcule le débit de la pompe en fonction de la nouvelle pression de refoulement.
        """
        if hasattr(self, '_calculating') or hasattr(self, '_calculating_inverse'):
            return  # Éviter les boucles infinies pendant le calcul

        # Si la pression de sortie change, recalculer le point de fonctionnement
        if self.Outlet.P is not None and self.Inlet.P is not None:
            self._calculating_inverse = True
            try:
                self.calculate_from_network_pressure()
            finally:
                delattr(self, '_calculating_inverse')

    def _propagate_operating_flow_upstream(self):
        """Propager le debit de fonctionnement vers le port amont connecte.

        Le solveur de nœud (Kirchhoff) egalise parfois le debit via ecriture
        silencieuse (`_F`) pour eviter les boucles. Ici, on force une mise a jour
        explicite du port amont (ex. Source.Outlet) puis on declenche son callback
        afin que le composant amont voie la nouvelle valeur.
        """
        upstream_port = getattr(self.Inlet, '_connected_port', None)
        if upstream_port is None:
            return
        if getattr(self.Inlet, 'F', None) is None:
            return
        if getattr(upstream_port, 'F', None) == self.Inlet.F:
            return
        upstream_port._F = self.Inlet.F
        cb = getattr(upstream_port, 'callback', None)
        if callable(cb):
            cb()
    
    def calculate_from_network_pressure(self):
        """
        Recalcule le débit de la pompe en fonction de la pression imposée par le réseau.
        Appelée automatiquement via callback quand Outlet.P change.
        """
        if self.model_hmt is None:
            logger.warning("Modèle HMT non initialisé. Impossible de recalculer le débit.")
            return
        
        # Calculer le nouveau delta_P imposé par le réseau
        self.delta_p = self.Outlet.P - self.Inlet.P
        
        # Calculer la HMT correspondante
        rho = self._rho_inlet()
        g = 9.81
        self.hmt = self.delta_p / (rho * g)

        # Trouver le débit correspondant sur la courbe caractéristique
        def error_function(F_m3h):
            F_m3h_array = np.array(F_m3h).reshape(-1, 1)
            F_transformed = self.polynomial_features.transform(F_m3h_array)
            hmt_predicted = self.model_hmt.predict(F_transformed)[0][0]
            return abs(hmt_predicted - self.hmt)
        
        # Recherche du débit
        initial_guess = self.F_m3h if self.F_m3h is not None else self.X_F[0]
        bounds = [(0.1, 1.5 * max(self.X_F))]
        
        result = minimize(
            error_function,
            x0=initial_guess,
            bounds=bounds,
            method='L-BFGS-B',
            options={'ftol': 1e-6, 'disp': False}
        )
        
        if result.success:
            old_F_m3h = self.F_m3h
            self.F_m3h = result.x[0]
            
            # Recalculer le débit massique (point courbe∩réseau) et PROPAGER la masse
            self.F_m3s = self.F_m3h / 3600
            self.Inlet.F = self.F_m3s * rho
            self.Outlet.F = self.Inlet.F

            # Recalculer le rendement, la puissance et l'état de refoulement
            self.calculate_eta()
            self._puissance_et_refoulement(self.delta_p)

            # Propager le changement de DÉBIT en amont (équilibre pompe ∩ réseau) :
            # le débit lu sur la courbe est le débit réel du réseau -> l'amont
            # (vanne, source) doit le voir. L'écriture de Inlet.F ci-dessus a déjà
            # armé l'ordonnanceur ; on rappelle explicitement le callback amont.
            if getattr(self.Inlet, 'callback', None):
                self.Inlet.callback()
            self._propagate_operating_flow_upstream()
        
    def _verifier_rendement(self):
        """Rendement de courbe hors de ]0, 1] (polynome extrapole) : ni
        rendement ni puissance a l'arbre ne sont publies (NaN), et la raison
        est dite (demande Soberway du 24/12/2026 : eta = -1,03 rendu sans
        message pour une courbe 0-20 m3/h lue a 36 m3/h)."""
        self.eta_curve, self.eta_warning = self.eta, None
        if not 0.0 < self.eta <= 1.0:
            self.eta_warning = (
                "rendement lu sur la courbe = %.3g a %.4g m3/h (points de %.4g a "
                "%.4g m3/h) : hors de ]0, 1], rendement et puissance non publies"
                % (self.eta, self.F_m3h, np.min(self.X_F), np.max(self.X_F)))
            logger.warning("Pompe : %s", self.eta_warning)
            self.eta = float('nan')

    def _etat_de_refoulement(self, dp):
        """Enthalpie et temperature de refoulement en mode courbe.

        'energy_balance' : h2 = h1 + dp/(rho1 eta) ; le fluide recoit toute la
        puissance a l'arbre, debit x (h2 - h1) = W_pump. Travail du liquide pris
        incompressible, comme W_pump (0,2 % au-dessus de l'isentropique a
        44 bar). Rendement inconnu : travail utile seul, dp/rho1.
        'isothermal' : ancien calcul (T2 = T1), qui perdait les pertes."""
        if self.outlet_state not in ('energy_balance', 'isothermal'):
            raise ValueError("outlet_state : 'energy_balance' ou 'isothermal'")
        try:
            if self.outlet_state == 'isothermal':
                self.Outlet.h = ThermoPropsSI('H', 'P', self.Outlet.P,
                                              'T', self.Ti_degC + 273.15, self.Inlet.fluid)
            else:
                eta = 1.0 if np.isnan(self.eta) else self.eta
                self.Outlet.h = float(self.Inlet.h + dp / (self._rho_inlet() * eta))
            self.Outlet.calculate_properties()
            self.To = ThermoPropsSI('T', 'P', self.Outlet.P, 'H', self.Outlet.h, self.Inlet.fluid)
        except Exception:
            logger.info("Erreur contournée : pompe : état de refoulement non recalculé", exc_info=True)

    def _tableau_courbe(self):
        self.df = pd.DataFrame(
            {'Pump': [self.Timestamp, self.Inlet.fluid, self.Inlet.F, self.F_m3h,
                      self.hmt, self.delta_p, self.Q_pump / 1000, self.eta,
                      None if self.To is None else self.To - 273.15]},
            index=['Timestamp', 'pump_fluid', 'pump_F_kgs', 'pump_F_m3h', 'hmt(m)',
                   'delta_p (Pa)', 'Qpump(KW)', 'self.eta', 'T_refoulement_degC'])

    def _puissance_et_refoulement(self, dp):
        """Point de fonctionnement deplace par le reseau : puissance et refoulement."""
        self._verifier_rendement()
        self.W_pump = self.Q_pump = self.F_m3s * dp / self.eta
        self.W_hydraulic = self.F_m3s * dp
        self._etat_de_refoulement(dp)
        self._tableau_courbe()

    def _propose_ideal_curve(self, Q_star_m3h, HMT_star_m, eta_bep=0.75):
        """Propose une courbe de pompe centrifuge THEORIQUE IDEALE passant par le point
        de fonctionnement impose (Q*, HMT*), suppose au meilleur rendement (BEP).

        - HMT(Q) = H0 - k*Q^2 avec H0 = 1.25*HMT* (hauteur a debit nul) et k tel que
          HMT(Q*) = HMT*  -> forme parabolique decroissante realiste d'une centrifuge.
        - rendement : parabole maximale au BEP (eta_bep), s'annulant a Q=0 et Q=2*Q*.

        Renvoie (X_F, Y_hmt, Y_eta) sur 3 points [0.5 Q*, Q*, 1.5 Q*] -> directement
        exploitables par le mode courbe (meme modele en dimensionnement/simulation).
        """
        H0 = 1.25 * HMT_star_m
        k = (H0 - HMT_star_m) / (Q_star_m3h ** 2)
        pts = [0.5 * Q_star_m3h, Q_star_m3h, 1.5 * Q_star_m3h]
        Yh = [H0 - k * q * q for q in pts]
        Ye = [eta_bep * (1.0 - ((q - Q_star_m3h) / Q_star_m3h) ** 2) for q in pts]
        return pts, Yh, Ye

    #: Ecart relatif aux points fournis au-dela duquel l'ajustement sur
    #: debits bruts est repute les MANQUER. Choix numerique, sans source :
    #: les courbes saines sont a 1e-11 ou mieux, la KSB Etanorm a six points
    #: est a 4e-3 -- huit ordres de grandeur les separent.
    RAW_FIT_TOLERANCE = 1e-9

    def _curve_fit_scale(self):
        """Debit de reduction de l'ajustement (m3/h) ; 1.0 = debits bruts.

        En mode 'auto', l'ajustement sur debits bruts est ESSAYE et son
        ecart aux points fournis MESURE : il n'est abandonne que s'il les
        manque. L'echelle retenue est consignee dans `curve_fit_scale_used`.
        """
        mode = self.curve_fit_scaling
        if mode not in ('auto', 'normalized', 'legacy_raw'):
            raise ValueError(
                "curve_fit_scaling doit valoir 'auto', 'normalized' ou "
                "'legacy_raw', recu %r" % (mode,))
        x = np.asarray(self.X_F, dtype=float).reshape(-1, 1)
        q_max = float(np.max(np.abs(x)))
        reduced = q_max if q_max > 0 else 1.0
        if mode == 'legacy_raw':
            scale = 1.0
        elif mode == 'normalized':
            scale = reduced
        else:
            scale = 1.0 if self._raw_fit_reproduces_points(x) else reduced
        self.curve_fit_scale_used = scale
        return scale

    def _raw_fit_reproduces_points(self, x):
        """Vrai si le polynome ajuste sur debits bruts rend ses points."""
        from sklearn.linear_model import LinearRegression
        from sklearn.preprocessing import PolynomialFeatures
        xt = PolynomialFeatures(degree=len(x) - 1).fit_transform(x)
        for values in (self.Y_hmt, self.Y_eta):
            y = np.asarray(values, dtype=float).reshape(-1, 1)
            ecart = float(np.max(np.abs(
                LinearRegression().fit(xt, y).predict(xt) - y)))
            ref = float(np.max(np.abs(y)))
            if ecart > self.RAW_FIT_TOLERANCE * (ref if ref > 0 else 1.0):
                return False
        return True

    def _fit_characteristic(self):
        """Ajuste la courbe caracteristique (HMT & rendement) par regression polynomiale
        (scikit-learn) sur self.X_F / self.Y_hmt / self.Y_eta et prepare le trace.
        Utilise par le mode 'debit impose' pour rendre la courbe proposee tracable."""
        from sklearn.linear_model import LinearRegression
        from sklearn.preprocessing import PolynomialFeatures
        from sklearn.metrics import mean_squared_error, r2_score

        self.X_F = np.asarray(self.X_F)
        max_x = np.max(self.X_F)
        self.Y_hmt = np.asarray(self.Y_hmt)
        self.max_Y_hmt = np.max(self.Y_hmt)
        self.Y_eta = np.asarray(self.Y_eta)

        # reshape et non [:, np.newaxis] : un second calcul relit des tableaux
        # deja en colonne (VB60).
        self.X_F = self.X_F.reshape(-1, 1)
        self.Y_hmt = self.Y_hmt.reshape(-1, 1)
        self.Y_eta = self.Y_eta.reshape(-1, 1)

        self.nb_degree = len(self.X_F) - 1
        self.polynomial_features = _ScaledPolynomialFeatures(
            self.nb_degree, self._curve_fit_scale())
        X_TRANSF = self.polynomial_features.fit_transform(self.X_F)

        self.model_hmt = LinearRegression()
        self.model_eta = LinearRegression()
        self.model_hmt.fit(X_TRANSF, self.Y_hmt)
        self.model_eta.fit(X_TRANSF, self.Y_eta)

        pred = self.model_hmt.predict(X_TRANSF)
        self.rmse_hmt = np.sqrt(mean_squared_error(self.Y_hmt, pred))
        self.r2_hmt = r2_score(self.Y_hmt, pred)

        self.x_new_min = 0.0
        base_max = 1.05 * max_x
        self.x_new_max = max(base_max, 1.2 * self.F_m3h) if self.F_m3h is not None else base_max
        self.X_NEW = np.linspace(self.x_new_min, self.x_new_max, 100)[:, np.newaxis]
        X_NEW_TRANSF = self.polynomial_features.fit_transform(self.X_NEW)
        self.Y_hmt_NEW = self.model_hmt.predict(X_NEW_TRANSF)
        self.Y_eta_NEW = self.model_eta.predict(X_NEW_TRANSF)

    def _verifier_courbe(self):
        """X_F, Y_hmt et Y_eta de meme longueur (4 points par defaut) -- VB49."""
        n = {nom: 4 if getattr(self, nom) is None else int(np.size(getattr(self, nom)))
             for nom in ('X_F', 'Y_hmt', 'Y_eta')}
        if len(set(n.values())) > 1:
            refuser(self, "Pump : courbe caracteristique incoherente, un point par debit attendu ; "
                    "recu %s" % ", ".join("%s : %d" % kv for kv in n.items()))

    def calculate (self):
        if self.IsenEff is None and self.F_impose is None:
            self._verifier_courbe()
        # Marquer qu'on est en train de calculer pour éviter le callback
        stamp(self)
        self._calculating = True

        logger.info(
            "pump_calculate_start inlet_pressure_pa=%s inlet_flow_kgs=%s pdischarge_bar=%s isen_eff=%s flow_imposed=%s",
            getattr(self.Inlet, "P", None),
            getattr(self.Inlet, "F", None),
            self.Pdischarge_bar,
            self.IsenEff,
            self.F_impose,
        )

        if self.Pdischarge_bar is not None:
            self.Pdischarge=self.Pdischarge_bar*100000

        # === MODE DEBIT IMPOSE / THERMODYNAMIQUE (court-circuite la courbe) ===
        # Actif si IsenEff est defini (cycle de puissance) OU si F_impose est fourni
        # (test a debit constant : pompe supposee selectionnee pour ce debit). La T de
        # refoulement est un RESULTAT de la compression liquide isentropique. En prime,
        # une courbe de pompe IDEALE passant par le point (Q*, HMT*) est proposee, ce qui
        # permet d'utiliser le MEME modele en dimensionnement ET en simulation d'une pompe.
        if self.IsenEff is not None or self.F_impose is not None:
            f = self.Inlet.fluid
            if self.F_impose is not None:
                self.Inlet.F = self.F_impose   # debit impose (bypass courbe)
            eta = self.IsenEff if self.IsenEff is not None else 0.7
            HP = self.Pdischarge if self.Pdischarge is not None else self.Inlet.P
            s1 = ThermoPropsSI('S', 'P', self.Inlet.P, 'H', self.Inlet.h, f)
            self.Ho_is = ThermoPropsSI('H', 'P', HP, 'S', s1, f)
            self.Ho = self.Inlet.h + (self.Ho_is - self.Inlet.h) / eta
            self.To = ThermoPropsSI('T', 'P', HP, 'H', self.Ho, f)
            self.Ti_degC = -273.15 + ThermoPropsSI('T', 'P', self.Inlet.P, 'H', self.Inlet.h, f)
            self._etat_aspiration = (f, self.Inlet.P, self.Inlet.h)
            self.eta = eta
            # Outlet (debit impose, callback neutralise pendant l'ecriture de P)
            self.Outlet.fluid = f
            self.Outlet.h = self.Ho
            self.Outlet.F = self.Inlet.F
            original_callback = self.Outlet.callback
            self.Outlet.callback = None
            self.Outlet.P = HP
            self.Outlet.callback = original_callback
            self.W_pump = self.Inlet.F * (self.Ho - self.Inlet.h) if self.Inlet.F is not None else None
            self.Q_pump = self.W_pump
            self.W_hydraulic = (self.W_pump * eta
                                if self.W_pump is not None else None)

            # --- Courbe de pompe IDEALE proposee pour ce point de fonctionnement ---
            # (dimensionnement : quelle pompe choisir pour assurer Q* a HMT*)
            self.delta_p = HP - self.Inlet.P
            if self.Inlet.F is not None and self.Inlet.F > 0 and self.delta_p > 0:
                rho = self._rho_inlet()
                self.F_m3s = self.Inlet.F / rho
                self.F_m3h = self.F_m3s * 3600.0
                self.hmt = self.delta_p / (rho * 9.81)
                self.X_F, self.Y_hmt, self.Y_eta = self._propose_ideal_curve(
                    self.F_m3h, self.hmt, eta_bep=eta)
                try:
                    self._fit_characteristic()   # rend la courbe proposee tracable
                except Exception:
                    logging.getLogger(__name__).info("Erreur contournée : pompe : courbe proposée non ajustée", exc_info=True)

            self.df = pd.DataFrame(
                {'Pump': [self.Timestamp, f, self.Inlet.F, round(self.Inlet.P/1e5, 3),
                          round(HP/1e5, 3), round(self.To-273.15, 3), eta,
                          (self.W_pump/1000.0 if self.W_pump is not None else None)]},
                index=['Timestamp', 'pump_fluid', 'pump_F_kgs', 'P_aspiration_bar',
                       'P_refoulement_bar', 'T_refoulement_degC', 'eta_is', 'W_pump_kW'])
            if hasattr(self, '_calculating'):
                delattr(self, '_calculating')
            return

        self.Ti_degC=-273.15+ThermoPropsSI("T", "P", self.Inlet.P, "H", self.Inlet.h, self.Inlet.fluid)
        self._etat_aspiration = (self.Inlet.fluid, self.Inlet.P, self.Inlet.h)
        #print("Ti_degC",self.Ti_degC)
        if self.Inlet.F is not None:
            self.F_m3s =self.Inlet.F/self._rho_inlet()
            self.F_m3h=self.F_m3s*3600
        # Second calcul a refoulement impose : Inlet.F est alors le RESULTAT du
        # premier. Repartir de ce point fait sauter la recherche (|ecart| n'y
        # est pas derivable) sur une autre branche : 12,88 puis 210,5 m3/h au
        # troisieme appel, donnees inchangees (VB60, 23/12/2026). On repart du
        # debit de depart : un recalcul rend la valeur d'une pompe neuve.
        if self.Pdischarge is not None:
            if (self._debit_ecrit is not None and self.Inlet.F is not None
                    and abs(self.Inlet.F - self._debit_ecrit)
                    <= 1e-9 * abs(self._debit_ecrit)):
                self.F_m3h = self._debit_depart
            else:
                self._debit_depart = getattr(self, 'F_m3h', None)
        #print("F_m3s",self.F_m3s)

        

        
    #     # outlet connector calculation
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=self.Inlet.h
        self.Outlet.F=self.Inlet.F
        
        # Désactiver temporairement le callback pour éviter les boucles infinies
        original_callback = self.Outlet.callback
        self.Outlet.callback = None
        
        self.Outlet.P=self.Inlet.P
        
        # Réactiver le callback après l'initialisation
        self.Outlet.callback = original_callback


        #Corrélation de la courbe caractéristique de la pompe
        #pip install scikit-learn
        from sklearn.linear_model import LinearRegression  
        from sklearn.preprocessing import PolynomialFeatures 
        from sklearn.metrics import mean_squared_error, r2_score



        #----------------------------------------------------------------------------------------#
        # Step 1: training data
        if self.X_F is None:
            self.X_F = [7,50,100,150]
        if self.Y_hmt is None:
            self.Y_hmt = [12,60,80,68]
        if self.Y_eta is None:
            self.Y_eta = [0.5,0.7,0.5,0.4]
        
       
        #print(max(self.X_F))
        self.X_F = np.asarray(self.X_F)
        max_x=np.max(self.X_F)
        self.Y_hmt = np.asarray(self.Y_hmt)
        self.max_Y_hmt=np.max(self.Y_hmt)
        self.Y_eta = np.asarray(self.Y_eta)
        max_Y_eta=np.max(self.Y_eta)


        # reshape et non [:, np.newaxis] : au second calculate() ces tableaux
        # sont deja en colonne et prenaient une troisieme dimension, refusee
        # par PolynomialFeatures (VB60, 23/12/2026).
        self.X_F = self.X_F.reshape(-1, 1)
        self.Y_hmt = self.Y_hmt.reshape(-1, 1)
        self.Y_eta = self.Y_eta.reshape(-1, 1)


        #----------------------------------------------------------------------------------------#
        # Step 2: data preparation

        self.nb_degree = len(self.X_F)-1

        self.polynomial_features = _ScaledPolynomialFeatures(
            self.nb_degree, self._curve_fit_scale())

        X_TRANSF = self.polynomial_features.fit_transform(self.X_F)
       

        #----------------------------------------------------------------------------------------#
        # Step 3: define and train a model

        self.model_hmt = LinearRegression()
        self.model_eta = LinearRegression()

        #self.model_hmt.fit(X_TRANSF, self.Y_hmt)
        self.model_hmt.fit(X_TRANSF, self.Y_hmt)
        self.model_eta.fit(X_TRANSF, self.Y_eta)

        #----------------------------------------------------------------------------------------#
        # Step 4: calculate bias and variance

        self.Y_hmt_NEW = self.model_hmt.predict(X_TRANSF)
        self.Y_eta_NEW = self.model_eta.predict(X_TRANSF)

        self.rmse_hmt = np.sqrt(mean_squared_error(self.Y_hmt,self.Y_hmt_NEW))
        self.r2_hmt = r2_score(self.Y_hmt,self.Y_hmt_NEW)
        #print('RMSE: ', self.rmse_hmt)
        #print('R2: ', self.r2_hmt)

        rmse_eta = np.sqrt(mean_squared_error(self.Y_eta,self.Y_eta_NEW))
        r2_eta = r2_score(self.Y_eta,self.Y_eta_NEW)
        #print('RMSE: ', rmse_eta)
        #print('R2: ', r2_eta)

        #----------------------------------------------------------------------------------------#
        # Step 5: prediction

        self.x_new_min = 0.0
        # Étendre la plage pour inclure les points de fonctionnement potentiels
        base_max = 1.05 * max_x
        if self.F_m3h is not None:
            # S'assurer que le point de fonctionnement est dans la plage
            self.x_new_max = max(base_max, 1.2 * self.F_m3h)
        else:
            self.x_new_max = base_max

        self.X_NEW = np.linspace(self.x_new_min, self.x_new_max, 100)
        self.X_NEW = self.X_NEW[:,np.newaxis]
        #print(self.X_NEW)

        X_NEW_TRANSF = self.polynomial_features.fit_transform(self.X_NEW)
   

        self.Y_hmt_NEW = self.model_hmt.predict(X_NEW_TRANSF)
        self.Y_eta_NEW = self.model_eta.predict(X_NEW_TRANSF)

        #calculer hmt et delta_p pour le point de fonctionnement self.m3/h
        if self.F_m3h is not None and self.Pdischarge is None:
            self.calculate_hmt()

        if self.Pdischarge is not None:
            self.calculate_flow_rate()
            # Ensure outlet flow carries the curve/network operating point.
            self.Outlet.F = self.Inlet.F
            self._propagate_operating_flow_upstream()
        
        if self.F_m3h is not None:
            self.calculate_eta()

        dp = (self.Pdischarge - self.Inlet.P if self.Pdischarge is not None
              else self.delta_p)
        self._verifier_rendement()
        self.Q_pump = self.F_m3s * dp / self.eta

        # 10/11/2026 : `Q_pump` est, malgre son nom, la puissance A L'ARBRE en
        # watts (debit-volume x delta_p / rendement) -- pas une chaleur, et pas
        # la puissance hydraulique. `W_pump`, le meme resultat sous son nom
        # juste, n'etait rempli qu'en mode debit impose et restait None sur la
        # courbe. Il l'est maintenant dans les deux modes, et la puissance
        # hydraulique (utile, sans le rendement) est publiee a part.
        self.W_pump = self.Q_pump
        self.W_hydraulic = self.F_m3s * dp

        logger.info(
            "pump_calculate_result inlet_pressure_pa=%s outlet_pressure_pa=%s delta_p_pa=%s hmt_m=%s eta=%s flow_m3h=%s flow_m3s=%s power_w=%s",
            getattr(self.Inlet, "P", None),
            getattr(self.Outlet, "P", None),
            getattr(self, "delta_p", None),
            getattr(self, "hmt", None),
            getattr(self, "eta", None),
            getattr(self, "F_m3h", None),
            getattr(self, "F_m3s", None),
            getattr(self, "Q_pump", None),
        )

        # Désactiver temporairement le callback pour mettre à jour Outlet.P
        original_callback = self.Outlet.callback
        self.Outlet.callback = None
        
        # Mettre à jour la pression de sortie
        if self.Pdischarge is not None:
            self.Outlet.P = self.Pdischarge
        else:
            self.Outlet.P = self.Inlet.P + self.delta_p

        logger.info(
            "pump_calculate_outlet inlet_pressure_pa=%s outlet_pressure_pa=%s outlet_flow_kgs=%s outlet_enthalpy=%s",
            getattr(self.Inlet, "P", None),
            getattr(self.Outlet, "P", None),
            getattr(self.Outlet, "F", None),
            getattr(self.Outlet, "h", None),
        )
        
        # Réactiver le callback
        self.Outlet.callback = original_callback

        self._etat_de_refoulement(self.Outlet.P - self.Inlet.P)

        # Fin du calcul initial, autoriser les callbacks
        if hasattr(self, '_calculating'):
            delattr(self, '_calculating')

        #-----------------------------------------------------------------------------------------#
        # sortir les résultats sous forme de dataframe avec le débit volumique et la hauteur manométrique du point de fonctionnement

        # Story 80-16 (AC7) : le polynome est ajuste au degre n-1 sur n points,
        # il passe donc EXACTEMENT par tous les points -- c'est une
        # interpolation de Lagrange, pas une regression. Hors de l'intervalle
        # des points fournis il extrapole au degre n-1, sans borne. On le
        # SIGNALE sans rien borner : borner rendrait une HMT plafonnee, donc un
        # point de fonctionnement faux mais plausible (meme regle que
        # velocity_status() livre par 80-6). Attribut AJOUTE, aucune sortie
        # existante n'est touchee.
        try:
            self.extrapolated = pump_hydraulics.is_extrapolated(
                self.F_m3h, [float(q) for q in np.ravel(self.X_F)])
        except Exception:
            self.extrapolated = False

        self._tableau_courbe()


    # ---------------------------------------------------------------------
    # Story 80-16 : NPSH et similitude. Methodes ADDITIVES -- aucune n'est
    # appelee par calculate(), aucune ne modifie une sortie existante.
    # ---------------------------------------------------------------------

    def compute_npsh(self):
        """Calcule le NPSH DISPONIBLE et le confronte au NPSH requis fourni.

        NPSH_disp = (p_amont - p_vapeur)/(rho.g) + z_aspiration - dH_aspiration

        La pression de vapeur saturante vient de CoolProp -- jamais d'une
        correlation maison. Renseigne `npsh_available`, `npsh_margin`,
        `cavitation_state` et `npsh_warning`, et les rend en dictionnaire.

        ⚠️ `npsh_required` est une DONNEE CONSTRUCTEUR : sans elle, seul le
        NPSH disponible est calcule et la marge reste None. Cette classe ne
        produit JAMAIS un NPSH requis -- les courbes de cavitation ne
        s'obtiennent qu'experimentalement (TI B 4 313, 1994, p.4).

        La temperature d'aspiration est celle du port `Inlet` AU MOMENT de
        l'appel : si fluide, pression ou enthalpie ont change depuis le
        dernier calculate(), elle est relue en (P, h) au lieu de reprendre
        l'ancienne `Ti_degC` (VB60, 23/12/2026 : le NPSH d'une eau passee de
        20 a 95 degC restait celui de 20 degC, sans message). `Ti_degC`, sortie
        de calculate(), n'est pas reecrite.

        ⚠️ Ce que publie un catalogue est le (NPSH)_C a 3 % de chute de
        hauteur, un critere conventionnel parmi huit. A marge NULLE la pompe
        CAVITE DEJA. Voir `pump_hydraulics.NPSH_C_CONVENTION`.
        """
        p_in = self.p_inlet_npsh if self.p_inlet_npsh is not None else self.Inlet.P
        if p_in is None:
            raise ValueError(
                "NPSH : pression amont inconnue. Renseigner Inlet.P ou "
                "p_inlet_npsh (Pa absolus).")
        if self.Inlet.fluid is None:
            raise ValueError("NPSH : le fluide d'aspiration doit etre defini.")
        t_suction = self.Ti_degC
        if self._aspiration_modifiee():
            t_suction = ThermoPropsSI('T', 'P', self.Inlet.P, 'H',
                                      self.Inlet.h, self.Inlet.fluid) - 273.15
        elif t_suction is None:
            t_suction = ThermoPropsSI('T', 'P', p_in, 'H', self.Inlet.h,
                                      self.Inlet.fluid) - 273.15
        t_k = t_suction + 273.15
        # Pression de vapeur saturante et masse volumique du LIQUIDE SATURE
        # a la temperature d'aspiration (Q=0), par CoolProp.
        p_v = ThermoPropsSI('P', 'T', t_k, 'Q', 0, self.Inlet.fluid)
        rho = ThermoPropsSI('D', 'T', t_k, 'Q', 0, self.Inlet.fluid)

        self.npsh_available = pump_hydraulics.npsh_available(
            p_in, p_v, rho, z_suction=self.z_suction,
            dh_suction=self.dh_suction)

        required, origin, note = self._npsh_required_at_operating_point()
        self.npsh_required_used = required

        if required is None:
            self.npsh_margin = None
            self.cavitation_state = None
            self.npsh_warning = pump_hydraulics.NPSH_C_CONVENTION
        else:
            state, margin, warning = pump_hydraulics.cavitation_status(
                self.npsh_available, required)
            self.cavitation_state = state
            self.npsh_margin = margin
            self.npsh_warning = warning
        if note:
            self.npsh_warning = note + " " + self.npsh_warning

        return {
            'npsh_available': self.npsh_available,
            'npsh_required': required,
            'npsh_required_origin': origin,
            'npsh_margin': self.npsh_margin,
            'cavitation_state': self.cavitation_state,
            'p_vapor': p_v,
            'rho': rho,
            'warning': self.npsh_warning,
        }

    def _aspiration_modifiee(self):
        """Vrai si le port d'aspiration a change depuis le dernier calculate()."""
        return (self._etat_aspiration is not None
                and self.Inlet.P is not None and self.Inlet.h is not None
                and self._etat_aspiration
                != (self.Inlet.fluid, self.Inlet.P, self.Inlet.h))

    def _debit_perime(self):
        """Vrai si `F_m3h` ne correspond plus au debit porte par `Inlet`."""
        if (self._etat_aspiration is None or self.Inlet.F is None
                or self.Inlet.P is None or self.Inlet.h is None):
            return False
        actuel = self.Inlet.F / self._rho_inlet() * 3600.0
        return abs(actuel - self.F_m3h) > 1e-6 * max(abs(self.F_m3h), 1e-12)

    def _npsh_required_at_operating_point(self):
        """NPSH requis RETENU pour le point de fonctionnement.

        Rend (valeur, origine, note) :

          - sans courbe : le scalaire `npsh_required` tel quel, origine
            'scalar' (ou None s'il n'est pas renseigne) -- comportement
            d'avant le 10/11/2026, inchange ;
          - avec `X_npsh` / `Y_npsh` : la courbe constructeur RELUE au debit
            `F_m3h`, origine 'curve'
            (`pump_hydraulics.interpolate_constructor_curve`).

        Hors de la courbe, ou sans debit de fonctionnement, la valeur est
        None et la `note` dit pourquoi : la marge n'est alors PAS evaluee,
        plutot qu'evaluee sur une valeur extrapolee. Le NPSH disponible, lui,
        reste calcule.

        Leve ValueError si le scalaire ET la courbe sont renseignes, ou si
        la courbe est mal formee.
        """
        if self.X_npsh is None and self.Y_npsh is None:
            if self.npsh_required is None:
                return None, None, None
            return self.npsh_required, 'scalar', None
        if self.X_npsh is None or self.Y_npsh is None:
            raise ValueError(
                "NPSH requis : la courbe demande X_npsh (m3/h) ET Y_npsh (m).")
        if self.npsh_required is not None:
            raise ValueError(
                "NPSH requis : `npsh_required` (scalaire) et la courbe "
                "X_npsh / Y_npsh sont renseignes tous les deux. N'en garder "
                "qu'un : rien ne dirait lequel a servi a la marge.")
        xs = [float(q) for q in np.ravel(self.X_npsh)]
        ys = [float(v) for v in np.ravel(self.Y_npsh)]
        flow = getattr(self, 'F_m3h', None)
        if flow is None:
            # la courbe est tout de meme controlee, pour ne pas taire une
            # saisie fausse jusqu'au premier calcul
            pump_hydraulics.interpolate_constructor_curve(xs[0], xs, ys)
            return None, 'curve', (
                "NPSH requis NON EVALUE : le debit de fonctionnement est "
                "inconnu (appeler calculate() d'abord).")
        if self._debit_perime():
            return None, 'curve', (
                "NPSH requis NON EVALUE, marge non calculee : l'aspiration a "
                "change depuis le dernier calcul, le debit de fonctionnement "
                "est perime (rappeler calculate()).")
        try:
            value = pump_hydraulics.interpolate_constructor_curve(
                float(flow), xs, ys)
        except pump_hydraulics.OutOfCurveError as exc:
            return None, 'curve', (
                "NPSH requis NON EVALUE, marge non calculee : %s." % exc)
        return value, 'curve', None

    def transpose_speed(self, omega_new, omega_ref=None):
        """Transpose la courbe fournie a une autre vitesse de rotation.

        Theoreme de Rateau, TI B 4 402, 1991, p.7 : a ouverture constante et
        sur une MEME machine, q_V ~ omega, E ~ omega^2, P_i ~ omega^3, le
        rendement interne restant INVARIANT. Le rendement n'est donc pas
        transpose : c'est l'enonce, pas un oubli.

        ⚠️ REFUSE de transposer si `cavitation_state` vaut 'cavitation' :
        la cavitation invalide les lois de similitude (B 4 402, p.11). Le
        refus est d'autant plus utile que reduire la vitesse RAPPROCHE du
        seuil de cavitation -- le domaine ou l'on transpose est justement
        celui ou la transposition cesse d'etre valable.

        ⚠️ CE N'EST PAS UN ROGNAGE DE ROUE. Karassik (Pump Handbook, 4e ed.,
        2008, p.158) previent que les hypotheses des lois d'affinite y sont
        << rarely if ever fulfilled in practice >>, et le theoreme de Rateau
        porte sur une machine a vitesse variable, pas sur une roue rognee.
        Aucune methode de rognage n'est fournie ici : voir `Pump.PumpSelectionDesign`.

        Rend un dictionnaire de listes ; l'objet n'est PAS modifie.
        """
        ref = omega_ref if omega_ref is not None else self.omega_ref
        flows = None if self.X_F is None else [float(q) for q in np.ravel(self.X_F)]
        heads = None if self.Y_hmt is None else [float(h) for h in np.ravel(self.Y_hmt)]
        return pump_hydraulics.transpose_speed(
            ref, omega_new, flows=flows, heads=heads,
            cavitating=(self.cavitation_state == 'cavitation'))

    def calculate_eta(self):
        """
        Calcule le rendement (eta) de la pompe en fonction du débit volumique (F_m3h)
        en utilisant la corrélation.

        Returns:
            float: Rendement (eta) de la pompe.
        """
        if self.model_eta is None:
            raise ValueError("Le modèle de rendement (eta) doit être entraîné avant de l'utiliser.")

        if self.F_m3h is None:
            raise ValueError("Le débit volumique (F_m3h) doit être calculé avant de prédire le rendement.")

        # Transformer le débit volumique pour le modèle
        F_m3h_array = np.array([[self.F_m3h]])  # Assurez-vous que F_m3h est un tableau 2D
        F_transformed = self.polynomial_features.transform(F_m3h_array)

        # Prédire le rendement
        self.eta = self.model_eta.predict(F_transformed)[0][0]
        return self.eta

    def calculate_flow_rate(self):
        """
        Calcule le débit volumique (F_m3h) en fonction des pressions d'entrée et de sortie,
        et de la hauteur manométrique calculée à partir de la corrélation.

        Returns:
            float: Débit volumique (F_m3h) en m³/h.
        """
        if self.Inlet.P is None or self.Pdischarge is None:
            raise ValueError("Les pressions d'entrée et de sortie doivent être définies.")

        if self.model_hmt is None:
            raise ValueError("Le modèle de hauteur manométrique (Hmt) doit être entraîné avant de l'utiliser.")

        # Calculer la hauteur manométrique (Hmt) à partir des pressions
        rho = self._rho_inlet()
        g = 9.81  # Accélération gravitationnelle en m/s²
        self.delta_p = self.Pdischarge - self.Inlet.P
        self.hmt = self.delta_p / (rho * g)
        # print("Hauteur manométrique calculée (self.hmt):", self.hmt)

        # Fonction d'erreur pour minimisation
        def error_function(F_m3h):
            """
            Fonction d'erreur pour la minimisation.
            Compare la hauteur manométrique prédite avec la hauteur calculée.
            """
            F_m3h_array = np.array(F_m3h).reshape(-1, 1)  # Convertir en tableau 2D
            F_transformed = self.polynomial_features.transform(F_m3h_array)
            hmt_predicted = self.model_hmt.predict(F_transformed)[0][0]
            return abs(hmt_predicted - self.hmt)

        # Estimation initiale et bornes
        initial_guess = self.F_m3h if self.F_m3h is not None else self.X_F[0][0]  # Utiliser une estimation existante ou le premier point
        bounds = [(0.1, 1.5 * max(self.X_F))]  # Débit volumique entre 0.1 et 1.5 fois le maximum des données

        # Recherche numérique pour minimiser l'erreur
        result = minimize(
            error_function,
            x0=initial_guess,
            bounds=bounds,
            method='L-BFGS-B',  # Méthode robuste pour les problèmes avec bornes
            options={'ftol': 1e-6}  # Tolérance plus stricte pour une meilleure précision
        )

        result = self._check_operating_point(result, error_function,
                                             initial_guess, bounds[0])

        if result.success:
            self.F_m3h = result.x[0]
            # Convert operating flow to mass flow and keep the inlet port aligned.
            self.F_m3s = self.F_m3h / 3600.0
            self.Inlet.F = self.F_m3s * rho
            self._debit_ecrit = self.F_m3s * rho
            # print("Débit volumique calculé (self.F_m3h):", self.F_m3h)
        else:
            if self.F_m3h is not None and np.isfinite(float(self.F_m3h)):
                logger.warning(
                    "pump_flow_solver_fallback message=%s using_previous_flow_m3h=%s",
                    result.message,
                    self.F_m3h,
                )
                self.F_m3s = self.F_m3h / 3600.0
                self.Inlet.F = self.F_m3s * rho
            else:
                raise ValueError(
                    f"La recherche numérique pour le débit volumique a échoué : {result.message}"
                )


    #: Ecart (m, relatif a max(1, |HMT|)) au-dela duquel le debit rendu par
    #: la minimisation n'est PAS sur la courbe. Choix numerique, sans source :
    #: une minimisation aboutie est a 1e-6 m ou mieux, une minimisation
    #: bloquee est a plusieurs metres.
    OPERATING_POINT_TOLERANCE = 1e-3

    def _check_operating_point(self, result, error_function, initial_guess,
                               bound):
        """Controle le debit rendu par la minimisation, et le REPARE s'il
        n'est pas sur la courbe (10/11/2026).

        La recherche historique minimise |HMT_courbe(Q) - HMT_demandee| par
        une methode a gradient. Deux cas la laissaient rendre, SANS LE DIRE,
        un debit qui n'est pas sur la courbe :

          - depart sur un point STATIONNAIRE de la courbe (son sommet) : le
            gradient y est nul, la recherche s'arrete ou elle a commence et
            se declare reussie. Releve dans une scene reelle : le debit
            restait a 54,07 m3/h pour 3, 3,5, 5 et 8 bar de refoulement ;
          - hauteur demandee qu'AUCUN debit ne fournit (au-dessus de la
            hauteur maximale de la courbe) : la recherche s'arrete sur une
            borne, avec plusieurs dizaines de metres d'ecart.

        Le resultat historique est GARDE tel quel quand il est sur la courbe
        (aucune valeur existante ne bouge). Sinon la courbe est balayee sur
        tout l'intervalle de recherche et la racine est resserree par
        dichotomie (brentq) ; s'il y en a plusieurs, on retient celle de la
        branche DESCENDANTE la plus proche du depart -- la branche montante
        d'une courbe en cloche n'est pas un point de fonctionnement stable.

        S'il n'y a AUCUNE racine, le debit historique est laisse en place
        mais `operating_point_found` passe a False et
        `operating_point_warning` dit pourquoi : a l'appelant de refuser le
        resultat (le noeud PyqtSimulator le refuse).
        """
        from scipy.optimize import brentq

        self.operating_point_found = True
        self.operating_point_warning = None
        tol = self.OPERATING_POINT_TOLERANCE * max(1.0, abs(float(self.hmt)))
        if result.success and float(error_function(result.x)) <= tol:
            return result

        def gap(q):
            x = self.polynomial_features.transform(np.array([[float(q)]]))
            return float(self.model_hmt.predict(x)[0][0]) - float(self.hmt)

        lo, hi = float(bound[0]), float(np.ravel(bound[1])[0])
        qs = np.linspace(lo, hi, 601)
        gs = [gap(q) for q in qs]
        roots = []
        for i in range(len(qs) - 1):
            if gs[i] == 0.0:
                roots.append((qs[i], gs[i - 1] > 0 if i else True))
            elif gs[i] * gs[i + 1] < 0:
                roots.append((brentq(gap, qs[i], qs[i + 1], xtol=1e-12),
                              gs[i] > 0))
        if not roots:
            h_max = max(gs) + float(self.hmt)
            h_min = min(gs) + float(self.hmt)
            self.operating_point_found = False
            self.operating_point_warning = (
                "aucun debit de la courbe ne fournit la hauteur demandee "
                "(%.2f m) : sur [%.4g ; %.4g] m3/h la courbe va de %.2f a "
                "%.2f m. La pression de refoulement imposee est hors de "
                "portee de cette pompe." % (float(self.hmt), lo, hi,
                                            h_min, h_max))
            logger.warning("pump_no_operating_point %s",
                           self.operating_point_warning)
            warnings.warn("Pump : " + self.operating_point_warning, stacklevel=4)   # VB49
            return result
        start = float(np.ravel(initial_guess)[0])
        descending = [r for r in roots if r[1]] or roots
        q_star = min(descending, key=lambda r: abs(r[0] - start))[0]
        result.x = np.array([q_star])
        result.success = True
        return result

    def calculate_hmt(self):
        """
        Calcule la hauteur manométrique (Hmt) à partir de la corrélation pour X_F = self.F_m3h.

        Returns:
            float: Hauteur manométrique prédite (Hmt) en mètres.
        """
        if self.model_hmt is None:
            raise ValueError("Le modèle de hauteur manométrique (Hmt) doit être entraîné avant de l'utiliser.")

        if self.F_m3h is None:
            raise ValueError("Le débit volumique (F_m3h) doit être calculé avant de prédire Hmt.")

        # Transformer le débit volumique pour le modèle
        F_m3h_array = np.array([[self.F_m3h]])
        F_transformed = self.polynomial_features.transform(F_m3h_array)

        # Prédire la hauteur manométrique
        self.hmt = self.model_hmt.predict(F_transformed)[0][0]
        
            # Obtenir la densité du fluide à l'entrée
        rho = self._rho_inlet()

        # Accélération gravitationnelle
        g = 9.81  # m/s²

        # Calcul de la différence de pression
        self.delta_p = rho * g * self.hmt

    

        #----------------------------------------------------------------------------------------#
        # Step 6: Plotting

        
    def plot_pump_curve(self, figsize=(14, 10)):
        """
        Trace la courbe caractéristique de la pompe avec deux graphiques séparés :
        - Graphique supérieur : Hauteur manométrique (Hmt) et pression (ΔP)
        - Graphique inférieur : Rendement (eta)
        Affiche les points de construction, le point de fonctionnement avec correspondance entre les deux graphiques.
        """
        # Import LOCAL (invariant n.5, 2026-11-09) : importer le modele de
        # pompe ne doit pas charger pyplot -- tout `import ThermodynamicCycles`
        # (donc le solveur nodal) le chargeait, ce qui est proscrit dans un
        # serveur (choix du moteur graphique, Tk hors du fil principal).
        import matplotlib.pyplot as plt

        # Calculer la densité du fluide pour convertir Hmt en bar
        rho = self._rho_inlet()
        g = 9.81  # Accélération gravitationnelle en m/s²
        
        # Convertir les données en pression (bar)
        Y_pressure_NEW = self.Y_hmt_NEW * rho * g / 100000  # Conversion Hmt → bar
        Y_pressure_points = self.Y_hmt.flatten() * rho * g / 100000
        
        # Créer une figure avec deux sous-graphiques
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize, sharex=True)
        fig.suptitle('COURBE CARACTÉRISTIQUE DE LA POMPE', fontsize=16, fontweight='bold')
        
        # ========================================================================
        # GRAPHIQUE 1 : HAUTEUR MANOMÉTRIQUE ET PRESSION
        # ========================================================================
        
        # Courbe HMT
        line_hmt = ax1.plot(self.X_NEW, self.Y_hmt_NEW, color='#FF6B35', linewidth=3, 
                            label='Courbe HMT (corrélation)', zorder=5)
        ax1.set_ylabel('Hauteur Manométrique (m)', color='#FF6B35', fontsize=12, fontweight='bold')
        ax1.tick_params(axis='y', labelcolor='#FF6B35', labelsize=10)
        ax1.grid(True, alpha=0.3, linestyle='--')
        
        # Axe secondaire pour la pression
        ax1_pressure = ax1.twinx()
        ax1_pressure.plot(self.X_NEW, Y_pressure_NEW, color='#004E89', linewidth=3, 
                         linestyle='--', label='Courbe ΔP (bar)', alpha=0.7, zorder=5)
        ax1_pressure.set_ylabel('Pression ΔP (bar)', color='#004E89', fontsize=12, fontweight='bold')
        ax1_pressure.tick_params(axis='y', labelcolor='#004E89', labelsize=10)
        
        # Points de construction caractéristiques (HMT)
        ax1.scatter(self.X_F.flatten(), self.Y_hmt.flatten(), color='#FF6B35', 
                   s=150, marker='s', edgecolors='black', linewidth=2, 
                   label='Points construction HMT', zorder=10)
        
        # Annotations pour les points de construction (HMT)
        for i, (x, y) in enumerate(zip(self.X_F.flatten(), self.Y_hmt.flatten())):
            ax1.annotate(f'P{i+1}\n{x:.1f} m³/h\n{y:.1f} m', 
                        xy=(x, y), xytext=(10, 10), textcoords='offset points',
                        fontsize=8, bbox=dict(boxstyle='round,pad=0.5', facecolor='#FF6B35', alpha=0.3),
                        arrowprops=dict(arrowstyle='->', color='#FF6B35', lw=1.5))
        
        # Point de fonctionnement (HMT)
        if self.F_m3h is not None and self.hmt is not None:
            pressure_operating = self.hmt * rho * g / 100000
            
            # Point sur HMT
            ax1.scatter([self.F_m3h], [self.hmt], color='red', s=300, marker='*', 
                       edgecolors='darkred', linewidth=2, label='Point fonctionnement', zorder=15)
            
            # Point sur pression
            ax1_pressure.scatter([self.F_m3h], [pressure_operating], color='red', 
                                s=200, marker='*', edgecolors='darkred', linewidth=2, zorder=15)
            
            # Lignes de correspondance
            ax1.axvline(self.F_m3h, color='red', linestyle=':', linewidth=2, alpha=0.5, zorder=3)
            ax1.axhline(self.hmt, color='red', linestyle=':', linewidth=2, alpha=0.5, zorder=3)
            
            # Annotation du point de fonctionnement
            ax1.annotate(f'FONCTIONNEMENT\nQ = {self.F_m3h:.2f} m³/h\nHMT = {self.hmt:.2f} m\nΔP = {pressure_operating:.3f} bar',
                        xy=(self.F_m3h, self.hmt), xytext=(30, -30), textcoords='offset points',
                        fontsize=10, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.8', facecolor='red', alpha=0.2, edgecolor='darkred', linewidth=2),
                        arrowprops=dict(arrowstyle='->', color='red', lw=2))
        
        # Limites et légendes
        ax1.set_ylim(0, 1.1 * self.max_Y_hmt)
        ax1_pressure.set_ylim(0, 1.1 * max(Y_pressure_points))
        
        # Légendes combinées
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax1_pressure.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right', fontsize=9, framealpha=0.9)
        
        # ========================================================================
        # GRAPHIQUE 2 : RENDEMENT
        # ========================================================================
        
        # Courbe rendement
        ax2.plot(self.X_NEW, self.Y_eta_NEW * 100, color='#1B9C85', linewidth=3, 
                label='Courbe rendement (corrélation)', zorder=5)
        ax2.set_xlabel('Débit volumique (m³/h)', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Rendement η (%)', color='#1B9C85', fontsize=12, fontweight='bold')
        ax2.tick_params(axis='y', labelcolor='#1B9C85', labelsize=10)
        ax2.tick_params(axis='x', labelsize=10)
        ax2.grid(True, alpha=0.3, linestyle='--')
        
        # Points de construction caractéristiques (rendement)
        ax2.scatter(self.X_F.flatten(), self.Y_eta.flatten() * 100, color='#1B9C85', 
                   s=150, marker='s', edgecolors='black', linewidth=2,
                   label='Points construction η', zorder=10)
        
        # Annotations pour les points de construction (rendement)
        for i, (x, y) in enumerate(zip(self.X_F.flatten(), self.Y_eta.flatten())):
            ax2.annotate(f'P{i+1}\n{x:.1f} m³/h\n{y*100:.1f}%', 
                        xy=(x, y*100), xytext=(10, -15), textcoords='offset points',
                        fontsize=8, bbox=dict(boxstyle='round,pad=0.5', facecolor='#1B9C85', alpha=0.3),
                        arrowprops=dict(arrowstyle='->', color='#1B9C85', lw=1.5))
        
        # Point de fonctionnement (rendement)
        if self.F_m3h is not None and self.eta is not None:
            ax2.scatter([self.F_m3h], [self.eta * 100], color='red', s=300, marker='*',
                       edgecolors='darkred', linewidth=2, label='Point fonctionnement', zorder=15)
            
            # Lignes de correspondance
            ax2.axvline(self.F_m3h, color='red', linestyle=':', linewidth=2, alpha=0.5, zorder=3)
            ax2.axhline(self.eta * 100, color='red', linestyle=':', linewidth=2, alpha=0.5, zorder=3)
            
            # Annotation du point de fonctionnement
            ax2.annotate(f'FONCTIONNEMENT\nQ = {self.F_m3h:.2f} m³/h\nη = {self.eta*100:.2f}%',
                        xy=(self.F_m3h, self.eta * 100), xytext=(30, 15), textcoords='offset points',
                        fontsize=10, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.8', facecolor='red', alpha=0.2, edgecolor='darkred', linewidth=2),
                        arrowprops=dict(arrowstyle='->', color='red', lw=2))
        
        # Limites et légende - S'assurer que le point de fonctionnement est visible
        x_max_display = self.x_new_max
        if self.F_m3h is not None:
            x_max_display = max(x_max_display, self.F_m3h * 1.1)
        
        ax2.set_xlim(self.x_new_min, x_max_display)
        ax2.set_ylim(0, 105)
        ax2.legend(loc='upper right', fontsize=9, framealpha=0.9)
        
        # ========================================================================
        # INFORMATIONS SUPPLÉMENTAIRES
        # ========================================================================
        
        # Ajouter un encadré d'informations
        info_text = f'Corrélation polynomiale : degré {self.nb_degree}\n'
        info_text += f'RMSE (HMT) : {self.rmse_hmt:.4f} m\n'
        info_text += f'R² (HMT) : {self.r2_hmt:.4f}\n'
        info_text += f'Fluide : {self.Inlet.fluid} @ {self.Ti_degC:.1f}°C'
        
        fig.text(0.02, 0.02, info_text, fontsize=9, 
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                verticalalignment='bottom', horizontalalignment='left')
        
        # Ajuster l'espacement
        plt.tight_layout(rect=[0, 0.05, 1, 0.97])
        plt.show() 