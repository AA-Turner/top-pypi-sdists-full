# -*- coding: utf-8 -*-
"""Composants **électriques unitaires** d'une installation PV (schéma
``schema_pv_installation.svg``).

Chaque élément du schéma qui est modélisable a ici sa classe indépendante et
réutilisable : générateur (modules en série × chaînes en parallèle), onduleur,
stockage, utilisation (charges du site), réseau. Ce module ne calcule **aucune
caractéristique de module ni d'onduleur** : les coefficients physiques viennent
de ``PV.ProductionElectriquePV`` (bases Sandia et CEC via ``pvlib``) et le
bilan horaire de ``PV.StockageBatterie``. Il ne fait que ce que ces modules ne
font pas : le **câblage électrique** et la **puissance apparente**, pour que
deux éléments quelconques se raccordent par des ports.

Règles de calcul (toutes dérivées, aucune valeur physique inventée)
-------------------------------------------------------------------
* **Générateur en série** — même courant dans tous les modules (``I``), même
  résistance de chaîne ``R_ch = n_s·R_module``. Pour la puissance apparente
  demandée par l'aval ``S``, en continu, les chaînes étant identiques en
  parallèle (chacune ``S / n_p``) : ``R_ch·I² − U0·I + S/n_p = 0``, dont on
  retient la racine sous ``U0/(2·R_ch)``, celle qui laisse
  ``U = U0 − R_ch·I > 0``. Les modules ne sont pas modélisés un par un : c'est
  l'hypothèse du câblage en série, pas une mesure.
* **Onduleur** — rendement constant saisi (``rendement``) : ``P_ac = η·P_dc`` ;
  la puissance réactive n'est pas modélisée (cos φ = 1), ``S_ac = P_ac``.
  ``puissance_max_kW`` (facultative) écrête la sortie. Les autres
  limites constructeur (``Paco``, ``Vdcmax``, ``Idcmax``, plage MPPT) ne sont
  pas vérifiées ici : c'est le rôle de ``SolarSystem.dimensionner_chaines()``.
* **Stockage** — même convention de signe que ``StockageBatterie`` :
  ``S > 0`` = charge (soutirage), ``S < 0`` = décharge (fourniture),
  ``|S| ≤ puissance``, rendement aller-retour ``η`` (``sqrt(η)`` par sens).
* **Utilisation** — la courbe de charge est une entrée ; ``S`` la traverse.
* **Nœud** — conserve ``U`` (imposée à sa source) et additionne séparément les
  puissances actives P et réactives Q des branches ; ``S = √(P² + Q²)``
  (Hofmann, Schlabbach & Just 2012, éq. 1.13 p. 6). Des puissances apparentes
  ne s'additionnent que si toutes les branches ont le même cos φ. Les
  pertes de câble et de protection ne sont pas modélisées
  (éléments 3 et 6 du schéma : hors du modèle).

Convention des puissances : ``S > 0`` dans le sens d'écoulement du flux
(générateur → onduleur → nœud → charges / réseau).
"""

from __future__ import annotations

import math

__all__ = [
    "GenerateurPV", "Onduleur", "StockageBatterie", "Utilisation", "Reseau",
    "NoeudElectrique", "puissance_apparente", "puissance_reactive",
    "courant_serie", "references",
]


def references():
    """Sources du module (registre ``ThermodynamicCycles.References``)."""
    from ThermodynamicCycles.References import cite
    return {
        "puissances": cite("hofmann_schlabbach_just_2012", chapter="1", page="6",
                           note="éq. 1.13 : |Q| = √(S² − P²)"),
        "generatrice": cite("hofmann_schlabbach_just_2012", chapter="16", page="190-193",
                            note="quatre quadrants, fig. 16.2 p. 192 ; éq. 16.1 et exemple p. 193"),
        "installation": cite("kalogirou_2014", chapter="9", page="496-523"),
    }


def puissance_apparente(p_kw, facteur_puissance=1.0):
    """Puissance apparente (kVA) d'une puissance active (kW) : ``S = P / cos φ``.

    Le facteur de puissance est **saisi** : aucune valeur physique n'est
    supposée hors du cas ``cos φ = 1``.
    """
    if not 0.0 < float(facteur_puissance) <= 1.0:
        raise ValueError("facteur de puissance hors ]0 ; 1] : %r"
                         % (facteur_puissance,))
    return abs(float(p_kw)) / float(facteur_puissance)


