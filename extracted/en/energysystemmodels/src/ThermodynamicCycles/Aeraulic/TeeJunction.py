from ThermodynamicCycles.Aeraulic import ashrae_fittings
from ThermodynamicCycles.Aeraulic._singular_base import SingularLossBase


# Prefixe de code ASHRAE -> sens de la jonction et forme de section.
# << Entries and converging junctions are only in the exhaust/return portion
#    of systems. Exits and diverging junctions are only in supply systems. >>
# ASHRAE Handbook-Fundamentals, 2001 (SI), ch.34, p.34.12, Table 4.
_SENS = {'E': 'converging', 'S': 'diverging'}
_FORME = {'D': 'circular', 'R': 'rectangular'}


class Object(SingularLossBase):
    """Te aeraulique : jonction convergente ou divergente.

    DEUX MODELES, LE DEFAUT NE BOUGE PAS
    -------------------------------------
    `model = 'constant'` (DEFAUT, comportement historique, bit a bit) :

        mode='branch'   -> xi = 1.8   (derivation, valeur plus penalisante)
        mode='straight' -> xi = 0.6   (passage direct)

        Deux CONSTANTES. Le coefficient reel d'un te varie d'un facteur
        plusieurs dizaines selon le partage de debit et le rapport des
        sections : sur SD5-1, Cb passe de 0.38 (Qb/Qc = 0.9) a 73.59
        (Qb/Qc = 0.1) a Ab/Ac = 0.9. C'est le PREMIER POSTE D'ERREUR d'un
        calcul de reseau ramifie.

        ⚠️ La provenance de 1.8 / 0.6 n'est pas etablie et ce module ne
        l'attribue a personne. La Table 10 de la 2021 (p.21.22) donne bien
        Cb = 1.80 pour SD5-9 a Qb/Qc = 0.2 ; Ab/Ac = 0.25 -- mais Cs y vaut
        0.15, pas 0.6. La coincidence ne tient que d'un cote.

    `model = 'ashrae'` (story 80-5, activation EXPLICITE) :

        Cb et Cs viennent des tables de jonction du ch.34 de l'ASHRAE
        Handbook-Fundamentals 2001 (SI), interpolees selon Qb/Qc, Ab/Ac et,
        pour les tables a trois entrees, As/Ac.

    UNE JONCTION PORTE DEUX COEFFICIENTS, ET CHACUN SUR SA PROPRE VITESSE
    ---------------------------------------------------------------------
        dp_t,s = Cs . pv,s        (voie directe)
        dp_t,b = Cb . pv,b        (voie derivee)

    *2021 SI, ch.21, p.21.9, eq. (32) et (33)*, qui definissent Cs comme
    << referenced to s section >> et Cb << referenced to b section >>.

    🔴 CONTRADICTION ENTRE EDITIONS, TRANCHEE ET NON MOYENNEE. Les eq. (32)
    (33)(34) de la 2001 (p.34.11) enoncent la convention INVERSE : les
    coefficients y seraient rapportes a pv,c, la pression dynamique de la
    section COMMUNE. Mais l'exemple 8 de la 2001 elle-meme applique la
    convention de la 2021 : le Cb = -1.88 de ED5-1 y est somme tel quel
    (Somme C = -0.34) puis multiplie par pv,b = 38 Pa, pas par pv,c = 109 Pa.

    ⚠️ L'EQ. (34) DE LA 2001 N'EST DONC PAS IMPLEMENTEE, ET CE N'EST PAS UN
    OUBLI. L'appliquer a une valeur du catalogue introduirait un facteur
    (Vc/Vb)^2 -- soit 2.8 sur cet exemple -- sans lever la moindre erreur.
    Demonstration :
    model-cards/recherche/recherche-vitesse-de-reference-jonctions-ashrae-2026-08-09.md

    UN COMPOSANT = UNE VOIE, COMME DANS LA METHODE ELLE-MEME
    --------------------------------------------------------
    ASHRAE ne modelise pas une jonction comme un objet a trois ports : elle
    l'inscrit UNE FOIS PAR SECTION, chacune avec son coefficient et sa
    propre pression dynamique. Dans l'exemple 8 de la 2001, le meme fitting
    SR5-13 apparait deux fois -- section 7 avec Cs = 0.04, section 8 avec
    Cb = 0.73 (Table 12, p.34.25).

    Ce composant expose donc `C_branch` ET `C_straight`, mais n'en APPLIQUE
    qu'un, celui de son `mode`. Les appliquer tous deux reviendrait a
    compter la jonction deux fois dans la meme section.

    ⚠️ LES COEFFICIENTS PEUVENT ETRE NEGATIFS, ET CE N'EST PAS UNE ANOMALIE.
    Sur une jonction convergente, le jet lent gagne de l'energie par
    melange : << The loss in total pressure and the local loss coefficient
    can, therefore, also have negative values for the lower velocity jet >>
    (2001, ch.34, p.34.11). ED5-1 descend a -627.39. Toute garde du type
    `xi >= 0` serait un BUG, pas une securite : le signe est conserve de
    bout en bout et `delta_P` peut etre negatif -- le socle ecrit alors une
    pression de sortie SUPERIEURE a celle d'entree, ce qui est le fait
    physique attendu.
    """

    INTERFACE = {'titre': 'Té aéraulique (jonction convergente ou divergente)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.2}, {'k': 'a', 'l': 'Largeur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'b', 'l': 'Hauteur (section rectangulaire)', 'u': 'm', 'defaut': None}, {'k': 'rho_override', 'l': 'Masse volumique imposée', 'u': 'kg/m³', 'defaut': None}, {'k': 'xi_branch', 'l': 'Coefficient de dérivation (modèle constant)', 'u': '', 'defaut': 1.8}, {'k': 'xi_straight', 'l': 'Coefficient de passage direct (modèle constant)', 'u': '', 'defaut': 0.6}, {'k': 'ashrae_code', 'l': 'Code ASHRAE (ex. SD5-1)', 'u': '', 'defaut': 'SD5-9'}, {'k': 'q_ratio_branch', 'l': 'Rapport de débits Qb/Qc', 'u': '', 'defaut': 0.3}, {'k': 'area_ratio_branch', 'l': 'Rapport de sections Ab/Ac', 'u': '', 'defaut': 0.25}, {'k': 'area_ratio_straight', 'l': 'Rapport de sections As/Ac', 'u': '', 'defaut': None}], 'choix': [{'k': 'mode', 'l': 'Voie calculée', 'options': ['branch', 'straight'], 'defaut': 'branch'}, {'k': 'model', 'l': 'Modèle de coefficient', 'options': ['constant', 'ashrae'], 'defaut': 'constant'}, {'k': 'shape', 'l': 'Forme de section', 'options': ['circular', 'rectangular'], 'defaut': 'circular'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'u', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'qv_m3_s', 'l': 'Débit volumique', 'u': 'm³/s'}, {'k': 'rho', 'l': 'Masse volumique', 'u': 'kg/m³'}, {'k': 'C_branch', 'l': 'Coefficient de branche (ASHRAE)', 'u': ''}, {'k': 'C_straight', 'l': 'Coefficient de passage (ASHRAE)', 'u': ''}]}

    def __init__(self):
        super().__init__()
        self.mode = 'branch'
        self.xi_branch = 1.8
        self.xi_straight = 0.6

        # --- story 80-5 : additif, tous les defauts ci-dessous preservent
        #     exactement le comportement anterieur ---
        self.model = 'constant'          # 'constant' (defaut) | 'ashrae'
        self.ashrae_code = None          # ex. 'ED5-1', 'SD5-1', 'SR5-13'
        self.junction_type = None        # None | 'converging' | 'diverging'
        self.q_ratio_branch = None       # Qb/Qc
        self.area_ratio_branch = None    # Ab/Ac  = (Db/Dc)^2 en rond
        self.area_ratio_straight = None  # As/Ac, pour les tables a 3 entrees
        self.C_branch = None             # sortie : coefficient de branche
        self.C_straight = None           # sortie : coefficient de passage
        self.citation = None
        self.clamped = None

    # ------------------------------------------------------------------
    # mode ASHRAE
    # ------------------------------------------------------------------

    def _mode_normalise(self):
        return 'straight' if (self.mode or '').strip().lower() == 'straight' \
            else 'branch'

    def _resolved_shape(self):
        """Forme REELLEMENT retenue par le socle, pas l'attribut brut.

        `_resolve_section()` bascule en 'rectangular' des que `a` et `b` sont
        renseignes, meme si `shape` vaut 'circular'. Une garde appuyee sur
        `self.shape` brut ne se declencherait jamais dans ce cas.
        """
        shape = (self.shape or 'circular').strip().lower()
        if self.a is not None and self.b is not None and shape == 'circular':
            shape = 'rectangular'
        return shape

    def _check_code(self, code):
        """Sens de la jonction et forme de section (AC5).

        Un te convergent N'EST PAS un divergent pris a l'envers : ASHRAE en
        fait une regle de nomenclature, pas une commodite. ED5/ER5 d'un
        cote, SD5/SR5 de l'autre.
        """
        prefixe = (code or '').strip().upper()
        if len(prefixe) < 2:
            raise ValueError("code de fitting %r illisible" % (code,))

        sens = _SENS.get(prefixe[0])
        forme = _FORME.get(prefixe[1])
        if sens is None or forme is None:
            raise ValueError(
                "le code %r n'appartient a aucune famille de jonction "
                "(attendu ED5-*, ER5-* convergents, SD5-*, SR5-* divergents)."
                % (code,))

        if self.junction_type is not None:
            demande = str(self.junction_type).strip().lower()
            if demande != sens:
                raise ValueError(
                    "le code %r est une jonction %s, or ce te est declare %s. "
                    "Un convergent n'est PAS un divergent pris a l'envers : "
                    "ASHRAE en fait une regle de nomenclature (2001, ch.34, "
                    "p.34.12, Table 4)." % (code, sens, demande))

        resolue = self._resolved_shape()
        if forme != resolue:
            raise ValueError(
                "le code %r est un fitting %s, mais la section resolue est "
                "%s. Les tables rondes et rectangulaires du ch.34 ne sont pas "
                "interchangeables." % (code, forme, resolue))

    def _check_debits(self, exiger_q):
        """Conservation et bornes du partage de debit (AC4, AC6).

        Qs/Qc = 1 - Qb/Qc est une identite : le rapport direct n'est jamais
        saisi separement, il est DERIVE. Une incoherence est donc
        impossible a introduire -- elle est evitee par construction plutot
        que detectee apres coup.

        Les bornes 0 et 1 sont REFUSEES et non bornees : a Qb/Qc -> 0 les
        coefficients divergent (SD5-1 atteint 73.59 a 0.1), une valeur
        bornee y serait absurde d'un ordre de grandeur.
        """
        if not exiger_q:
            return
        q = self.q_ratio_branch
        if q is None:
            raise ValueError(
                "le fitting %r est tabule en rapport de debit : renseigner "
                "`q_ratio_branch` (Qb/Qc)." % (self.ashrae_code,))
        q = float(q)
        if not (0.0 < q < 1.0):
            raise ValueError(
                "q_ratio_branch = %g hors de ]0 ; 1[. Qb/Qc = 0 ou 1 n'est pas "
                "un point de table : les coefficients de jonction divergent "
                "vers zero (SD5-1 : 73.59 a Qb/Qc = 0.1). Aucune valeur n'est "
                "bornee ni extrapolee." % (q,))

    def _variables(self, code, quantity):
        """Assemble les axes reclames par la table, PAR LEUR NOM.

        Confondre deux axes d'une jonction ne leve aucune erreur
        arithmetique : sur SD5-1, (Ab/Ac = 0.3 ; Qb/Qc = 0.1) vaut 6.29 et
        la transposee 0.48 -- un facteur 13, invisible, les deux tables
        etant carrees 9x9 avec les memes libelles d'axes.
        """
        variables = {}
        for axe in ashrae_fittings.axis_names(code, quantity=quantity):
            if axe.startswith('Qb'):
                variables[axe] = float(self.q_ratio_branch)
            elif axe.startswith('Qs'):
                variables[axe] = 1.0 - float(self.q_ratio_branch)
            elif axe.startswith('Ab'):
                if self.area_ratio_branch is None:
                    raise ValueError(
                        "le fitting %r est tabule en %r : renseigner "
                        "`area_ratio_branch` (Ab/Ac). ⚠️ C'est un rapport de "
                        "SECTIONS, soit (Db/Dc)^2 en conduit rond, pas Db/Dc."
                        % (code, axe))
                variables[axe] = float(self.area_ratio_branch)
            elif axe.startswith('As'):
                if self.area_ratio_straight is None:
                    raise ValueError(
                        "le fitting %r est tabule en %r : renseigner "
                        "`area_ratio_straight` (As/Ac)." % (code, axe))
                variables[axe] = float(self.area_ratio_straight)
            else:
                raise ValueError(
                    "l'axe %r du fitting %r n'a pas d'attribut correspondant "
                    "sur ce composant." % (axe, code))
        return variables

    def _coefficient(self, code, quantity):
        """Rend `(resultat, motif)` : l'un des deux est None.

        🔴 UNE VOIE INDISPONIBLE NE DOIT PAS EMPECHER L'AUTRE. Les tables de
        jonction etant TRIANGULAIRES, le regime qui rend Cb parfaitement
        tabule peut placer Cs dans un trou -- et reciproquement. Mesure sur
        SR5-13 a (As/Ac = Ab/Ac = 0.5 ; Qb/Qc = 0.3) : Cb = 2.07 est un
        NOEUD TABULE, tandis que le Qs/Qc = 0.7 correspondant sort du
        domaine de la ligne Cs.

        Le motif est donc CONSERVE et re-leve seulement si c'est la voie
        demandee qui manque : le composant expose les deux coefficients,
        mais n'echoue que sur celui dont il a besoin.
        """
        try:
            variables = self._variables(code, quantity)
        except KeyError:
            # grandeur absente de ce fitting : SR5-3 et SR5-5 ne publient
            # qu'un Cb dans le catalogue livre.
            return None, None
        try:
            return ashrae_fittings.coefficient(code, quantity=quantity,
                                               **variables), None
        except KeyError:
            return None, None
        except ashrae_fittings.OutOfTableError as motif:
            return None, motif

    def _xi_ashrae(self):
        code = self.ashrae_code
        if not code:
            raise ValueError(
                "model='ashrae' exige `ashrae_code` (ex. 'SD5-1'). Le mode "
                "ASHRAE decrit une jonction par son code de construction.")

        self._check_code(code)

        axes = []
        for q in ('Cb', 'Cs', 'Co'):
            try:
                axes.extend(ashrae_fittings.axis_names(code, quantity=q))
            except KeyError:
                continue
        self._check_debits(any(a.upper().startswith('Q') for a in axes))

        resultats = {}
        motifs = {}
        for quantity in ('Cb', 'Cs', 'Co'):
            r, motif = self._coefficient(code, quantity)
            if r is not None:
                resultats[quantity] = r
            elif motif is not None:
                motifs[quantity] = motif

        if not resultats and not motifs:
            raise ValueError(
                "aucune grandeur exploitable pour le fitting %r" % (code,))

        # Un fitting symetrique (ER5-4, SR5-14) ou 1D (ED5-6, ER5-2, ER5-3)
        # ne publie qu'un Co unique : il vaut pour la voie calculee.
        if 'Co' in resultats:
            self.C_branch = resultats['Co']['value']
            self.C_straight = resultats['Co']['value']
        else:
            self.C_branch = resultats['Cb']['value'] if 'Cb' in resultats else None
            self.C_straight = resultats['Cs']['value'] if 'Cs' in resultats else None

        if resultats:
            premier = list(resultats.values())[0]
            self.citation = premier['citation']
            self.clamped = any(bool(r['clamped']) for r in resultats.values())

        voie = self._mode_normalise()
        valeur = self.C_branch if voie == 'branch' else self.C_straight
        if valeur is None:
            # La voie demandee est hors domaine : on releve SON motif, pas
            # un message generique -- et surtout pas celui de l'autre voie.
            attendue = 'Cb' if voie == 'branch' else 'Cs'
            if attendue in motifs:
                raise motifs[attendue]
            if 'Co' in motifs:
                raise motifs['Co']
            raise ValueError(
                "le fitting %r ne publie pas de coefficient pour la voie %r "
                "dans le catalogue 2001 detenu. Grandeurs disponibles : %s."
                % (code, voie, sorted(resultats)))
        return valeur

    # ------------------------------------------------------------------

    def xi(self):
        if self.model == 'constant':
            if (self.mode or '').strip().lower() == 'straight':
                return float(self.xi_straight)
            return float(self.xi_branch)
        if self.model == 'ashrae':
            return self._xi_ashrae()
        raise ValueError(
            "model=%r inconnu : attendu 'constant' (defaut) ou 'ashrae'. Pas "
            "de repli silencieux sur le defaut." % (self.model,))

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        return self.xi() * 0.5 * rho * u**2

    def calculate(self):
        super().calculate()
        if self.model == 'ashrae':
            self.df.loc['Cb (-)'] = self.C_branch
            self.df.loc['Cs (-)'] = self.C_straight
            self.df.loc['ASHRAE fitting'] = self.ashrae_code
            self.df.loc['voie'] = self._mode_normalise()
            self.df.loc['citation'] = self.citation
            if self.clamped:
                self.df.loc['hors table'] = (
                    'valeur BORNEE sur un axe geometrique, non extrapolee')
