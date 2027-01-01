from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Aeraulic._singular_base import SingularLossBase


_AXE_VERS_ATTRIBUT = {
    'n': 'free_area_ratio',
    'A1_over_Ao': 'area_ratio',
}


class Object(SingularLossBase):
    """Obstruction en travers d'un conduit : ecran, grille, conduit deprime.

    Tables du ch.34 de l'ASHRAE Handbook-Fundamentals 2001 (SI) :

        CD6-1  ecran, conduit rond,          axes A1/Ao x n   (p.34.31)
        CR6-1  ecran, conduit rectangulaire, axes A1/Ao x n   (p.34.57)
        CD6-4  conduit deprime : Co = 0.24                    (p.34.32)

    `n` est le TAUX DE VIDE de l'ecran (`n = 1` : rien ne bouche, `Co = 0`),
    `A1/Ao` le rapport de la section de l'ecran a celle du conduit.

    LA TABLE OBEIT A UN INVARIANT EXACT
    ------------------------------------
        Co(A1/Ao, n) = Co(1.00, n) / (A1/Ao)^2

    -- c'est la re-reference de la pression dynamique d'une section a
    l'autre. Verifie sur les 234 cellules : 226 exactes, 8 a 0.01 pres
    (arrondi du dernier chiffre imprime).

    ⚠️ LES DEUX TABLES DEVRAIENT ETRE IDENTIQUES, ET UNE CELLULE DIFFERE.
    La perte d'un ecran ne depend que de son taux de vide, pas de la forme
    du conduit : `CD6-1` et `CR6-1` impriment la meme table de 234 valeurs.
    233 cellules coincident. A (`n = 0.65` ; `A1/Ao = 1.2`), `CD6-1` imprime
    0.52 et `CR6-1` imprime 0.36. L'invariant tranche : 0.75/1.2^2 = 0.5208,
    donc **CD6-1 est juste et CR6-1 porte une coquille**.

    LA VALEUR N'EST PAS CORRIGEE D'OFFICE. Le catalogue stocke 0.36 tel
    qu'imprime : tracer un ecart n'est pas l'arbitrer, et inventer un
    coefficient est interdit. La question est ouverte cote arbitrage.

    LA CORRELATION DERRIERE LA TABLE. La ligne `A1/Ao = 1.00` de `CD6-1`
    EST la formule d'Idel'chik pour un ecran :

        zeta = 1.3 (1 - n) + ((1 - n)/n)^2

    11 des 13 colonnes coincident a la precision d'impression ; seul
    l'extreme bas de porosite (n <= 0.35) s'en ecarte.
    """

    INTERFACE = {'titre': 'Obstruction de conduit (écran, grille, conduit déprimé)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'ashrae_code', 'l': 'Code du raccord ASHRAE (CD6-1, CR6-1, CD6-4)', 'u': '', 'defaut': 'CD6-1'}, {'k': 'free_area_ratio', 'l': "Taux de vide de l'écran n", 'u': '', 'defaut': 0.5}, {'k': 'area_ratio', 'l': 'Rapport de sections A1/Ao', 'u': '', 'defaut': 0.5}, {'k': 'd_hyd', 'l': 'Diamètre (section circulaire)', 'u': 'm', 'defaut': 0.2}, {'k': 'a', 'l': 'Largeur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'b', 'l': 'Hauteur (section rectangulaire)', 'u': 'm', 'defaut': None}], 'choix': [{'k': 'shape', 'l': 'Forme de section', 'options': ['circular', 'rectangular'], 'defaut': 'circular'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'C_o', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'u', 'l': 'Vitesse', 'u': 'm/s'}]}

    def __init__(self):
        super().__init__()
        self.model = 'ashrae'
        self.ashrae_code = None    # 'CD6-1' | 'CR6-1' | 'CD6-4'
        self.free_area_ratio = None   # n
        self.area_ratio = None        # A1/Ao
        self.C_o = None
        self.citation = None
        self.clamped = None

    def _resolved_shape(self):
        shape = (self.shape or 'circular').strip().lower()
        if self.a is not None and self.b is not None and shape == 'circular':
            shape = 'rectangular'
        return shape

    def _check_code(self, code):
        prefixe = (code or '').strip().upper()
        if len(prefixe) < 2 or prefixe[0] != 'C' or prefixe[1] not in 'DR':
            raise ValueError(
                "le code %r n'est pas une obstruction du ch.34 (attendu "
                "CD6-* rond ou CR6-* rectangulaire)." % (code,))
        attendue = 'circular' if prefixe[1] == 'D' else 'rectangular'
        resolue = self._resolved_shape()
        if attendue != resolue:
            raise ValueError(
                "le code %r est une obstruction %s, mais la section resolue "
                "est %s." % (code, attendue, resolue))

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
                    "l'obstruction %r est tabulee en %r : renseigner `%s`."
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
            raise ValueError("`ashrae_code` est requis (ex. 'CD6-1').")

        self._check_code(code)
        resultat = ashrae_fittings.coefficient(code, **self._variables(code))
        self.C_o = resultat['value']
        self.clamped = bool(resultat['clamped'])
        self.citation = resultat['citation']
        return self.C_o

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        return self.xi() * 0.5 * rho * u**2

    def calculate(self):
        super().calculate()
        self.df.loc['Co (-)'] = self.C_o
        self.df.loc['taux de vide n (-)'] = self.free_area_ratio
        self.df.loc['ASHRAE fitting'] = self.ashrae_code
        self.df.loc['citation'] = self.citation