def puissance_reactive(p_kw, facteur_puissance=1.0):
    """Puissance réactive (kvar) absorbée par une charge **inductive**.

    ``Q = √(S² − P²)`` avec ``S = P / cos φ`` (Hofmann, Schlabbach & Just 2012,
    éq. 1.13 p. 6). Une charge capacitive se saisit par un ``q_kvar`` négatif
    dans ``NoeudElectrique.brancher``.
    """
    s = puissance_apparente(p_kw, facteur_puissance)
    fp = float(facteur_puissance)
    return s * math.sqrt(1.0 - fp * fp)


def courant_serie(s_kw, u0_v, resistance_ohm):
    """Courant (A) d'un groupement série recevant la puissance apparente ``s_kw``.

    Résout ``R·I² − U0·I + S = 0`` (en W) et retient la racine sous ``U0/(2R)``,
    celle qui laisse une tension positive aux bornes (``U = U0 − R·I > 0``) :
    ``I = (U0 − sqrt(U0² − 4·R·S)) / (2·R)``. ``R = 0`` (résistance non
    renseignée) : ``I = S / U0``. Sans tension ni résistance, un courant n'a pas
    de sens : ``ValueError`` explicite ; si ``4·R·S > U0²``, la puissance
    demandée dépasse ce que la maille peut fournir (``ValueError``).
    """
    s_w = abs(float(s_kw)) * 1000.0
    u0 = abs(float(u0_v))
    r = max(0.0, float(resistance_ohm))
    if r <= 0.0:
        if u0 <= 0.0:
            raise ValueError("courant_serie : ni tension à vide ni résistance de "
                             "chaîne : le courant ne peut pas être déduit.")
        return s_w / u0
    if u0 <= 0.0:
        return math.sqrt(s_w / r)          # source sans force électromotrice
    discriminant = u0 * u0 - 4.0 * r * s_w
    if discriminant < 0.0:
        raise ValueError(
            "courant_serie : la puissance demandée (%.1f W) dépasse ce que la "
            "maille peut fournir (U0²/4R = %.1f W) : aucune solution."
            % (s_w, u0 * u0 / (4.0 * r)))
    # R·I² − U0·I + S = 0 : seule la racine sous U0/(2R) a un sens (celle qui
    # donne U = U0 − R·I > 0, la tension aux bornes restant positive)
    return (u0 - math.sqrt(discriminant)) / (2.0 * r)


def _s_signee(p_kw, q_kvar):
    """``√(P² + Q²)`` avec le signe de P (celui de Q si P est nul)."""
    return math.copysign(math.hypot(p_kw, q_kvar), p_kw if p_kw else q_kvar)


class _ComposantElectrique:
    """Base commune : un port électrique par côté, puissance apparente en kVA."""

    nom = "composant"

    def __init__(self):
        self.S_entree_kVA = 0.0
        self.S_sortie_kVA = 0.0
        self.U_V = 0.0

    def __repr__(self):
        return "%s(U = %.1f V, S entrée = %.3f kVA, S sortie = %.3f kVA)" % (
            type(self).__name__, self.U_V, self.S_entree_kVA, self.S_sortie_kVA)



