# -*- coding: utf-8 -*-
"""Nœud Bouclage (recyclage) : flux de coupure d'une boucle FERMÉE.

Le moteur historique évalue la scène en remontant les entrées depuis les nœuds
terminaux : dans une boucle fermée, cette remontée revient sur elle-même et
n'aboutit pas. Ce nœud, placé n'importe où dans la boucle, la coupe :

* sa SORTIE délivre l'état estimé [fluide, F, P, h] (champs du nœud au premier
  calcul, puis la dernière estimation) -- elle ne remonte PAS son entrée ;
* son ENTRÉE reçoit l'état qui revient après un tour de boucle.

`CalculatorSubWindow._solveRecycles` itère (accélération de Wegstein du
`FlowsheetSolver` existant) jusqu'à ce que l'état revenu égale l'état estimé,
sur F, P et h. Le résidu affiché est MESURÉ ; une boucle non convergée est
signalée comme telle (invariant n.3 de CLAUDE.md).

Le débit d'une boucle fermée n'est fixé par aucun composant (la charge du
circuit est arbitraire) : c'est le champ « débit » de ce nœud qui le fixe.

Pression (25/12/2026, défaut inchangé) : « Itérée » = la pression fait partie
du point fixe, ce qui suppose que les élévations (pompes) égalent les pertes de
charge sur un tour. Une boucle d'eau à circulateur de hauteur constante ne le
vérifie pas : la pression gagne le même écart à chaque tour et le calcul
n'aboutit jamais. « Imposée ici » fait du nœud le point de pression de la boucle
(vase d'expansion) : sa sortie est toujours à la pression du champ, la pression
n'entre plus dans le résidu, et l'écart retour − imposée (bar) est publié
(`ecart_pression_bar`, et dans le statut).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_RECYCLE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, COOLPROP_FLUIDS


@register_node(OP_NODE_RECYCLE)
class CalcNode_Recycle(CalcNode):
    icon = "icons/iso_bouclage_recyclage.svg"
    op_code = OP_NODE_RECYCLE
    op_title = "Bouclage (recyclage)"
    content_label_objname = "calc_node_recycle"

    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420
    PRESSION_ITEREE = "Itérée (point fixe sur la pression)"
    PRESSION_IMPOSEE = "Imposée ici (vase d'expansion : pression du champ)"
    CHOICES = [
        ("fluid", "Type de fluide", COOLPROP_FLUIDS, "water"),
        ("pression", "Pression", [PRESSION_ITEREE, PRESSION_IMPOSEE], PRESSION_ITEREE),
    ]
    FIELDS = [
        ("f", "débit (kg/s) -- fixe le débit de la boucle", 1.0),
        ("h", "enthalpie estimée (kJ/kg)", 400.0),
        ("p", "pression estimée (bar)", 1.01325),
        ("tol", "tolérance relative (-)", 1e-6),
        ("maxit", "itérations max (-)", 200),
    ]
    RESULTS = [
        ("residu", "Résidu relatif (-)"),
        ("iter", "Itérations"),
        ("statut", "Statut"),
    ]

    #: indices de l'etat itere ([fluide, F, P, h]) ; « Bouclage solution »
    #: y ajoute la fraction massique et la temperature.
    TEAR_INDICES = (1, 2, 3)

    # Defauts de CLASSE : `CalcNode.__init__` evalue deja le noeud.
    _guess = None
    _guess_key = None
    #: résidu relatif et itérations MESURÉS par `_solveRecycles` (None tant
    #: qu'aucun calcul de bouclage n'a eu lieu -- invariant n.3).
    _last_residual = None
    _last_iterations = None

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "F_kgs": "Débit de la boucle (kg/s)",
        "P_bar": "Pression estimée (bar)",
        "h_kJ_kg": "Enthalpie estimée (kJ/kg)",
        "tear_residual": "Résidu relatif de coupure (-)",
        "iterations": "Itérations de bouclage",
        "ecart_pression_bar": "Écart de pression au bouclage, retour − imposée (bar)",
    }

    @property
    def _signal_model(self):
        """État de coupure courant et convergence mesurée du bouclage."""
        from types import SimpleNamespace
        try:
            state = self.estimate()
            return SimpleNamespace(
                F_kgs=float(state[1]), P_bar=float(state[2]), h_kJ_kg=float(state[3]),
                tear_residual=self._last_residual, iterations=self._last_iterations,
                ecart_pression_bar=self._pressure_gap_bar)
        except Exception:
            return None

    def record_convergence(self, residual, iterations):
        """Consigne le résidu et le nombre d'itérations mesurés par le solveur."""
        self._last_residual = None if residual is None else float(residual)
        self._last_iterations = None if iterations is None else int(iterations)

    #: écart de pression retour − imposée (bar) du dernier tour ; None si la
    #: pression est itérée ou tant qu'aucun calcul n'a eu lieu.
    _pressure_gap_bar = None

    def pressure_is_imposed(self):
        """Vrai si le nœud impose la pression de la boucle (choix « Pression »).
        Les nœuds dérivés sans ce choix (« Bouclage solution ») l'itèrent."""
        return self.choice("pression", self.PRESSION_ITEREE) == self.PRESSION_IMPOSEE

    def iterated_indices(self):
        """Indices de l'état que `_solveRecycles` itère et compte dans le résidu :
        `TEAR_INDICES`, sans la pression (indice 2) quand le nœud l'impose."""
        if self.pressure_is_imposed():
            return tuple(k for k in self.TEAR_INDICES if k != 2)
        return tuple(self.TEAR_INDICES)

    def record_pressure_gap(self, returned, estimate):
        """Consigne l'écart de pression retour − imposée du tour (pression imposée seulement)."""
        self._pressure_gap_bar = None
        if self.pressure_is_imposed():
            try:
                self._pressure_gap_bar = float(returned[2]) - float(estimate[2])
            except (TypeError, ValueError, IndexError):
                pass

    def pressure_gap_text(self):
        """Complément du statut : l'écart de pression qu'absorbe le point de pression imposée."""
        if self._pressure_gap_bar is None:
            return ""
        return " ; pression imposée, écart au bouclage %+.4g bar" % self._pressure_gap_bar

    def _field_state(self):
        return [self.choice("fluid"), self.num("f"), self.num("p"), self.num("h")]

    #: débit saisi dans le champ, retenu hors calcul (pendant le calcul, le champ vaut le signal reçu)
    _debit_saisi = None

    def commanded_flow(self):
        """Débit imposé par un signal relié au champ « débit » (kg/s) ; None sans un tel lien.

        Débit commandé par l'aval (26/12/2026) : un émetteur ou un régulateur publie le débit
        qu'il demande, le Bouclage l'impose à la boucle. Le débit SAISI devient le débit
        maximal (organe de réglage grand ouvert) : le débit demandé est borné par lui, et il
        s'applique tant que rien n'est demandé (émetteur pas encore calculé, demande au-dessus
        de ce que l'émetteur peut rendre). La valeur est relue à chaque tour ; l'écart entre
        deux tours entre dans le résidu du solveur (retour − estimation sur F) : « convergé »
        n'est annoncé que lorsque le débit demandé ne bouge plus."""
        from PyqtSimulator.nodes import signal_bus as bus
        scene = getattr(self, "scene", None)
        relie = scene is not None and any(
            str(lien.get("tgt_attr")) == bus.PREFIXE_CHAMP + "f"
            and bus._resolve_node_ref(scene, lien.get("tgt")) is self
            for lien in bus._links(scene))
        if not relie:
            return None
        recu = bus.valeurs_des_champs(self).get("f")
        saisi = self.num("f")
        if recu is not None and saisi == recu and self._debit_saisi is not None:
            saisi = self._debit_saisi            # calcul en cours : le champ porte le signal
        else:
            self._debit_saisi = saisi
        if recu is None or not recu > 0.0:
            return saisi
        return min(recu, saisi)

    def estimate(self):
        """Estimation courante. Repart des champs si l'utilisateur les a changés
        depuis le dernier calcul (sinon reprise à chaud)."""
        commande = self.commanded_flow()
        if commande is not None:
            # le débit vient du signal : il ne compte pas dans la clé (sa variation d'un tour à
            # l'autre ne doit pas renvoyer P et h à leurs champs) et remplace toujours l'estimation
            key = (self.choice("fluid"), "débit commandé", self.num("p"), self.num("h"))
            if self._guess is None or key != self._guess_key:
                self._guess = [key[0], commande, key[2], key[3]]
                self._guess_key = key
            self._guess[1] = commande
            return list(self._guess)
        key = tuple(self._field_state())
        if self._guess is None or key != self._guess_key:
            self._guess = list(key)
            self._guess_key = key
        return list(self._guess)

    def set_estimate(self, state):
        self._guess = list(state)

    def evalImplementation(self):
        # Ne remonte PAS l'entrée : c'est ce qui coupe la boucle.
        self.value = self.estimate()
        self.markDirty(False)
        self.markInvalid(False)
        self.grNode.setToolTip("")
        return self.value
