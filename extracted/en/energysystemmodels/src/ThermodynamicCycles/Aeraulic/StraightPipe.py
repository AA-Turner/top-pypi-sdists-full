from datetime import datetime
import math

import pandas as pd

from ThermodynamicCycles.results_frame import finalize_df

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI


class Object:
    """Tronçon de gaine droite avec pertes linéaires + singulières.

    Diamètres de référence
    ----------------------
    - ``Diso = sqrt(4*S/pi)`` — même vitesse moyenne à même débit.
      MFA Ch2 « Distribution de l'air » (M. Pithoud, BTS FED 2, 2019/20), p.8, §2.1.
    - ``Dh = 4*S/p`` — même perte linéaire à même vitesse. **Seul diamètre qui
      entre dans le calcul** de `epsilon_r`, `Re`, `lambda_` et `delta_P`.
    - ``De`` — même perte linéaire à même débit. Grandeur **rapportée**
      uniquement : elle n'entre dans aucun calcul de perte de charge, ce que les
      deux sources imposent explicitement (ASHRAE 2021 SI ch.21 p.21.9, après
      l'éq. 25 : « Equations (18) and (19) must be used to determine pressure
      loss » ; MFA Ch2 p.11, dont l'exemple résolu calcule Re, lambda et j sur Dh).

    Deux définitions coexistent pour ``De`` en section rectangulaire ; elles
    diffèrent de ~1 % et l'attribut ``d_equiv_model`` choisit laquelle est
    rapportée. **Le défaut ne change pas : 'ashrae'.**

    - ``d_equiv_model='ashrae'`` (**défaut, comportement historique**) :
      ``De = 1.3*(a*b)^0.625/(a+b)^0.25``, corrélation d'Huebscher (1948),
      ASHRAE Handbook—Fundamentals 2021 SI, ch.21, éq. (25), p.21.9.
      Sur l'exemple 500 x 300 mm du cours : **419,98 mm**.
    - ``d_equiv_model='mfa'`` : ``De = (64*S^3/(pi^2*p))^(1/5)``,
      MFA Ch2, p.8-9, §2.1. Sur le même exemple : **423,84 mm** (les 424 mm du
      cours). Cette expression suppose lambda identique dans les deux conduits,
      ce qui est faux : sur l'exemple du cours, le rond équi-frottement exact
      vaut 420,6 mm, donc la corrélation ASHRAE en est 4,7 fois plus proche.
      Le mode 'mfa' sert à retrouver le chiffre du cours et des abaques.

    Les sections circulaire (``De = D``) et oblongue (formule générique, qui
    **est** celle du cours) ne dépendent pas de ``d_equiv_model`` : le cours ne
    propose pas d'alternative pour l'oblong.

    Frottement
    ----------
    - ``DeltaP_lin = lambda * (L/Dh) * (rho*u^2/2)`` ; ``j = DeltaP_lin / L``.
    - ``DeltaP_sing = xi * (rho*u^2/2)``.
    - ``friction_model='haaland'`` (défaut) : constante **3,7**, forme usuelle de
      Haaland — le cours écrit 3,71. Écart mesuré sur l'exemple 500 x 300 :
      0,015 % sur lambda. Les deux constantes sont justes ; aucune n'est modifiée.
    - ``friction_model='colebrook'`` : constante **3,71**, celle du cours
      (MFA Ch2, p.10, §2.2.1). C'est le mode dans lequel l'exemple résolu du
      cours est reproduit ; en 'haaland' lambda vaut 0,019192 contre 0,019466,
      soit 1,41 % d'écart.
    - ``epsilon = 0.00009`` m par défaut = catégorie « Average » d'ASHRAE
      (2021 SI, ch.21, Table 1 « Duct Roughness Factors », p.21.7 : acier
      galvanisé rond, joints à entraxe 1,22 m), cohérente avec le
      « acier galvanisé, 0,09 mm » de l'exemple du cours.

    Séries de diamètres normalisés et vitesses recommandées : voir
    ``ThermodynamicCycles.Aeraulic.duct_sizes``.

    VALIDATION
    ----------
    Trott & Welch, *Refrigeration and Air-Conditioning*, 3e éd. (2000), ch. 27
    (``trott_welch_2000``), test/Reference/test_vb179_gaine_rectangulaire_trott.py
    (25/12/2026, VB179), calculé / publié :
    * Example 27.3 p. 283-284, gaine de 700 x 400 mm, 2 m3/s d'air (abaque CIBSE) :
      7,143 / 7,1 m/s ; 0,985 / 1,0 Pa/m en 'haaland' (défaut), 0,997 en 'colebrook' ;
    * Example 27.4 p. 284, deux coudes de coefficient 0,28 (``xi_singular`` = 0,56),
      air à 1,2 kg/m3 : 17,14 / 16,94 Pa. ÉCART CONNU + 1,2 % : le livre calcule la
      pression dynamique avec la vitesse arrondie à 7,1 m/s ((7,143/7,1)² = 1,012).
    Hypothèses du test : air sec à 20 °C et 101 325 Pa, rugosité par défaut (0,09 mm).
    """

    INTERFACE = {'titre': 'Gaine droite', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre (section circulaire)', 'u': 'm', 'defaut': 0.2}, {'k': 'a', 'l': 'Largeur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'b', 'l': 'Hauteur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': 10.0}], 'choix': [{'k': 'shape', 'l': 'Forme de section', 'options': ['circular', 'rectangular', 'oblong'], 'defaut': 'circular'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'd_equiv', 'l': 'Diamètre équivalent', 'u': 'm'}, {'k': 'S', 'l': 'Section', 'u': 'm2'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.df = []

        # Géométrie
        self.shape = 'circular'  # circular | rectangular | oblong
        self._resolved_shape = 'circular'
        self.d_hyd = None  # m (forcé si circular)
        self.a = None  # m (rectangular/oblong major)
        self.b = None  # m (rectangular/oblong minor)
        self.S = None  # m2 section
        self.p_wet = None  # m périmètre mouillé

        # Dimensions dérivées (cours)
        self.d_iso = None  # m diamètre isocinétique/isométrique
        self.d_equiv = None  # m diamètre équivalent
        # Modèle de De en section rectangulaire : 'ashrae' (défaut historique,
        # corrélation d'Huebscher) | 'mfa' (formule du cours). Sans effet sur
        # les sections circulaire et oblongue, et sans effet sur delta_P.
        self.d_equiv_model = 'ashrae'

        # Hydraulique/aéraulique
        self.L = 1.0  # m longueur
        self.epsilon = 0.00009  # m rugosité absolue (acier galvanisé typique)
        # Story 80-10 : nommer le matériau au lieu de saisir epsilon à la main.
        # None -> epsilon garde EXACTEMENT 9e-5 m (comportement inchangé, cf. 80-6 :
        # valeur tracée à ASHRAE Fundamentals 2021 SI, ch.21, Table 1, p.21.7,
        # catégorie « Average »).
        # Renseigné -> epsilon vient de Rennels, Pipe Flow, 2e éd., Wiley 2022, ch.8,
        # p.94, Table 8.1, via ThermodynamicCycles.Hydraulic.crane_data.
        # ⚠️ Rennels tabule l'acier galvanisé à 1,5e-4 m, soit 1,67 fois le défaut
        # ASHRAE ci-dessus : les deux sources décrivent des états de surface
        # différents. Nommer le matériau CHANGE donc le résultat — c'est voulu,
        # et c'est pourquoi l'activation est explicite.
        self.material = None
        self.material_bound = None  # 'min' | 'max', requis quand la table donne un intervalle
        self.epsilon_r = None  # rugosité relative
        self.lambda_ = None  # facteur de friction Darcy
        self.friction_model = 'haaland'  # haaland | colebrook
        self.colebrook_tol = 1e-8
        self.colebrook_max_iter = 50

        # Pertes singulières
        self.xi_singular = 0.0
        self.singular_losses = []  # liste de xi supplémentaires

        # Propriétés / résultats
        self.delta_P = None
        self.delta_P_linear = None
        self.delta_P_singular = None
        self.j_linear = None  # Pa/m
        self.rho = None
        self.u = None
        self.mu = None
        self.eta = None
        self.Re = None

        # Overrides pratiques pour tests ou calculs hors CoolProp
        self.rho_override = None
        self.mu_override = None

    @staticmethod
    def calculate_reynolds_number(rho, u, d_hyd, mu):
        if mu is None or mu <= 0:
            return 0.0
        return (rho * u * d_hyd) / mu

    @staticmethod
    def _ensure_positive(name, value):
        if value is None or value <= 0:
            raise ValueError(f"{name} doit être > 0")

    def _compute_section_and_perimeter(self):
        shape = (self.shape or 'circular').strip().lower()

        if self.a is not None and self.b is not None and shape == 'circular':
            # Compatibilité historique : si a/b sont donnés, on bascule en rectangulaire.
            shape = 'rectangular'

        if shape == 'rectangular':
            self._ensure_positive('a', self.a)
            self._ensure_positive('b', self.b)
            self.S = self.a * self.b
            self.p_wet = 2.0 * (self.a + self.b)
            self.d_hyd = 4.0 * self.S / self.p_wet
            self._resolved_shape = 'rectangular'
            return

        if shape == 'oblong':
            self._ensure_positive('a', self.a)
            self._ensure_positive('b', self.b)
            if self.a < self.b:
                raise ValueError('Pour shape=oblong, il faut a >= b')
            # Oblong (forme "stadium") : rectangle central + 2 demi-cercles.
            self.S = self.b * (self.a - self.b) + math.pi * self.b**2 / 4.0
            self.p_wet = 2.0 * (self.a - self.b) + math.pi * self.b
            self.d_hyd = 4.0 * self.S / self.p_wet
            self._resolved_shape = 'oblong'
            return

        # Circular
        self._ensure_positive('d_hyd', self.d_hyd)
        self.S = math.pi * (self.d_hyd**2) / 4.0
        self.p_wet = math.pi * self.d_hyd
        self._resolved_shape = 'circular'

    def _resolve_d_equiv_model(self):
        """Valide `d_equiv_model` — une valeur inconnue échoue, elle ne se replie pas."""
        model = self.d_equiv_model
        # Pas de `or 'ashrae'` : '' , None et 0 sont des valeurs INCONNUES, elles
        # doivent echouer comme 'huebscher'. Un repli sur le defaut donnerait un
        # resultat juste par accident et masquerait l'erreur d'appel.
        if isinstance(model, str):
            model = model.strip().lower()
        if model not in ('ashrae', 'mfa'):
            raise ValueError(
                "d_equiv_model inconnu : {0!r}. Valeurs admises : 'ashrae' "
                "(defaut, correlation d'Huebscher, ASHRAE 2021 SI ch.21 eq.25) "
                "ou 'mfa' (MFA Ch2 p.8-9)".format(self.d_equiv_model)
            )
        return model

    def _compute_reference_diameters(self):
        self._ensure_positive('S', self.S)
        self._ensure_positive('p_wet', self.p_wet)
        d_equiv_model = self._resolve_d_equiv_model()
        self.d_iso = math.sqrt(4.0 * self.S / math.pi)

        if self._resolved_shape == 'circular':
            self.d_equiv = self.d_hyd
        elif self._resolved_shape == 'rectangular' and d_equiv_model == 'ashrae':
            # DEFAUT, inchange depuis l'origine. Correlation d'Huebscher (1948) :
            #     De = 1,30 * (a*b)^0,625 / (a+b)^0,25
            # Source : ASHRAE Handbook-Fundamentals 2021 SI, ch.21, eq. (25),
            # p.21.9 — « circular equivalent of rectangular duct for equal
            # length, fluid resistance, and airflow ».
            # L'equation n'est pas homogene : le coefficient 1,30 vaut pour a, b
            # et De dans la MEME unite, elle est donc invariante d'echelle et
            # s'applique telle quelle en metres.
            self.d_equiv = 1.3 * (self.a * self.b) ** 0.625 / (self.a + self.b) ** 0.25
        else:
            # Formule générique pour sections non circulaires (oblong, etc.) et
            # pour le rectangulaire lorsque d_equiv_model='mfa' :
            #     De = (64 * S^3 / (pi^2 * p))^(1/5)
            # Source : MFA Ch2 "Distribution de l'air" (M. Pithoud, BTS FED 2),
            # section 2.1 "Diamètres isométrique, hydraulique et équivalent",
            # p.8-9. Pour un rectangle, le cours en donne la forme développée
            # (32*a^3*b^3/(pi^2*(a+b)))^(1/5), algébriquement identique.
            #
            # CORRECTIF 2026-08-06 (Epic 80, story 80-6) : la version précédente
            # écrivait `(64/pi) * S^3 / p`, soit pi au dénominateur au lieu de
            # pi^2. Elle surestimait De d'un facteur pi^(1/5) = 1,2573 (+25,7 %).
            # Le défaut violait la propriété de définition du diamètre
            # équivalent : appliquée à une section circulaire, elle doit rendre
            # exactement D. Le cas circulaire étant traité plus haut par une
            # affectation directe, l'erreur ne se voyait que sur l'oblong.
            # Verrouillé par test_d_equiv_generique_rend_D_pour_un_cercle.
            self.d_equiv = (64.0 * (self.S**3) / (math.pi**2 * self.p_wet)) ** (1.0 / 5.0)

    def _resolve_fluid_properties(self):
        if self.rho_override is not None and self.mu_override is not None:
            self.rho = float(self.rho_override)
            self.mu = float(self.mu_override)
            self.eta = self.mu
            return

        if self.Inlet.P is None or self.Inlet.h is None:
            raise ValueError('Inlet.P et Inlet.h sont requis sans override rho/mu')

        self.mu = ThermoPropsSI('V', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        self.eta = self.mu
        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

    @staticmethod
    def _friction_factor_haaland(Re, epsilon_r):
        # Corrélation explicite robuste en turbulent.
        return (-1.8 * math.log10((epsilon_r / 3.7) ** 1.11 + 6.9 / Re)) ** -2

    def _friction_factor_colebrook(self, Re, epsilon_r):
        f = self._friction_factor_haaland(Re, epsilon_r)
        for _ in range(self.colebrook_max_iter):
            f_old = f
            rhs = -2.0 * math.log10((epsilon_r / 3.71) + 2.51 / (Re * math.sqrt(f_old)))
            f = 1.0 / (rhs**2)
            if abs(f - f_old) < self.colebrook_tol:
                break
        return f

    def _compute_friction_factor(self):
        if self.Re <= 0:
            self.lambda_ = 0.0
            return
        if self.Re < 2300:
            self.lambda_ = 64.0 / self.Re
            return

        if (self.friction_model or 'haaland').strip().lower() == 'colebrook':
            self.lambda_ = self._friction_factor_colebrook(self.Re, self.epsilon_r)
        else:
            self.lambda_ = self._friction_factor_haaland(self.Re, self.epsilon_r)

    def calculate(self):
        if self.Timestamp is None:
            self.Timestamp = datetime.now()

        self._compute_section_and_perimeter()
        self._compute_reference_diameters()
        self._resolve_fluid_properties()

        self._ensure_positive('rho', self.rho)
        self._ensure_positive('mu', self.mu)
        self._ensure_positive('d_hyd', self.d_hyd)

        mass_flow = self.Inlet.F if self.Inlet.F is not None else 0.0
        qv = mass_flow / self.rho  # m3/s
        self.u = qv / self.S if self.S > 0 else 0.0

        # Story 80-10 : rugosité nommée. Sans matériau, epsilon reste tel qu'il a été fixé.
        # Import PARESSEUX volontaire : importer Hydraulic au chargement d'Aeraulic
        # ferait tirer tout le package Hydraulic (~30 modules) à chaque import
        # d'Aeraulic, pour une fonctionnalité optionnelle. Le coût n'est payé que
        # par ceux qui nomment un matériau.
        if self.material is not None:
            from ThermodynamicCycles.Hydraulic import crane_data
            self.epsilon = crane_data.absolute_roughness(
                self.material, bound=self.material_bound)

        self.epsilon_r = self.epsilon / self.d_hyd
        self.Re = self.calculate_reynolds_number(self.rho, self.u, self.d_hyd, self.mu)
        self._compute_friction_factor()

        dyn = 0.5 * self.rho * self.u**2
        self.delta_P_linear = self.lambda_ * (self.L / self.d_hyd) * dyn

        xi_total = float(self.xi_singular or 0.0) + sum(float(x) for x in (self.singular_losses or []))
        self.delta_P_singular = xi_total * dyn
        self.delta_P = self.delta_P_linear + self.delta_P_singular
        self.j_linear = self.delta_P_linear / self.L if self.L and self.L > 0 else 0.0

        self.Outlet.F = self.Inlet.F
        self.Outlet.P = self.Inlet.P - self.delta_P if self.Inlet.P is not None else None
        self.Outlet.fluid = self.Inlet.fluid
        self.Outlet.h = self.Inlet.h

        self.df = pd.DataFrame(
            {
                'StraightPipe': [
                    self.Timestamp,
                    self.d_hyd,
                    self.d_iso,
                    self.d_equiv,
                    self.mu,
                    self.rho,
                    self.S,
                    self.p_wet,
                    self.u,
                    self.Re,
                    self.epsilon_r,
                    self.lambda_,
                    self.j_linear,
                    self.delta_P_linear,
                    self.delta_P_singular,
                    self.delta_P,
                ]
            },
            index=[
                'Timestamp',
                'd_hyd (m)',
                'd_iso (m)',
                'd_equiv (m)',
                'viscosite dynamique (Pa.s)',
                'masse volumique (kg/m3)',
                'section (m2)',
                'perimetre mouille (m)',
                'vitesse moyenne (m/s)',
                'Reynolds',
                'rugosite reduite',
                'coefficient de perte de charge',
                'j lineaire (Pa/m)',
                'perte lineaire (Pa)',
                'perte singuliere (Pa)',
                'perte totale (Pa)',
            ],
        )
        finalize_df(self)  # P_in_Pa / P_out_Pa (results_frame)