class GenerateurPV(_ComposantElectrique):
    """Modules en série (chaînes) puis chaînes en parallèle.

    Le générateur est **piloté par l'aval** : il ne débite pas plus que la
    puissance apparente qu'on lui demande (``S_aval_kVA``), plafonnée par sa
    puissance disponible ``s_dispo_kVA``.

    Attributes
    ----------
    nb_modules_par_chaine, nb_chaines
        Câblage : nombres entiers ≥ 1.
    u0_module_V
        Tension à vide d'un module ; ``0`` = non fournie (le courant vaut
        alors ``S/U`` si une résistance est saisie).
    resistance_module_ohm
        Résistance série d'un module ; ``0`` (défaut) = non renseignée.
    s_dispo_kVA
        Puissance apparente disponible du champ (``inf`` = non limitée).

    VALIDATION
    ----------
    Kalogirou, *Solar Energy Engineering* 2e éd. (2014), § 9.2.1 éq. 9.20-9.21
    p. 496 et Example 9.3 p. 497 (``kalogirou_2014``) : 46 cellules de
    0,526 V en série -> 24,196 V pour 24,2 publié ; 55 chaînes à 0,2145 A ->
    I_A = M_P·I_M au bit près ; 253 W avec la puissance de cellule arrondie
    à 0,1 W de l'ouvrage (285,45 W au point exact). Le régime à résistance
    série (``courant_serie``) n'a pas d'exemple publié rejoué
    (test/PV/test_generateur_pv_kalogirou_9_3.py).
    """

    nom = "Générateur PV"

    INTERFACE = {
        'titre': 'Générateur photovoltaïque (chaînes de modules)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'nb_modules_par_chaine', 'l': 'Modules par chaîne', 'u': '-', 'defaut': 1},
            {'k': 'nb_chaines', 'l': 'Nombre de chaînes', 'u': '-', 'defaut': 1},
            {'k': 'u0_module_V', 'l': 'Tension à vide du module', 'u': 'V', 'defaut': 0.0},
            {'k': 'resistance_module_ohm', 'l': 'Résistance interne du module', 'u': 'ohm', 'defaut': 0.0},
            {'k': 's_dispo_kVA', 'l': 'Puissance disponible (None = illimitée)', 'u': 'kVA', 'defaut': None},
        ],
        'resultats': [
            {'k': 'S_sortie_kVA', 'l': 'Puissance débitée', 'u': 'kVA'},
            {'k': 'I_A', 'l': 'Courant de chaîne', 'u': 'A'},
            {'k': 'U_V', 'l': 'Tension du générateur', 'u': 'V'},
            {'k': 'limite', 'l': 'Demande supérieure à la puissance disponible', 'u': '-'},
        ],
    }

    def __init__(self, nb_modules_par_chaine=1, nb_chaines=1, u0_module_V=0.0,
                 resistance_module_ohm=0.0, s_dispo_kVA=float("inf")):
        super().__init__()
        self.nb_modules_par_chaine = int(nb_modules_par_chaine)
        self.nb_chaines = int(nb_chaines)
        self.u0_module_V = float(u0_module_V)
        self.resistance_module_ohm = float(resistance_module_ohm)
        self.s_dispo_kVA = float(s_dispo_kVA)
        self.I_A = 0.0
        self.limite = False

    @property
    def nb_modules(self):
        return self.nb_modules_par_chaine * self.nb_chaines

    @property
    def u0_gen_V(self):
        return self.nb_modules_par_chaine * self.u0_module_V

    @property
    def resistance_chaine_ohm(self):
        """Résistance d'une chaîne : modules en série, donc somme des résistances."""
        return self.nb_modules_par_chaine * self.resistance_module_ohm

    @classmethod
    def depuis_module(cls, module, nb_modules_par_chaine=1, nb_chaines=1,
                      s_dispo_kVA=None):
        """Générateur câblé sur une fiche **Sandia** de ``pvlib`` (dict du module).

        Ce qui est lu, sans aucune valeur inventée :

        * ``u0_module_V = Voco`` — tension à vide aux conditions STC ;
        * ``resistance_module_ohm = (Voco − Vmpo) / Impo`` — pente entre le point
          à vide et le point de puissance maximale, l'équivalent série linéaire
          déduit des deux points publiés (approximation déclarée : la fiche ne
          donne pas ``R_s``, que le modèle à cinq paramètres estime) ;
        * ``s_dispo_kVA`` non saisi : puissance crête du champ,
          ``Vmpo · Impo`` par module. La droite ``U = U0 − R·I`` passe par le
          point de puissance maximale mais continue au-delà (jusqu'à
          ``U0²/4R``, 365 W pour un module de 220 Wc) : sans ce plafond le
          générateur livrait plus que sa puissance crête. Au plafond,
          ``limite`` vaut ``True``. ``s_dispo_kVA=float("inf")`` rend l'ancien
          calcul, non plafonné.

        Le plafond est celui des conditions STC : l'éclairement et la
        température réels se donnent par ``s_dispo_kVA``.

        Rend ``ValueError`` si la fiche n'a pas ces trois grandeurs.
        """
        for cle in ("Voco", "Vmpo", "Impo"):
            if cle not in module:
                raise ValueError("GenerateurPV.depuis_module : la fiche du module "
                                 "n'a pas %r." % (cle,))
        voco, vmpo, impo = (float(module["Voco"]), float(module["Vmpo"]),
                            float(module["Impo"]))
        if impo <= 0.0:
            raise ValueError("GenerateurPV.depuis_module : Impo = %r A, non "
                             "exploitable." % (module["Impo"],))
        if s_dispo_kVA is None:
            s_dispo_kVA = (vmpo * impo / 1000.0 * int(nb_modules_par_chaine)
                           * int(nb_chaines))
        return cls(nb_modules_par_chaine=nb_modules_par_chaine,
                   nb_chaines=nb_chaines, u0_module_V=voco,
                   resistance_module_ohm=max(0.0, (voco - vmpo) / impo),
                   s_dispo_kVA=s_dispo_kVA)

    def calculate(self, s_aval_kVA):
        if self.nb_modules_par_chaine < 1 or self.nb_chaines < 1:
            raise ValueError("GénérateurPV : %d module(s) par chaîne et %d chaîne(s) ; "
                             "les deux doivent être ≥ 1."
                             % (self.nb_modules_par_chaine, self.nb_chaines))
        self.S_entree_kVA = 0.0           # le générateur n'a pas d'entrée électrique
        demande = max(0.0, float(s_aval_kVA))
        self.limite = demande > self.s_dispo_kVA
        self.S_sortie_kVA = min(demande, self.s_dispo_kVA)
        # Chaînes identiques en parallèle : chacune débite S / n_chaines, et le
        # courant publié est celui d'UNE chaîne (même courant dans ses modules).
        self.I_A = courant_serie(self.S_sortie_kVA / self.nb_chaines,
                                 self.u0_gen_V, self.resistance_chaine_ohm)
        self.U_V = max(0.0, self.u0_gen_V - self.resistance_chaine_ohm * self.I_A)
        if self.U_V == 0.0 and self.I_A:
            self.U_V = self.S_sortie_kVA * 1000.0 / (self.I_A * self.nb_chaines)
        return self.S_sortie_kVA

    @property
    def s_debitee_kVA(self):
        """Puissance apparente effectivement fournie à l'aval."""
        return self.S_sortie_kVA


