import math

from ThermodynamicCycles.Aeraulic import ashrae_elbow_factors, ashrae_fittings
from ThermodynamicCycles.Aeraulic._singular_base import SingularLossBase


# Attribut de l'objet portant chaque axe normalise du catalogue ASHRAE.
# L'axe 'D' est traite a part : la table est en MILLIMETRES quand le
# composant travaille en METRES (piege d'unite, verrouille par un test).
_AXE_VERS_ATTRIBUT = {
    'r_over_D': 'r_over_D',
    'r_over_W': 'r_over_W',
    'H_over_W': 'aspect_ratio',
    'L_over_W': 'l_over_W',
    'theta': 'angle_deg',
}


class Object(SingularLossBase):
    """Coude aeraulique.

    TROIS MODELES ; DEFAUT `idelchik_6_7` DEPUIS LE 09/12/2026 (VB5)
    -----------------------------------------------------------------
    `model = 'idelchik'` (ANCIEN DEFAUT, conserve bit a bit) :

        Correlation d'Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed.
        revue et augmentee, Begell House, 2008 :
        xi = 0.95*sin(theta/2)^2 + 2.05*sin(theta/2)^4
        ECART DOCUMENTE (08/12/2026, demande de la loop doc -fr) : le
        Diagramme 6.7 p. 433 multiplie ce terme par C1 . A ; A est omis
        (-16,9 % a 90 deg, -46,5 % a 45 deg).

    `model = 'idelchik_6_7'` (DEFAUT depuis le 09/12/2026, decision deleguee de
    Zoheir : source publiee d'abord) :
        xi = C1 . A . zeta_loc, Diagramme 6.7 p. 433
        (``Hydraulic.EdgedBend.zeta_coude_vif_idelchik``), C1 = 1 sauf
        ``a0_over_b0``. Basculer le defaut : arbitrage de Zoheir.

        Une correlation UNIQUE : elle ignore le rayon de cintrage, le
        nombre de gorges et le rapport de forme rectangulaire.

    `model = 'ashrae'` (story 80-4, activation EXPLICITE) :

        Le coefficient vient du catalogue de singularites du ch.34 de
        l'ASHRAE Handbook-Fundamentals 2001 (SI), via `ashrae_fittings`.
        Le coude est alors decrit par son CODE de construction (`CD3-1`
        embouti r/D = 1.5, `CD3-9` a 5 gorges, `CD3-17` a onglet,
        `CR3-1` rectangulaire a rayon lisse...), et non plus par son seul
        angle.

        Sur un `CR3-1` ou un `CR3-3`, le coefficient est un PRODUIT :
        `Co = K(theta) . Cp(r/W, H/W)`, K venant de la table d'angle
        satellite (`ashrae_elbow_factors`). Ignorer K rendrait 0.21 au
        lieu de 0.126 a 45 degres, soit +67 %.

    L'ECART ENTRE LES DEUX EST DE PREMIER ORDRE. Sur un coude a 90 degres,
    Idel'chik rend 0.9875 quel que soit le conduit, la ou `CD3-1` va de
    0.30 (75 mm) a 0.11 (200 mm et au-dela) : un facteur 3 a 9.

    ⚠️ DOUBLON ASSUME AVEC Hydraulic/EdgedBend.py (story 80-14, AC7).
    Meme correlation par defaut, deux socles (`SingularLossBase` ici,
    `TwoPortPressureMixin` la-bas) et DEUX CONVENTIONS D'ANGLE :

        Aeraulic/EdgedBend  : `angle_deg` en DEGRES   (ce module)
        Hydraulic/EdgedBend : `delta`     en RADIANS

        conversion : angle_deg = math.degrees(delta)

    Confondre les deux ne leve aucune erreur et coute -33 % sur un coude a
    90 degres. La FUSION est hors story : deux socles, deux API publiques.
    Le mode `'ashrae'` n'existe QUE de ce cote.

    ⚠️ LA CLASSE S'APPELLE << EdgedBend >> (coude vif) MAIS PORTE DES
    COUDES ARRONDIS en mode ASHRAE : 10 des 11 `CD3` du chapitre sont des
    coudes a rayon ou a gorges. Le nom devient semantiquement large. Une
    seconde classe partagerait 100 % de son corps avec celle-ci -- le
    calcul est le meme (`dp_t = Co . pv`), seule la PROVENANCE du
    coefficient change. Le renommage reste un arbitrage, pas un geste de
    dev : cf. test/NOMENCLATURE_CHANGELOG.md.
    """

    INTERFACE = {'titre': 'Coude de gaine', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre (section circulaire)', 'u': 'm', 'defaut': 0.2}, {'k': 'a', 'l': 'Largeur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'b', 'l': 'Hauteur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'angle_deg', 'l': 'Angle', 'u': '°', 'defaut': 90.0}], 'choix': [{'k': 'shape', 'l': 'Forme de section', 'options': ['circular', 'rectangular'], 'defaut': 'circular'}, {'k': 'model', 'l': 'Corrélation', 'options': ['idelchik_6_7', 'idelchik', 'ashrae'], 'defaut': 'idelchik_6_7'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'C_o', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'u', 'l': 'Vitesse', 'u': 'm/s'}]}

    def __init__(self):
        super().__init__()
        self.angle_deg = 90.0

        # --- story 80-4 : additif, tous les defauts ci-dessous preservent
        #     exactement le comportement anterieur ---
        self.model = 'idelchik_6_7'  # defaut (VB5) | 'idelchik' (ancien defaut) | 'ashrae'
        self.a0_over_b0 = None    # section rectangulaire : C1 du Diagr. 6.7
        self.ashrae_code = None   # ex. 'CD3-1', 'CR3-1'
        self.r_over_D = None      # entree de table de CD3-12
        self.r_over_W = None      # entree de Cp de CR3-1 et CR3-3
        self.aspect_ratio = None  # H/W rectangulaire
        self.l_over_W = None      # entree de Cp de CR3-17 (coude en Z)
        self.n_gores = None       # informatif : le nombre de gorges est
                                  # porte par le CODE (CD3-9 : 5, CD3-12 : 3)
        self.C_o = None           # coefficient retenu, mode ASHRAE
        self.citation = None      # ouvrage, chapitre, table, page
        self.clamped = None       # True si un axe a ete borne a son extremite

    # ------------------------------------------------------------------
    # mode ASHRAE
    # ------------------------------------------------------------------

    def _resolved_shape(self):
        """Forme REELLEMENT retenue par le socle, pas l'attribut brut.

        `_singular_base._resolve_section()` bascule en 'rectangular' des
        que `a` et `b` sont renseignes, meme si `shape` vaut 'circular'.
        Un controle de coherence appuye sur `self.shape` ne se
        declencherait donc jamais dans ce cas precis.
        """
        shape = (self.shape or 'circular').strip().lower()
        if self.a is not None and self.b is not None and shape == 'circular':
            shape = 'rectangular'
        return shape

    def _check_code_vs_shape(self, code):
        """Refuse un code de famille incompatible avec la section declaree.

        Le chapitre 34 separe les singularites rondes (`CD*`) des
        rectangulaires (`CR*`). Appliquer un coefficient rectangulaire a un
        conduit rond rendrait un nombre plausible et faux : la conversion
        de section de reference (eq. 31) ne rattrape PAS un changement de
        famille geometrique.
        """
        famille = (code or '')[:2].upper()
        forme = self._resolved_shape()
        if famille == 'CD' and forme != 'circular':
            raise ValueError(
                "le code %r est un fitting ROND (famille CD) mais la section "
                "resolue est %r. Les tables rondes et rectangulaires du "
                "ch.34 ne sont pas interchangeables." % (code, forme))
        if famille == 'CR' and forme != 'rectangular':
            raise ValueError(
                "le code %r est un fitting RECTANGULAIRE (famille CR) mais la "
                "section resolue est %r. Renseigner `a` et `b`, ou choisir un "
                "code de la famille CD." % (code, forme))

    def _diametre_mm(self):
        """Diametre en MILLIMETRES pour l'axe 'D, mm' des tables CD3.

        Le composant travaille en metres (`d_hyd`), le chapitre tabule en
        millimetres. Un coude de 200 mm doit lire la ligne 200, pas 0.2.
        """
        if self.d_hyd is None:
            raise ValueError(
                "l'axe 'D' du fitting %r exige `d_hyd` (en METRES) : il est "
                "absent." % (self.ashrae_code,))
        return float(self.d_hyd) * 1000.0

    def _variables_ashrae(self, code):
        """Assemble les axes du fitting depuis les attributs de l'objet.

        L'appel a l'accesseur se fait par variables NOMMEES : chaque axe
        attendu est reclame explicitement, et son absence leve en nommant
        l'attribut a renseigner. Rien n'est devine par position.
        """
        variables = {}
        for axe in ashrae_fittings.axis_names(code):
            if axe == 'D':
                variables['D'] = self._diametre_mm()
                continue
            attribut = _AXE_VERS_ATTRIBUT.get(axe)
            if attribut is None:
                raise ValueError(
                    "l'axe %r du fitting %r n'a pas d'attribut correspondant "
                    "sur ce composant. Il ne s'agit probablement pas d'un "
                    "coude." % (axe, code))
            valeur = getattr(self, attribut, None)
            if valeur is None:
                raise ValueError(
                    "le fitting %r est tabule en %r : renseigner l'attribut "
                    "`%s`." % (code, axe, attribut))
            variables[axe] = float(valeur)
        return variables

    def _xi_ashrae(self):
        code = self.ashrae_code
        if not code:
            raise ValueError(
                "model='ashrae' exige `ashrae_code` (ex. 'CD3-1'). Le mode "
                "ASHRAE decrit un coude par sa CONSTRUCTION, pas par son "
                "seul angle.")

        self._check_code_vs_shape(code)

        resultat = ashrae_fittings.coefficient(code,
                                               **self._variables_ashrae(code))
        coefficient = resultat['value']
        borne = bool(resultat['clamped'])

        # Co = K(theta) . Cp sur les coudes rectangulaires a rayon lisse.
        # Les tables de Cp de CR3-1 et CR3-3 sont donnees a 90 degres.
        if ashrae_elbow_factors.has_angle_factor(code):
            facteur = ashrae_elbow_factors.angle_factor(code, self.angle_deg)
            coefficient = coefficient * facteur['value']
            borne = borne or bool(facteur['clamped'])

        self.C_o = coefficient
        self.clamped = borne
        self.citation = resultat['citation']
        return coefficient

    # ------------------------------------------------------------------

    def xi(self):
        if self.model == 'idelchik_6_7':
            from ThermodynamicCycles.Hydraulic.EdgedBend import zeta_coude_vif_idelchik
            return zeta_coude_vif_idelchik(self.angle_deg, self.a0_over_b0)
        if self.model == 'idelchik':
            theta = math.radians(self.angle_deg)
            s = math.sin(theta / 2.0)
            return 0.95 * s**2 + 2.05 * s**4
        if self.model == 'ashrae':
            return self._xi_ashrae()
        raise ValueError(
            "model=%r inconnu : attendu 'idelchik_6_7' (defaut), 'idelchik' ou 'ashrae'. "
            "Pas de repli silencieux sur le defaut -- une faute de frappe "
            "rendrait un resultat plausible et non demande." % (self.model,))

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        return self.xi() * 0.5 * rho * u**2

    def calculate(self):
        super().calculate()
        if self.model == 'ashrae':
            self.df.loc['Co (-)'] = self.C_o
            self.df.loc['ASHRAE fitting'] = self.ashrae_code
            self.df.loc['citation'] = self.citation
            if self.clamped:
                self.df.loc['hors table'] = (
                    'valeur BORNEE a une extremite de la table, non extrapolee')
