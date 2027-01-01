import math

import pandas as pd

from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.results_frame import model_name, stamp
from ThermodynamicCycles.recalcul import oublier, publier


_AXE_VERS_ATTRIBUT = {
    'L_over_Do': 'l_over_Do',
    'r_over_Do': 'r_over_Do',
    'Ab_over_Ao': 'ab_over_Ao',
    'L_over_Le': 'l_over_Le',
    'A1_over_Ao': 'area_ratio',
    # SR7-17 (diffuseur pyramidal au refoulement, 2001 SI ch.34 p.34.68) est
    # tabule en Ao/A1, rapport INVERSE de celui de SR7-2 : attribut distinct,
    # pour qu'un rapport ne soit jamais lu a l'envers (ajoute le 28/09/2026 --
    # SR7-17 etait propose par le noeud IHM et refuse par le modele).
    'Ao_over_A1': 'ao_over_A1',
    'theta': 'theta_deg',
}


def _famille_7(code):
    return code[:1] in "SE" and code[1:2] in "DR" and code[2:4] == "7-"


def calculable_codes():
    """Codes d'effet de systeme (familles 7) que CE modele sait calculer.

    Un code est retenu si son extraction est fiable (`is_reliable`) et si
    chacun de ses axes a un attribut dans ce modele. Sont ecartes, avec leur
    raison, ceux que `refused_codes()` rend -- aujourd'hui `ER7-1`, dont la
    table n'est pas extraite de facon fiable. Le noeud IHM ne propose que
    cette liste (auparavant il proposait aussi `ER7-1` et `SR7-17`, refuses
    au calcul).
    """
    return sorted((c for c in ashrae_fittings.list_codes()
                   if _famille_7(c) and _raison_du_refus(c) is None),
                  key=lambda c: (c[0], c[1], int(c.split("-")[1])))


def refused_codes():
    """{code: raison} des codes de famille 7 que ce modele refuse."""
    refus = {}
    for c in ashrae_fittings.list_codes():
        if _famille_7(c):
            raison = _raison_du_refus(c)
            if raison is not None:
                refus[c] = raison
    return refus


def _raison_du_refus(code):
    if not ashrae_fittings.is_reliable(code):
        return ("extraction NON FIABLE : %s"
                % ashrae_fittings.unreliable_reason(code))
    try:
        axes = ashrae_fittings.axis_names(code)
    except ValueError as exc:
        return str(exc)
    manquants = [a for a in axes
                 if a != 'L_over_Le' and a not in _AXE_VERS_ATTRIBUT]
    if manquants:
        return "axe(s) sans attribut dans le modele : %s" % ", ".join(manquants)
    return None