class Onduleur(_ComposantElectrique):
    """Conversion continu → alternatif à rendement constant, pertes comprises.

    Le rendement est **saisi** (fiche constructeur ou hypothèse de cas) ; le
    rendement européen et la puissance réactive ne sont pas modélisés.

    ``puissance_max_kW`` (fiche constructeur ; ``None`` = non limitée) écrête la
    sortie : ``ecrete`` passe à ``True`` et ``P_ecretee_kW`` donne la puissance
    alternative perdue. ``pertes_kW`` ne compte que la conversion.

    VALIDATION
    ----------
    Kalogirou, *Solar Energy Engineering* 2e éd. (2014), Example 9.9
    p. 522-523, éq. 9.44-9.47 (``kalogirou_2014``) : onduleur 90 %, jour
    576,5 Wh -> 492,9 Wh après distribution (éq. 9.47), nuit 85,8 Wh -> 55 Wh
    (éq. 9.46)
    (test/PV/test_onduleur_noeud_kalogirou_9_9.py).
    """

    nom = "Onduleur"

    INTERFACE = {
        'titre': 'Onduleur',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'rendement', 'l': "Rendement de l'onduleur", 'u': '-', 'defaut': 1.0},
            {'k': 'puissance_max_kW', 'l': 'Puissance alternative maximale (None = illimitée)', 'u': 'kW', 'defaut': None},
        ],
        'resultats': [
            {'k': 'S_entree_kVA', 'l': 'Puissance reçue (côté continu)', 'u': 'kVA'},
            {'k': 'S_sortie_kVA', 'l': 'Puissance restituée (côté alternatif)', 'u': 'kVA'},
            {'k': 'U_V', 'l': 'Tension continue', 'u': 'V'},
            {'k': 'ecrete', 'l': 'Sortie écrêtée à la puissance maximale', 'u': '-'},
            {'k': 'P_ecretee_kW', 'l': 'Puissance écrêtée (côté alternatif)', 'u': 'kW'},
        ],
    }

    def __init__(self, rendement=1.0, puissance_max_kW=None):
        super().__init__()
        r = float(rendement)
        if not 0.0 < r <= 1.0:
            raise ValueError("Onduleur : rendement hors ]0 ; 1] : %r" % (rendement,))
        self.rendement = r
        self.puissance_max_kW = (None if puissance_max_kW is None
                                 else float(puissance_max_kW))
        self.ecrete = False
        self.P_ecretee_kW = 0.0

    def calculate(self, s_amont_kVA, u_dc_V=0.0):
        """``s_amont_kVA`` : puissance apparente reçue du générateur (continu)."""
        p_max = self.puissance_max_kW
        if p_max is not None and not float(p_max) > 0.0:
            raise ValueError("Onduleur : puissance maximale nulle ou négative "
                             "(%r kW) ; None = non limitée." % (p_max,))
        self.S_entree_kVA = max(0.0, float(s_amont_kVA))
        self.S_sortie_kVA = self.S_entree_kVA * self.rendement
        self.ecrete = p_max is not None and self.S_sortie_kVA > p_max
        self.P_ecretee_kW = self.S_sortie_kVA - p_max if self.ecrete else 0.0
        if self.ecrete:
            self.S_sortie_kVA = float(p_max)
        self.U_V = float(u_dc_V)

    @property
    def pertes_kW(self):
        return self.S_entree_kVA - self.S_sortie_kVA - self.P_ecretee_kW


