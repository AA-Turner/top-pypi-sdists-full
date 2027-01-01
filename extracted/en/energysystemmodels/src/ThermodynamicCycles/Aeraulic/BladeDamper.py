from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Aeraulic._singular_base import SingularLossBase


# Attribut portant chaque axe normalise des tables de registres.
_AXE_VERS_ATTRIBUT = {
    'theta': 'theta_deg',
    'D_over_Do': 'd_ratio',
    'H_over_W': 'aspect_ratio',
    'L_over_R': 'l_over_r',
}


class Object(SingularLossBase):
    """Registre a lame(s) : papillon rond ou rectangulaire, lames multiples.

    Le coefficient depend de l'ANGLE DE FERMETURE et de la geometrie de la
    lame. Tables du ch.34 de l'ASHRAE Handbook-Fundamentals 2001 (SI) :

        CD9-1  papillon rond,            axes D/Do x theta   (p.34.32)
        CR9-1  papillon rectangulaire,   axes H/W  x theta   (p.34.58)
        CR9-3  lames PARALLELES,         axes L/R  x theta   (p.34.58)
        CR9-4  lames OPPOSEES,           axes L/R  x theta   (p.34.58)
        CD9-3  clapet coupe-feu, rideau type C : Co = 0.12   (p.34.32)
        CR9-6  clapet coupe-feu, rideau type B : Co = 0.19   (p.34.58)

    Composant NOUVEAU : aucune signature publique existante n'est touchee, et
    `Aeraulic/IrisDamper` -- qui suit une loi de fabricant `Qv = Kt.sqrt(dp)`
    tiree du cours MFA -- reste inchange.

    🔴 UN REGISTRE FERME N'A PAS DE COEFFICIENT
    --------------------------------------------
    Le chapitre imprime la valeur 99999 pour marquer la fermeture complete.
    Ce n'est pas un coefficient : `coefficient()` leve `ClosedFittingError`
    et ce composant expose `is_closed = True` plutot que de rendre un
    `dp = 99999 . pv`, nombre d'apparence normale et vide de sens.

    ⚠️ ET LA FERMETURE NE DEPEND PAS QUE DE L'ANGLE. `CD9-1` reste FINI a
    90 degres tant que `D/Do < 1` -- le papillon est plus petit que le
    conduit, il subsiste une couronne de fuite : 1.04 a `D/Do = 0.5`,
    15.00 a 0.8, 100.0 a 0.9. A `D/Do = 1.0` la fermeture est etanche et la
    sentinelle apparait des 85 degres. Les quatre lignes de `CR9-1`, elles,
    sont fermees a 90 degres quel que soit le rapport de forme.

    La plage utile couvre QUATRE ORDRES DE GRANDEUR, de 0.04 a plus de 800 :
    un registre est l'organe le plus non lineaire d'un reseau.
    """

    INTERFACE = {'titre': 'Registre à lames', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre (section circulaire)', 'u': 'm', 'defaut': 0.2}, {'k': 'a', 'l': 'Largeur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'b', 'l': 'Hauteur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'theta_deg', 'l': 'Angle de fermeture (0 = ouvert)', 'u': '°', 'defaut': 0.0}, {'k': 'd_ratio', 'l': 'Rapport D/Do (CD9-1)', 'u': '', 'defaut': 0.5}, {'k': 'aspect_ratio', 'l': 'Rapport H/W (CR9-1)', 'u': '', 'defaut': None}, {'k': 'l_over_r', 'l': 'Rapport L/R (CR9-3, CR9-4)', 'u': '', 'defaut': None}], 'choix': [{'k': 'ashrae_code', 'l': 'Code du registre ASHRAE ch.34', 'options': ['CD9-1', 'CD9-3', 'CR9-1', 'CR9-3', 'CR9-4', 'CR9-6'], 'defaut': 'CD9-1'}, {'k': 'shape', 'l': 'Forme de section', 'options': ['circular', 'rectangular'], 'defaut': 'circular'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'C_o', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'u', 'l': 'Vitesse', 'u': 'm/s'}]}

    def __init__(self):
        super().__init__()
        self.model = 'ashrae'      # composant neuf : pas de defaut historique
        self.ashrae_code = None    # 'CD9-1' | 'CR9-1' | 'CR9-3' | 'CR9-4' ...
        self.theta_deg = 0.0       # angle de FERMETURE, 0 = grand ouvert
        self.d_ratio = None        # D/Do   (CD9-1)
        self.aspect_ratio = None   # H/W    (CR9-1)
        self.l_over_r = None       # L/R    (CR9-3, CR9-4)
        self.C_o = None
        self.citation = None
        self.clamped = None
        self.is_closed = False     # ETAT, pas une valeur

    def _resolved_shape(self):
        shape = (self.shape or 'circular').strip().lower()
        if self.a is not None and self.b is not None and shape == 'circular':
            shape = 'rectangular'
        return shape

    def _check_code(self, code):
        """Forme de section : CD9-* rond, CR9-* rectangulaire."""
        prefixe = (code or '').strip().upper()
        if len(prefixe) < 2 or prefixe[0] != 'C' or prefixe[1] not in 'DR':
            raise ValueError(
                "le code %r n'est pas un registre du ch.34 (attendu CD9-* "
                "rond ou CR9-* rectangulaire)." % (code,))
        attendue = 'circular' if prefixe[1] == 'D' else 'rectangular'
        resolue = self._resolved_shape()
        if attendue != resolue:
            raise ValueError(
                "le code %r est un registre %s, mais la section resolue est "
                "%s." % (code, attendue, resolue))

    def _variables(self, code):
        variables = {}
        for axe in ashrae_fittings.axis_names(code):
            attribut = _AXE_VERS_ATTRIBUT.get(axe)
            if attribut is None:
                raise ValueError(
                    "l'axe %r du fitting %r n'a pas d'attribut correspondant "
                    "sur ce composant." % (axe, code))
            valeur = getattr(self, attribut, None)
            if valeur is None:
                raise ValueError(
                    "le registre %r est tabule en %r : renseigner `%s`."
                    % (code, axe, attribut))
            variables[axe] = float(valeur)
        return variables

    def xi(self):
        if self.model != 'ashrae':
            raise ValueError(
                "model=%r inconnu : ce composant ne connait que 'ashrae'."
                % (self.model,))
        code = self.ashrae_code
        if not code:
            raise ValueError(
                "`ashrae_code` est requis (ex. 'CD9-1', 'CR9-4').")

        self._check_code(code)
        try:
            resultat = ashrae_fittings.coefficient(code,
                                                   **self._variables(code))
        except ashrae_fittings.ClosedFittingError:
            self.is_closed = True
            self.C_o = None
            raise

        self.is_closed = False
        self.C_o = resultat['value']
        self.clamped = bool(resultat['clamped'])
        self.citation = resultat['citation']
        return self.C_o

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        return self.xi() * 0.5 * rho * u**2

    def calculate(self):
        super().calculate()
        self.df.loc['Co (-)'] = self.C_o
        self.df.loc['angle de fermeture (deg)'] = self.theta_deg
        self.df.loc['ASHRAE fitting'] = self.ashrae_code
        self.df.loc['citation'] = self.citation
        if self.clamped:
            self.df.loc['hors table'] = (
                'valeur BORNEE a une extremite de la table, non extrapolee')