class Object(object):
    """Effet de systeme au ventilateur -- et ce n'est PAS une perte de reseau.

    🔴 POURQUOI CETTE CLASSE N'HERITE PAS DE `SingularLossBase`
    ------------------------------------------------------------
    C'est le point d'architecture de la story 80-7, et il vient de la source :

        << Nonuniform flow into the inlet is the most common cause of reduced
           fan performance. Such inlet conditions are NOT EQUIVALENT TO A
           SIMPLE INCREASE IN SYSTEM RESISTANCE, because they affect flow
           through the blade passages. Therefore, they CANNOT BE TREATED as a
           percentage decrease in the flow and pressure from the fan. >>
        -- ASHRAE Handbook-Fundamentals, 2021 SI, ch.21, p.21.12.

    Un effet de systeme degrade la PERFORMANCE DU VENTILATEUR ; il ne
    s'ajoute pas a la perte des gaines. ASHRAE ne l'ajoute aux pertes
    calculees que pour construire la courbe de systeme servant a
    SELECTIONNER le ventilateur (2001, ch.34, p.34.13).

    Un composant heritant de `SingularLossBase` serait AUTOMATIQUEMENT
    additionne au `delta_P` des gaines par tout code de parcours de reseau --
    exactement le double comptage que le garde-fou de la story interdit. Le
    seul moyen sur de ne pas l'additionner est qu'il ne soit PAS du meme type
    que ce qui s'additionne : cette classe n'a donc NI `Inlet`, NI `Outlet`,
    NI `delta_P`. Sa sortie s'appelle `delta_P_system_effect`.

    ⚠️ CE QUE CES COEFFICIENTS VALENT, DIT PAR LA SOURCE
    -----------------------------------------------------
        << Fan system effect coefficients are ONLY AN APPROXIMATION. Fans of
           different types and even fans of the same type, but supplied by
           different manufacturers, do not necessarily react to a system in
           the same way. Therefore, JUDGMENT BASED ON EXPERIENCE must be
           applied to any design. >>            -- 2021 SI, ch.21, p.21.12.

    Et ils ne sont pas mesurables : << the effect on system performance of
    poor fan inlet and outlet ductwork connections CANNOT BE MEASURED
    DIRECTLY >> (2001, ch.34, p.34.14). Un test sur cette classe valide donc
    LA LECTURE DE LA TABLE, jamais la physique.

    LONGUEUR EFFECTIVE
    ------------------
        Vo >  13 m/s :  Le = Vo . sqrt(Ao) / 4500       (35)
        Vo <= 13 m/s :  Le =      sqrt(Ao) / 350        (36)

    *2021 SI, ch.21, p.21.12, eq. (35) et (36).*

    ⚠️ `Ao` y est en MILLIMETRES CARRES quand toute la bibliotheque travaille
    en m2. Une section de 0.25 m2 vaut 250 000 mm2 et sqrt(Ao) passe de 0.5 a
    500 : FACTEUR 1000 sur Le. La conversion est faite ici, une fois.

    Les deux formules coincident a Vo = 4500/350 = 12.857 m/s, ce qui EXPLIQUE
    le seuil de 13 m/s de l'enonce.

    LA BORNE HAUTE EST ZERO, PAS L'INFINI. Les tables `SR7-6` et suivantes
    valent Co = 0.00 des `L/Le = 1.00` : un raccordement a 100 % de longueur
    effective n'a AUCUN effet de systeme. C'est la definition meme de Le, et
    c'est la sortie normale du composant.
    """

    INTERFACE = {'titre': 'Effet système au ventilateur (ASHRAE)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'ashrae_code', 'l': 'Code de raccord ASHRAE (ED7-1, SR7-6…)', 'u': '', 'defaut': 'ED7-2'}, {'k': 'Ao', 'l': 'Section au ventilateur', 'u': 'm²', 'defaut': 0.25}, {'k': 'Vo', 'l': 'Vitesse au ventilateur', 'u': 'm/s', 'defaut': 10.0}, {'k': 'rho', 'l': "Masse volumique de l'air", 'u': 'kg/m³', 'defaut': 1.2}, {'k': 'L', 'l': 'Longueur réelle du raccordement', 'u': 'm', 'defaut': 1.0}, {'k': 'r_over_Do', 'l': 'Rayon de courbure / diamètre r/Do (ED7-2)', 'u': '-', 'defaut': 1.0}, {'k': 'l_over_Do', 'l': 'Longueur droite / diamètre l/Do (ED7-1, ED7-2)', 'u': '-', 'defaut': 0.0}, {'k': 'ab_over_Ao', 'l': 'Section de passage / section Ao ab/Ao (SR7-1, SR7-5, SR7-6)', 'u': '-', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'C_o', 'l': 'Coefficient de perte', 'u': '-'}, {'k': 'p_v', 'l': 'Pression dynamique', 'u': 'Pa'}, {'k': 'Le', 'l': 'Longueur efficace de conduit', 'u': 'm'}, {'k': 'delta_P_system_effect', 'l': 'Perte par effet système', 'u': 'Pa'}]}

    def __init__(self):
        self.Timestamp = None
        self.df = []

        self.ashrae_code = None      # 'ED7-1' | 'ED7-2' | 'SR7-6' | ...
        self.Ao = None               # m2, section au ventilateur
        self.Vo = None               # m/s, vitesse au ventilateur
        self.rho = 1.2               # kg/m3
        self.L = None                # m, longueur reelle du raccordement

        # axes des tables, selon le fitting
        self.l_over_Do = None
        self.r_over_Do = None
        self.ab_over_Ao = None
        self.area_ratio = None       # A1/Ao (SR7-2)
        self.ao_over_A1 = None       # Ao/A1 (SR7-17)
        self.theta_deg = None

        # sorties
        self.Le = None
        self.l_over_Le = None
        self.C_o = None
        self.p_v = None
        self.delta_P_system_effect = None
        self.citation = None

    # ------------------------------------------------------------------

    def effective_length(self):
        """Longueur effective a 100 %, eq. (35) et (36) de la 2021 SI.

        `Ao` est fourni en m2 et converti en mm2, unite des equations.
        """
        if self.Ao is None or self.Vo is None:
            raise ValueError(
                "`Ao` (m2) et `Vo` (m/s) sont requis pour calculer Le "
                "(eq. 35/36, 2021 SI ch.21 p.21.12).")
        ao_mm2 = float(self.Ao) * 1.0e6      # m2 -> mm2
        vo = float(self.Vo)
        if vo > 13.0:
            self.Le = vo * math.sqrt(ao_mm2) / 4500.0
        else:
            self.Le = math.sqrt(ao_mm2) / 350.0
        return self.Le

    def _variables(self, code):
        if not ashrae_fittings.is_reliable(code):
            raise ashrae_fittings.UnreliableFittingError(
                "le fitting %r n'est pas calculable : extraction NON FIABLE "
                "(%s). Codes calculables : %s."
                % (code, ashrae_fittings.unreliable_reason(code),
                   ", ".join(calculable_codes())))
        axes = ashrae_fittings.axis_names(code)
        oublier(self)           # L/Le deduit au tour precedent (VB61)
        variables = {}
        for axe in axes:
            if axe == 'L_over_Le':
                if self.l_over_Le is None:
                    if self.L is None:
                        raise ValueError(
                            "le fitting %r est tabule en L/Le : renseigner "
                            "`L` (m) -- Le est calcule par les eq. (35)/(36)."
                            % (code,))
                    publier(self, 'l_over_Le', float(self.L) / self.effective_length())
                variables[axe] = float(self.l_over_Le)
                continue
            attribut = _AXE_VERS_ATTRIBUT.get(axe)
            if attribut is None:
                raise ValueError(
                    "l'axe %r du fitting %r n'a pas d'attribut correspondant."
                    % (axe, code))
            valeur = getattr(self, attribut, None)
            if valeur is None:
                raise ValueError(
                    "le fitting %r est tabule en %r : renseigner `%s`."
                    % (code, axe, attribut))
            variables[axe] = float(valeur)
        return variables

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)

        code = self.ashrae_code
        if not code:
            raise ValueError("`ashrae_code` est requis (ex. 'ED7-2', 'SR7-6').")

        resultat = ashrae_fittings.coefficient(code, **self._variables(code))
        self.C_o = resultat['value']
        self.citation = resultat['citation']

        if self.Vo is None:
            raise ValueError("`Vo` (m/s) est requis pour la perte associee.")
        self.p_v = 0.5 * float(self.rho) * float(self.Vo) ** 2
        self.delta_P_system_effect = self.C_o * self.p_v

        self.df = pd.DataFrame(
            {
                model_name(self): [  # colonne = module (results_frame)
                    self.Timestamp,
                    self.ashrae_code,
                    self.Le,
                    self.l_over_Le,
                    self.C_o,
                    self.p_v,
                    self.delta_P_system_effect,
                    self.citation,
                ]
            },
            index=['Timestamp', 'ASHRAE fitting', 'Le (m)', 'L/Le (-)',
                   'Co (-)', 'pv (Pa)',
                   'effet de systeme (Pa) - NE PAS ajouter aux pertes reseau',
                   'citation'],
        )
        return self.delta_P_system_effect