class StockageBatterie(_ComposantElectrique):
    """Batterie vue d'un nœud électrique : réservoir d'énergie, limites de puissance.

    ``s_consigne_kVA > 0`` = charge (la batterie consomme), ``< 0`` = décharge
    (elle fournit). ``S_sortie_kVA`` suit la convention du nœud : positif quand
    la batterie alimente le nœud, négatif quand elle en soutire.

    VALIDATION
    ----------
    Kalogirou, *Solar Energy Engineering* 2e éd. (2014), Example 9.9
    p. 522-523, éq. 9.45 (``kalogirou_2014``) : batterie 75 % aller-retour,
    526,3 Wh chargés puis déchargés -> 394,7 Wh, 375,0 Wh après distribution
    95 % ; état revenu à l'initial
    (test/PV/test_stockage_batterie_kalogirou_9_9.py).
    ÉCART DOCUMENTÉ, NON CORRIGÉ (08/12/2026) : ``_energie`` compare
    ``tenue < cible`` sans tolérance ; un arrondi flottant (~1e-16 kWh)
    suffit à lever ``sature = "plage de SOC"`` alors que l'état reste dans
    la plage (puissance réduite du même ordre relatif).
    """

    nom = "Stockage"

    INTERFACE = {
        'titre': 'Stockage par batterie',
        'entrees': [], 'sorties': [],
        'constructeur': {'capacite_kWh': 10.0},
        'parametres': [
            {'k': 'capacite_kWh', 'l': 'Capacité', 'u': 'kWh', 'defaut': None},
            {'k': 'soc', 'l': 'État de charge initial', 'u': '-', 'defaut': 0.5},
            {'k': 'soc_min', 'l': 'État de charge minimal', 'u': '-', 'defaut': 0.0},
            {'k': 'soc_max', 'l': 'État de charge maximal', 'u': '-', 'defaut': 1.0},
            {'k': 'puissance_charge_kW', 'l': 'Puissance de charge maximale (None = illimitée)', 'u': 'kW', 'defaut': None},
            {'k': 'puissance_decharge_kW', 'l': 'Puissance de décharge maximale (None = celle de charge)', 'u': 'kW', 'defaut': None},
            {'k': 'rendement_aller_retour', 'l': 'Rendement aller-retour', 'u': '-', 'defaut': 1.0},
        ],
        'resultats': [
            {'k': 'S_entree_kVA', 'l': 'Puissance absorbée (charge)', 'u': 'kVA'},
            {'k': 'S_sortie_kVA', 'l': 'Puissance restituée (décharge)', 'u': 'kVA'},
            {'k': 'energie_kWh', 'l': 'Énergie stockée', 'u': 'kWh'},
            {'k': 'soc', 'l': 'État de charge', 'u': '-'},
            {'k': 'sature', 'l': 'Consigne non tenue (limite atteinte)', 'u': '-'},
        ],
    }

    def __init__(self, capacite_kWh, soc=0.5, soc_min=0.0, soc_max=1.0,
                 puissance_charge_kW=float("inf"), puissance_decharge_kW=None,
                 rendement_aller_retour=1.0):
        super().__init__()
        self.capacite_kWh = float(capacite_kWh)
        if self.capacite_kWh <= 0.0:
            raise ValueError("Stockage : capacité nulle ou négative (%r kWh)."
                             % (capacite_kWh,))
        self.soc = float(soc)
        self.soc_min = float(soc_min)
        self.soc_max = float(soc_max)
        self.puissance_charge_kW = float(puissance_charge_kW)
        self.puissance_decharge_kW = (self.puissance_charge_kW
                                      if puissance_decharge_kW is None
                                      else float(puissance_decharge_kW))
        eta = float(rendement_aller_retour)
        if not 0.0 < eta <= 1.0:
            raise ValueError("Stockage : rendement aller-retour hors ]0 ; 1] : %r"
                             % (rendement_aller_retour,))
        self.rendement_aller_retour = eta
        self.energie_kWh = self.capacite_kWh * self.soc
        self.sature = None

    @classmethod
    def depuis_batterie(cls, batterie, soc=None):
        """Stockage instantané équivalent à une ``PV.StockageBatterie.Batterie``
        (la batterie horaire de ``simuler_autoconsommation``).

        Les deux classes sont LE MÊME modèle (2026-12-02, item 19 c) : rendement
        réparti en √η à la charge et à la décharge, bornes de SOC, puissances
        limites, saturation proportionnelle. Rejouer ``calculate`` pas à pas
        redonne ``simuler_autoconsommation`` au bit près (test
        ``test_deux_batteries_un_seul_modele``). Ce qui n'a PAS d'équivalent ici
        est refusé, jamais ignoré : rendements de charge et de décharge
        différents, autodécharge non nulle.
        """
        if abs(batterie.rendement_charge - batterie.rendement_decharge) > 1e-12:
            raise ValueError("Stockage : rendements de charge et de décharge "
                             "différents — non représentables par un rendement "
                             "aller-retour unique (utiliser simuler_autoconsommation).")
        if batterie.autodecharge_par_jour:
            raise ValueError("Stockage : autodécharge non nulle — non modélisée "
                             "par le stockage instantané (utiliser simuler_autoconsommation).")
        return cls(batterie.capacite_kwh,
                   soc=batterie.soc_initial if soc is None else soc,
                   soc_min=batterie.soc_min, soc_max=batterie.soc_max,
                   puissance_charge_kW=batterie.puissance_charge_kw,
                   puissance_decharge_kW=batterie.puissance_decharge_kw,
                   rendement_aller_retour=batterie.rendement_aller_retour)

    def calculate(self, s_consigne_kVA, dt_h=1.0):
        """Applique la consigne pendant ``dt_h`` heures ; rend la puissance au nœud."""
        self.sature = None
        consigne = float(s_consigne_kVA)
        self.S_entree_kVA = max(0.0, consigne)
        if consigne >= 0.0:                                  # charge
            p = min(consigne, self.puissance_charge_kW)
            if p < consigne and self.sature is None:
                self.sature = "puissance de charge"
            cible = p * math.sqrt(self.rendement_aller_retour) * float(dt_h)
            self.S_sortie_kVA = -self._energie(cible, p, +1)
        else:                                                # décharge
            p = min(-consigne, self.puissance_decharge_kW)
            if p < -consigne and self.sature is None:
                self.sature = "puissance de décharge"
            cible = p / math.sqrt(self.rendement_aller_retour) * float(dt_h)
            self.S_sortie_kVA = +self._energie(cible, p, -1)
        return self.S_sortie_kVA

    def _energie(self, cible_kWh, puissance_kW, signe):
        """Bouge l'énergie stockée dans la plage de SOC ; rend la puissance tenue."""
        avant = self.energie_kWh
        self.energie_kWh = min(max(avant + signe * cible_kWh,
                                   self.capacite_kWh * self.soc_min),
                               self.capacite_kWh * self.soc_max)
        tenue = abs(self.energie_kWh - avant)
        self.soc = self.energie_kWh / self.capacite_kWh
        if cible_kWh > 0.0 and tenue < cible_kWh:
            if self.sature is None:
                self.sature = "plage de SOC"
            return puissance_kW * (tenue / cible_kWh)
        return puissance_kW


