"""
Compensation individuelle de l'energie reactive des moteurs (regle Algerie).

Objectif : limiter la puissance reactive Q d'un moteur pour respecter la regle
de facturation algerienne Q <= 0.5 * P (tan(phi) <= 0.5), en dimensionnant une
batterie de condensateurs a partir de VALEURS NORMALISEES disponibles sur le
marche (jamais une valeur continue calculee).

Usage minimal : on fournit le courant nominal et le cos(phi) du moteur, puis on
appelle calculate() qui se charge de tous les calculs.

    >>> m = MotorPFCompensation(I=100, cos_phi=0.75)
    >>> m.calculate()
    >>> m.df          # resultats complets (pandas)
    >>> m.Qc          # condensateur normalise retenu (kVAr)

Reference reglementaire : meme contexte que Facture/SONALGAZ_Elec
(penalisation du reactif au-dela de tan(phi) = 0.5).
"""

import math
import pandas as pd

# Limite reglementaire algerienne : tan(phi) <= 0.5  =>  Q <= 0.5 * P
TAN_PHI_LIMIT_ALGERIE = 0.5

# Section 7 - Gammes normalisees de compensation (kVAr) disponibles sur le marche
# Gamme 1 : petites puissances - compensation INDIVIDUELLE moteurs/pompes/ventilateurs
GAMME_INDIVIDUELLE_KVAR = [2.5, 5, 6.25, 7.5, 10, 12.5, 15]
# Gamme 2 : puissances moyennes - armoires / petits ateliers / sous-tableaux
GAMME_MOYENNE_KVAR = [20, 25, 30, 40, 50]
# Gamme 3 : batteries automatiques a gradins - usines / grandes installations / HTA-BT
GAMME_BATTERIE_KVAR = [50, 75, 100, 125, 150, 200, 250, 300, 400, 500, 600, 800, 1000]

# Catalogue complet (union triee, sans doublon)
GAMME_COMPLETE_KVAR = sorted(set(
    GAMME_INDIVIDUELLE_KVAR + GAMME_MOYENNE_KVAR + GAMME_BATTERIE_KVAR
))

GAMMES_KVAR = {
    "individuelle": GAMME_INDIVIDUELLE_KVAR,
    "moyenne": GAMME_MOYENNE_KVAR,
    "batterie": GAMME_BATTERIE_KVAR,
    "complete": GAMME_COMPLETE_KVAR,
}

# Compatibilite : catalogue par defaut = gamme complete
STANDARD_CAPACITOR_VALUES_KVAR = GAMME_COMPLETE_KVAR