class Utilisation(_ComposantElectrique):
    """Charges du site (élément 7) : la courbe de charge est une entrée.

    Publie aussi ``P_kW`` et ``Q_kvar`` (charge inductive), à donner au nœud
    quand les cos φ diffèrent. Une puissance apparente imposée (``calculate(s)``)
    se partage avec le même ``facteur_puissance``.

    VALIDATION
    ----------
    Hofmann, Schlabbach & Just 2012 (``hofmann_schlabbach_just_2012``) : exemple
    p. 49, 100 kW et 173,2 kVA -> 141,4 kvar ; exemple p. 193, 100 kVA à
    cos φ 0,82 -> 57,2 kvar (test/Reference/test_vb69_71_72_corrections.py).
    """

    nom = "Utilisation"

    INTERFACE = {
        'titre': 'Utilisation électrique (charge)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'puissance_kW', 'l': 'Puissance active appelée', 'u': 'kW', 'defaut': 0.0},
            {'k': 'facteur_puissance', 'l': 'Facteur de puissance', 'u': '-', 'defaut': 1.0},
        ],
        'resultats': [
            {'k': 'S_entree_kVA', 'l': 'Puissance apparente absorbée', 'u': 'kVA'},
            {'k': 'P_kW', 'l': 'Puissance active absorbée', 'u': 'kW'},
            {'k': 'Q_kvar', 'l': 'Puissance réactive absorbée', 'u': 'kvar'},
        ],
    }

    def __init__(self, puissance_kW=0.0, facteur_puissance=1.0):
        super().__init__()
        self.puissance_kW = float(puissance_kW)
        self.facteur_puissance = float(facteur_puissance)
        self.P_kW = 0.0
        self.Q_kvar = 0.0

    def calculate(self, s_imposee_kVA=None):
        s = (puissance_apparente(self.puissance_kW, self.facteur_puissance)
             if s_imposee_kVA is None else max(0.0, float(s_imposee_kVA)))
        self.S_entree_kVA = s
        self.S_sortie_kVA = 0.0
        self.P_kW = s * self.facteur_puissance
        self.Q_kvar = puissance_reactive(self.P_kW, self.facteur_puissance)
        return s

    @property
    def s_absorbe_kVA(self):
        return self.S_entree_kVA