def select_normalized_value(q_th, standard_values=None, allow_combination=True):
    """Choisit la valeur normalisee de condensateur (Section 7).

    Regle : premiere valeur normalisee superieure ou egale a q_th, sans
    surcompensation inutile. Si q_th depasse la plus grande valeur unitaire et
    que allow_combination est vrai, on combine plusieurs condensateurs (autant
    de la plus grande valeur que necessaire, puis un complement normalise) afin
    de couvrir q_th avec le plus faible depassement possible.

    Returns:
        tuple[float, list[float]]: (Qc retenu en kVAr, liste des unites utilisees).
    """
    values = sorted(standard_values or STANDARD_CAPACITOR_VALUES_KVAR)
    if q_th <= 0:
        return 0.0, []

    # Cas standard : une seule valeur normalisee >= q_th
    for v in values:
        if v >= q_th:
            return v, [v]

    # q_th depasse la plus grande valeur unitaire
    if not allow_combination:
        return values[-1], [values[-1]]

    largest = values[-1]
    n_largest = int(q_th // largest)
    units = [largest] * n_largest
    remainder = q_th - n_largest * largest
    if remainder > 1e-9:
        complement = next((v for v in values if v >= remainder), largest)
        units.append(complement)
    return float(sum(units)), units


class MotorPFCompensation:
    """Compensation individuelle d'un moteur (regle Q <= 0.5 P, Algerie).

    Donnees d'entree :
        I (A)        : courant nominal absorbe par le moteur.
        cos_phi      : facteur de puissance nominal (0 < cos_phi <= 1).
        U (V)        : tension (400 V par defaut, reseau triphase BT).
        cos_phi_cible: OPTIONNEL. Si fourni, on compense jusqu'a ce cos(phi)
                       cible (ex. 0.95). Sinon, on compense juste assez pour
                       respecter la limite algerienne tan(phi) = 0.5.
        gamme        : OPTIONNEL. Gamme de condensateurs normalises a utiliser :
                       "individuelle" (2.5..15 kVAr), "moyenne" (20..50 kVAr),
                       "batterie" (50..1000 kVAr) ou "complete" (defaut, toutes).
        Qc_impose    : OPTIONNEL. Permet de tester un dimensionnement impose
                       (ex. 10 kVAr) : la classe utilise cette valeur telle
                       quelle (court-circuite la selection normalisee) et
                       recalcule cos(phi), courant, gains et conformite.

    Apres appel de `calculate()`, les resultats sont disponibles via les
    attributs (P, Q, Qc_th, Qc, cos_phi_new, I_new, gain_I, gain_pertes,
    conforme) et via `self.df` (DataFrame d'une ligne).

    Dans tous les cas, la conformite (`conforme`) est evaluee par rapport a la
    limite reglementaire algerienne Q <= 0.5 P.

    VALIDATION
    ----------
    Hofmann, Schlabbach & Just, *Reactive Power Compensation -- A Practical
    Guide*, Wiley 2012 (`hofmann_schlabbach_just_2012`), eq. (8.4) p. 77 :
    QC = P (tan phi_a - tan phi_d), meme formule que les sections 3 a 9.

    * § 10.3 p. 118-119 (usine, 0,4 kV) : I1 = 855 A, cos 0,65 -> 0,9 ;
      P = 385 kW, QC = 264 kvar, I2 = 618 A publies ; la classe rend
      385,04 kW, 263,7 kvar et 617,4 A (ecarts <= 0,1 %, tan phi arrondies
      dans le livre).
    * ch. 8 Example 1 p. 83 (moteur 60 kW, cos 0,6) : Q = 80 kvar, QC = 51 kvar
      vers 0,9 publies ; la classe rend 80,0 et 50,94 kvar (courant non publie,
      calcule a 400 V).
    * § 10.3.3 Example 3 p. 121 (110 kW, 0,96 -> 0,98 -> 1) : « ~10 » et
      « ~22 » kvar publies ; la classe rend 9,75 et 22,34 kvar.

    Tests : ``test/Electrical/test_motor_pf_compensation_hofmann_2012.py``
    (7 tests). Scene PyqtSimulator : « 4 - Composants et utilites / Compensation de l'energie reactive (Hofmann 2012) » (exemple par défaut) (noeud 701, qui
    affiche Qc theorique et le courant apres compensation), verifiee par
    ``test/PyqtSimulator/test_scenes_validation_publications.py``.
    """

    INTERFACE = {'titre': 'Compensation du facteur de puissance d’un moteur', 'entrees': [], 'sorties': [], 'constructeur': {'I': 100.0, 'cos_phi': 0.8}, 'parametres': [{'k': 'I', 'l': 'Courant nominal', 'u': 'A', 'defaut': None}, {'k': 'cos_phi', 'l': 'Facteur de puissance nominal', 'u': '', 'defaut': None}, {'k': 'U', 'l': 'Tension', 'u': 'V', 'defaut': 400.0}, {'k': 'cos_phi_cible', 'l': 'Facteur de puissance visé', 'u': '', 'defaut': None}, {'k': 'Qc_impose', 'l': 'Compensation imposée', 'u': 'kVAr', 'defaut': None}], 'choix': [{'k': 'gamme', 'l': 'Gamme de condensateurs', 'options': ['individuelle', 'moyenne', 'batterie', 'complete'], 'defaut': 'complete'}, {'k': 'three_phase', 'l': 'Réseau triphasé', 'options': [True, False], 'defaut': True}, {'k': 'allow_combination', 'l': 'Combiner plusieurs condensateurs', 'options': [True, False], 'defaut': True}], 'resultats': [{'k': 'P', 'l': 'Puissance active', 'u': 'kW'}, {'k': 'Q', 'l': 'Puissance réactive initiale', 'u': 'kVAr'}, {'k': 'Qc_th', 'l': 'Compensation théorique', 'u': 'kVAr'}, {'k': 'Qc', 'l': 'Compensation normalisée retenue', 'u': 'kVAr'}, {'k': 'cos_phi_new', 'l': 'Nouveau facteur de puissance', 'u': ''}, {'k': 'I_new', 'l': 'Nouveau courant absorbé', 'u': 'A'}, {'k': 'gain_pertes', 'l': 'Gain sur les pertes Joule', 'u': '%'}, {'k': 'conforme', 'l': 'Réactif résiduel ≤ 0,5 P', 'u': ''}]}

    def __init__(self, I, cos_phi, U=400.0, name=None, cos_phi_cible=None,
                 gamme="complete", standard_values=None, Qc_impose=None,
                 allow_combination=True, three_phase=True):
        # Donnees d'entree
        self.I = float(I)              # courant nominal (A)
        self.cos_phi = float(cos_phi)  # facteur de puissance nominal
        self.U = float(U)              # tension (V)
        self.name = name               # identifiant moteur (optionnel)
        self.cos_phi_cible = float(cos_phi_cible) if cos_phi_cible is not None else None
        self.Qc_impose = float(Qc_impose) if Qc_impose is not None else None
        self.gamme = gamme
        # standard_values (liste custom) a priorite sur la gamme nommee
        if standard_values is not None:
            self.standard_values = standard_values
        else:
            if gamme not in GAMMES_KVAR:
                raise ValueError(
                    f"gamme inconnue '{gamme}', choisir parmi {list(GAMMES_KVAR)}"
                )
            self.standard_values = GAMMES_KVAR[gamme]
        self.allow_combination = allow_combination
        self.three_phase = three_phase

        self._validate()

        # Resultats
        self.P = None             # puissance active (kW)
        self.Q = None             # puissance reactive initiale (kVAr)
        self.Q_limite = None      # limite reglementaire 0.5 P (kVAr)
        self.Q_target = None      # objectif de reactif vise (kVAr)
        self.Qc_th = None         # compensation theorique (kVAr)
        self.Qc = None            # valeur normalisee retenue (kVAr)
        self.Qc_units = None      # liste des condensateurs normalises utilises
        self.Q_new = None         # reactif residuel apres compensation (kVAr)
        self.cos_phi_new = None   # nouveau facteur de puissance
        self.I_new = None         # nouveau courant absorbe (A)
        self.gain_I = None        # gain de courant (%)
        self.gain_pertes = None   # gain sur les pertes Joule (%)
        self.compensation_requise = None
        self.conforme = None      # Q_new <= 0.5 P (limite Algerie)
        self.df = None

    def _validate(self):
        if not 0 < self.cos_phi <= 1:
            raise ValueError(f"cos_phi doit etre dans ]0, 1], recu {self.cos_phi}")
        if self.cos_phi_cible is not None and not 0 < self.cos_phi_cible <= 1:
            raise ValueError(
                f"cos_phi_cible doit etre dans ]0, 1], recu {self.cos_phi_cible}"
            )
        if self.I < 0:
            raise ValueError(f"Le courant I doit etre >= 0, recu {self.I}")
        if self.U <= 0:
            raise ValueError(f"La tension U doit etre > 0, recue {self.U}")
        if self.Qc_impose is not None and self.Qc_impose < 0:
            raise ValueError(f"Qc_impose doit etre >= 0, recu {self.Qc_impose}")

    def calculate(self):
        """Execute le calcul complet (Sections 3 a 11) et remplit self.df."""
        sqrt3 = math.sqrt(3) if self.three_phase else 1.0

        # Section 3 - Puissance active (kW)
        self.P = sqrt3 * self.U * self.I * self.cos_phi / 1000.0

        # Section 4 - Puissance reactive actuelle (kVAr)
        self.Q = self.P * math.tan(math.acos(self.cos_phi))

        # Section 5 - Limite reglementaire algerienne (toujours 0.5 P)
        self.Q_limite = TAN_PHI_LIMIT_ALGERIE * self.P

        # Objectif de reactif : cos_phi_cible si fourni, sinon la limite Algerie
        if self.cos_phi_cible is not None:
            self.Q_target = self.P * math.tan(math.acos(self.cos_phi_cible))
        else:
            self.Q_target = self.Q_limite

        # Section 6 - Compensation theorique
        self.Qc_th = self.Q - self.Q_target
        self.compensation_requise = self.Qc_th > 0

        # Section 7 - Choix de la compensation
        if self.Qc_impose is not None:
            # Dimensionnement impose par l'utilisateur (test "what-if")
            self.Qc = self.Qc_impose
            self.Qc_units = [self.Qc_impose]
        else:
            # Choix de la valeur normalisee
            self.Qc, self.Qc_units = select_normalized_value(
                self.Qc_th,
                standard_values=self.standard_values,
                allow_combination=self.allow_combination,
            )

        # Section 8 - Recalcul apres compensation
        self.Q_new = self.Q - self.Qc
        self.cos_phi_new = self.P / math.sqrt(self.P ** 2 + self.Q_new ** 2) \
            if self.P > 0 else self.cos_phi

        # Section 9 - Nouveau courant absorbe (A)
        if self.P > 0 and self.cos_phi_new > 0:
            self.I_new = (self.P * 1000.0) / (sqrt3 * self.U * self.cos_phi_new)
        else:
            self.I_new = self.I

        # Section 10 - Gain de courant (%)
        self.gain_I = ((self.I - self.I_new) / self.I * 100.0) if self.I > 0 else 0.0

        # Section 11 - Gain sur les pertes Joule (%)
        self.gain_pertes = (1 - (self.I_new / self.I) ** 2) * 100.0 if self.I > 0 else 0.0

        # Section 12 - Verification : Q_new <= 0.5 P (limite Algerie)
        self.conforme = self.Q_new <= self.Q_limite + 1e-9

        self.df = pd.DataFrame([self.to_dict()])
        return self.df

    def to_dict(self):
        """Retourne les resultats (Section 12) sous forme de dictionnaire."""
        return {
            "moteur": self.name,
            "U_V": self.U,
            "I_initial_A": round(self.I, 3),
            "cos_phi_initial": round(self.cos_phi, 4),
            "P_kW": round(self.P, 3) if self.P is not None else None,
            "Q_kVAr": round(self.Q, 3) if self.Q is not None else None,
            "Q_limite_kVAr": round(self.Q_limite, 3) if self.Q_limite is not None else None,
            "Qc_theorique_kVAr": round(self.Qc_th, 3) if self.Qc_th is not None else None,
            "Qc_normalise_kVAr": round(self.Qc, 3) if self.Qc is not None else None,
            "gamme": "impose" if self.Qc_impose is not None else self.gamme,
            "condensateurs_kVAr": self.Qc_units,
            "Q_residuel_kVAr": round(self.Q_new, 3) if self.Q_new is not None else None,
            "cos_phi_nouveau": round(self.cos_phi_new, 4) if self.cos_phi_new is not None else None,
            "I_nouveau_A": round(self.I_new, 3) if self.I_new is not None else None,
            "gain_courant_%": round(self.gain_I, 2) if self.gain_I is not None else None,
            "gain_pertes_%": round(self.gain_pertes, 2) if self.gain_pertes is not None else None,
            "compensation_requise": self.compensation_requise,
            "conforme_Q_inf_0.5P": self.conforme,
        }

    def __repr__(self):
        if self.P is None:
            return f"<MotorPFCompensation(I={self.I}A, cos_phi={self.cos_phi}) non calcule>"
        return (
            f"<MotorPFCompensation {self.name or ''} "
            f"P={self.P:.1f}kW Qc={self.Qc}kVAr "
            f"cos_phi {self.cos_phi:.3f}->{self.cos_phi_new:.3f}>"
        )


def compensate_motors(motors):
    """Calcule la compensation pour une liste de moteurs.

    Args:
        motors (list[dict | MotorPFCompensation]): chaque dict accepte les memes
            arguments que MotorPFCompensation (I, cos_phi, U, name, cos_phi_cible).

    Returns:
        pandas.DataFrame: une ligne de resultats par moteur.
    """
    rows = []
    for m in motors:
        obj = m if isinstance(m, MotorPFCompensation) else MotorPFCompensation(**m)
        obj.calculate()
        rows.append(obj.to_dict())
    return pd.DataFrame(rows)