class Reseau(_ComposantElectrique):
    """Réseau public (élément 9) : absorbe l'injection ou fournit le soutirage.

    ``s_echange_kVA > 0`` = injecté au réseau, ``< 0`` = soutiré. Le tarif n'est
    pas ici : il relève de ``SolarSystem.summary()``.
    """

    nom = "Réseau"

    INTERFACE = {
        'titre': 'Réseau public (injection / soutirage)',
        'entrees': [], 'sorties': [],
        'parametres': [],
        'resultats': [
            {'k': 'S_entree_kVA', 'l': 'Puissance injectée dans le réseau', 'u': 'kVA'},
            {'k': 'S_sortie_kVA', 'l': 'Puissance soutirée au réseau', 'u': 'kVA'},
        ],
    }

    def calculate(self, s_echange_kVA):
        self.S_entree_kVA = max(0.0, float(s_echange_kVA))
        self.S_sortie_kVA = max(0.0, -float(s_echange_kVA))
        return float(s_echange_kVA)

    @property
    def injection_kVA(self):
        return self.S_entree_kVA

    @property
    def soutirage_kVA(self):
        return self.S_sortie_kVA


class NoeudElectrique(_ComposantElectrique):
    """Nœud électrique alternatif : somme des courants à tension imposée.

    Additionne les branches en amont (sources) et en aval (charges) ;
    ``desequilibre_kVA`` est la puissance non attribuée.

    Deux façons de raccorder une branche :

    * ``brancher(nom, p_kW=…, q_kvar=…)`` — P et Q s'additionnent séparément,
      puis ``S = √(P² + Q²)`` (Hofmann, Schlabbach & Just 2012, éq. 1.13 p. 6).
      Obligatoire dès que les cos φ diffèrent ;
    * ``brancher(nom, s_kVA)`` — puissance apparente seule : les S s'ajoutent
      algébriquement, ce qui n'est exact que si **toutes** les branches ont le
      même cos φ. ``P_kW``, ``Q_kvar`` et ``facteur_puissance`` restent alors à
      ``None``, faute de les connaître.

    Mélanger les deux est refusé (``ValueError``) : une branche sans P ni Q
    aurait un cos φ inconnu.

    Bilan = entrées − sorties. ``P_kW`` et ``Q_kvar`` sont signés (positif =
    excédent). ``calculate()`` et ``desequilibre_kVA`` rendent S avec le signe
    de P (celui de Q si P est nul) : négatif = le nœud manque de puissance active.

    LIMITES : régime sinusoïdal équilibré ; ni harmoniques ni pertes.

    VALIDATION
    ----------
    Kalogirou, *Solar Energy Engineering* 2e éd. (2014), Example 9.9
    p. 522-523, éq. 9.44-9.47 (``kalogirou_2014``) : besoin journalier
    105,3 + 526,3 + 85,8 + 576,5 = 1 293,9 Wh, bilan nul
    (test/PV/test_onduleur_noeud_kalogirou_9_9.py).
    """

    nom = "Nœud"

    INTERFACE = {
        'titre': 'Nœud électrique (bilan de puissances)',
        'entrees': [], 'sorties': [],
        'parametres': [],
        'resultats': [
            {'k': 'S_entree_kVA', 'l': 'Somme des puissances entrantes', 'u': 'kVA'},
            {'k': 'S_sortie_kVA', 'l': 'Somme des puissances sortantes', 'u': 'kVA'},
            {'k': 'P_kW', 'l': 'Bilan de puissance active (+ excédent)', 'u': 'kW'},
            {'k': 'Q_kvar', 'l': 'Bilan de puissance réactive (+ excédent)', 'u': 'kvar'},
            {'k': 'facteur_puissance', 'l': 'Facteur de puissance du bilan', 'u': '-'},
        ],
    }

    def __init__(self):
        super().__init__()
        self.branches_amont = []
        self.branches_aval = []
        self._pq_amont = []          # (nom, P, Q) des branches données en P et Q
        self._pq_aval = []
        self.P_kW = None
        self.Q_kvar = None
        self.facteur_puissance = None

    def brancher(self, nom, s_kVA=None, aval=False, *, p_kW=None, q_kvar=None):
        """Raccorde une branche. ``aval=True`` : la branche consomme (S > 0
        entrant) ; ``aval=False`` : la branche fournit au nœud.

        ``s_kVA`` seul, ou ``p_kW`` et ``q_kvar`` ensemble (``q_kvar > 0`` :
        réactif de même sens que l'actif de la branche, charge inductive côté
        aval ; ``q_kvar=0`` : cos φ = 1)."""
        if (p_kW is None) != (q_kvar is None):
            raise ValueError("Nœud électrique, branche %r : donner p_kW et q_kvar "
                             "ensemble (q_kvar=0 si cos φ = 1)." % (nom,))
        if (s_kVA is None) == (p_kW is None):
            raise ValueError("Nœud électrique, branche %r : donner soit s_kVA, soit "
                             "p_kW et q_kvar." % (nom,))
        branches, pq = ((self.branches_aval, self._pq_aval) if aval
                        else (self.branches_amont, self._pq_amont))
        if p_kW is None:
            branches.append((nom, float(s_kVA)))
        else:
            p, q = float(p_kW), float(q_kvar)
            branches.append((nom, _s_signee(p, q)))
            pq.append((nom, p, q))

    def _bilan_pq(self):
        """((P, Q) entrants, (P, Q) sortants), ou ``None`` si seul S est connu."""
        if not (self._pq_amont or self._pq_aval):
            return None
        connues = [n for n, _p, _q in self._pq_amont + self._pq_aval]
        if len(connues) != len(self.branches_amont) + len(self.branches_aval):
            restantes = [n for n, _s in self.branches_amont + self.branches_aval
                         if n not in connues]
            raise ValueError(
                "Nœud électrique : branches %s données en kVA seuls alors que d'autres le "
                "sont en P et Q ; leur cos φ est inconnu, les puissances ne s'additionnent "
                "pas. Donner p_kW et q_kvar partout (q_kvar=0 si cos φ = 1)." % restantes)
        return tuple((sum(p for _n, p, _q in b), sum(q for _n, _p, q in b))
                     for b in (self._pq_amont, self._pq_aval))

    def calculate(self):
        self.P_kW = self.Q_kvar = self.facteur_puissance = None
        self.S_entree_kVA = self.S_sortie_kVA = 0.0
        pq = self._bilan_pq()
        if pq is not None:
            (p_e, q_e), (p_s, q_s) = pq
            self.S_entree_kVA = math.hypot(p_e, q_e)
            self.S_sortie_kVA = math.hypot(p_s, q_s)
            self.P_kW, self.Q_kvar = p_e - p_s, q_e - q_s
            bilan = _s_signee(self.P_kW, self.Q_kvar)
            self.facteur_puissance = abs(self.P_kW / bilan) if bilan else None
            return bilan
        entrees = sum(s for _n, s in self.branches_amont)
        sorties = sum(s for _n, s in self.branches_aval)
        # Ce qui entre est fourni par les sources ; ce qui sort est consommé :
        # les deux sont positifs une fois orientés par le sens de la branche.
        self.S_entree_kVA = max(0.0, entrees)
        self.S_sortie_kVA = max(0.0, sorties)
        return entrees - sorties

    @property
    def desequilibre_kVA(self):
        pq = self._bilan_pq()
        if pq is not None:
            (p_e, q_e), (p_s, q_s) = pq
            return _s_signee(p_e - p_s, q_e - q_s)
        return (sum(s for _n, s in self.branches_amont)
                - sum(s for _n, s in self.branches_aval))

