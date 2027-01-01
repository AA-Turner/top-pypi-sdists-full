# -*- coding: utf-8 -*-
"""Ordonnanceur DIFFERE (dirty-queue) pour la propagation de pression/debit.

Probleme resolu
---------------
Historiquement, `FluidPort.P`/`.F` rappellent leur `callback` en SYNCHRONE des
qu'ils changent -> cascade de recalculs recursive (chaque recalcul repose des
pressions qui re-declenchent des callbacks...). Sur un reseau, c'est lent et
fragile (piles profondes, ordre non maitrise).

Solution
--------
Un ordonnanceur partage transforme cette cascade en propagation ITERATIVE :
- le setter marque le composant « sale » (`mark_dirty`) au lieu de recalculer ;
- un unique `solve()` draine la file jusqu'au POINT FIXE (chaque composant
  recalcule, ce qui peut re-empiler ses voisins ; on s'arrete quand plus rien ne
  change, garanti par la detection de changement de valeur du FluidPort) ;
- en mode ASYNCHRONE (app Qt), le drain est programme via `QTimer.singleShot(0)`
  -> les changements d'un meme tour d'evenements sont regroupes en UN drain.

Retro-compatibilite (ZERO regression)
-------------------------------------
Si AUCUN ordonnanceur n'est actif (defaut), `FluidPort` rappelle le `callback` en
synchrone exactement comme avant. L'ordonnanceur est OPT-IN (active par l'app ou
via `propagation_context`). Les modeles existants (TA_Valve, StraightPipe, ...)
n'ont RIEN a changer : ils beneficient du differe des qu'un ordonnanceur est actif.
"""

import logging
import threading
from collections import deque

# Ordonnanceur actif PAR THREAD (piège « État global » de CLAUDE.md, corrigé
# le 09/11/2026). C'était une variable de module : un `propagation_context`
# ouvert dans un thread captait en file les écritures de port d'un AUTRE
# thread, que celui-ci ne voyait jamais drainées. Le seul usage du dépôt pose
# et lit l'ordonnanceur dans le même thread (bloc `with`) : il est inchangé.
_STATE = threading.local()


def get_active_scheduler():
    """Ordonnanceur actif du thread courant, ou None (mode synchrone historique)."""
    return getattr(_STATE, 'active', None)


def set_active_scheduler(sched):
    """Definit l'ordonnanceur actif du thread courant ; renvoie le precedent
    (pour restauration)."""
    prev = getattr(_STATE, 'active', None)
    _STATE.active = sched
    return prev


class PropagationScheduler:
    """File de composants « sales » drainee jusqu'au point fixe.

    async_mode=True : le drain est programme via QTimer.singleShot(0) (regroupe
    les changements d'un tour d'evenements). Repli synchrone si pas de boucle Qt.
    async_mode=False : les changements sont mis en file ; le drain a lieu a la
    sortie du `propagation_context` ou via `solve()` explicite.
    """

    def __init__(self, async_mode=False, max_steps=1_000_000):
        self._queue = deque()
        self._inqueue = set()        # cles des callbacks en attente (anti-doublon)
        self._draining = False
        self._async = bool(async_mode)
        self._async_pending = False
        self.max_steps = int(max_steps)
        self.steps = 0               # nb de recalculs au dernier drain (diagnostic)

    @staticmethod
    def _key(cb):
        # Identite stable d'une methode liee : (owner, fonction).
        owner = getattr(cb, "__self__", None)
        func = getattr(cb, "__func__", cb)
        return (id(owner), id(func))

    def mark_dirty(self, cb):
        """Empile le callback d'un composant a recalculer (anti-doublon)."""
        if cb is None:
            return
        k = self._key(cb)
        if k in self._inqueue:
            return
        self._inqueue.add(k)
        self._queue.append((k, cb))
        if self._async:
            self._schedule_async()

    def _schedule_async(self):
        if self._async_pending:
            return
        self._async_pending = True
        try:
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(0, self._async_drain)
        except Exception:
            # Pas de boucle Qt disponible -> repli synchrone immediat.
            self._async_pending = False
            if not self._draining:
                self.solve()

    def _async_drain(self):
        self._async_pending = False
        self.solve()

    def solve(self):
        """Draine la file jusqu'au point fixe (iteratif, sans recursion)."""
        if self._draining:
            return self.steps
        self._draining = True
        self.steps = 0
        try:
            while self._queue:
                if self.steps >= self.max_steps:
                    break
                k, cb = self._queue.popleft()
                self._inqueue.discard(k)
                self.steps += 1
                try:
                    cb()
                except Exception:
                    # Un composant incomplet ne doit pas casser la propagation.
                    logging.getLogger(__name__).debug("Erreur contournée : propagation : composant incomplet, étape sautée", exc_info=True)
        finally:
            self._draining = False
        return self.steps

    def pending(self):
        return len(self._queue)


class TwoPortPressureMixin:
    """Comportement de propagation de pression pour un modele hydraulique 2 ports
    (Inlet/Outlet) qui recoit un DEBIT et calcule sa perte de charge.

    Fournit :
      - `_wire_pressure_callbacks()` : callback backend sur Outlet ET Inlet
        (declencheur : une pression imposee rappelle calculate()) ;
      - `_pressure_ref()` : pression connue (Inlet.P sinon Outlet.P) pour calculer
        l'etat/rho meme quand on remonte depuis l'aval ;
      - `_propagate_pressure(dp_pa)` : ecrit la pression dans le BON SENS :
          * Outlet.P connue (imposee en aval) -> Inlet.P = Outlet.P + dP (amont) ;
          * sinon Inlet.P connue              -> Outlet.P = Inlet.P - dP (forward).
        L'ecriture du port « calcule » est SILENCIEUSE (pas de re-declenchement).

    A utiliser : heriter du mixin, appeler `_wire_pressure_callbacks()` en fin de
    __init__, remplacer `self.Outlet.P = P - dP` par `self._propagate_pressure(dP)`,
    et lire la pression via `self._pressure_ref()` au lieu de `self.Inlet.P` seul.
    """

    MIN_VALID_PRESSURE_PA = 1.0e5

    def _wire_pressure_callbacks(self):
        self._pp_busy = False
        if getattr(self, "Outlet", None) is not None:
            self.Outlet.callback = self._on_pressure_change
        if getattr(self, "Inlet", None) is not None:
            self.Inlet.callback = self._on_pressure_change

    def _on_pressure_change(self):
        """Une pression de port a change (imposee) -> recalcul (garde re-entrance)."""
        if getattr(self, "_pp_busy", False):
            return
        self._pp_busy = True
        try:
            self.calculate()
        except Exception:
            logging.getLogger(__name__).debug("Erreur contournée : recalcul après changement de pression impossible", exc_info=True)
        finally:
            self._pp_busy = False

    def _pressure_ref(self):
        """Pression connue pour l'etat/rho : Inlet.P sinon Outlet.P."""
        pin = getattr(self.Inlet, "P", None)
        if pin is not None:
            return pin
        return getattr(self.Outlet, "P", None)

    @staticmethod
    def _set_p_silent(port, value):
        """Fixe port.P sans declencher son callback (ecriture d'une sortie calculee)."""
        if port is None:
            return
        cb = getattr(port, "callback", None)
        port.callback = None
        try:
            port.P = value
        finally:
            port.callback = cb

    def _carry_composition(self):
        """Reporte la COMPOSITION de l'entree sur la sortie.

        Un element a deux ports -- singularite, gaine, vanne, tuyau -- fait
        chuter la pression ; il ne SEPARE pas les especes. Sa sortie a donc
        exactement la composition de son entree. Sans ce report, un melange
        traversait le composant et en ressortait sans composition : le
        transport retabli par `Fluid_connect` (it. 20) s'arretait au premier
        appareil.
        """
        entree = getattr(self, 'Inlet', None)
        sortie = getattr(self, 'Outlet', None)
        if entree is None or sortie is None:
            return
        composition = getattr(entree, 'composition', None)
        if not composition:
            return
        sortie.composition = dict(composition)
        sortie.composition_basis = getattr(entree, 'composition_basis', None)
        backend = getattr(entree, 'thermo_backend', None)
        if backend and backend != 'coolprop':
            sortie.thermo_backend = backend

    def _propagate_pressure(self, dp_pa):
        """Propage la pression selon ce qui est connu (aval->amont prioritaire).

        Reporte aussi la composition : la perte de charge ne separe pas les
        especes (voir `_carry_composition`)."""
        self._carry_composition()
        try:
            dp = float(dp_pa)
        except (TypeError, ValueError):
            dp = 0.0
        pin = getattr(self.Inlet, "P", None)
        pout = getattr(self.Outlet, "P", None)
        floor = getattr(self, "MIN_VALID_PRESSURE_PA", 1.0e5)
        upstream = pout is not None and self._pp_prefer_upstream(pin, pout)
        dp = self._adapt_dp_to_fluid(dp, pin, pout, upstream)
        # Priorite : pression AVAL imposee -> on remonte l'amont (contre-courant).
        if upstream:
            self._set_p_silent(self.Inlet, max(floor, pout + dp))
            self._pp_outlet_value = None
        elif pin is not None:
            value = max(floor, pin - dp)
            self._set_p_silent(self.Outlet, value)
            # Memorise la sortie CALCULEE : un recalcul ulterieur (parametres
            # modifies, meme entree) repart en forward tant que personne n'a
            # impose une autre valeur en aval.
            self._pp_outlet_value = value

    #: Une singularite subit sa perte de charge : elle s'adapte au fluide.
    #: Un organe qui IMPOSE sa perte (regulateur de pression differentielle)
    #: met ce drapeau a False.
    FLUID_REGIME_ADAPT = True
    #: Singularite en vapeur humide : 'raise' (defaut, aucune correlation
    #: detenue) ou 'homogeneous' (hypothese declaree = calcul historique).
    two_phase_policy = 'raise'
    #: coefficient B de Chisholm (1985, eq. 11) pour two_phase_policy='chisholm'
    chisholm_B = None

    def _adapt_dp_to_fluid(self, dp, pin, pout, upstream):
        """Perte de charge adaptee a la nature du fluide recu.

        Liquide : `dp` est rendu tel quel (meme objet), rien ne change.
        Gaz au-dela de 10 % de perte : masse volumique moyenne (Rennels
        eq. 4.8-4.9), refus au-dela de 40 %. Vapeur humide : refus explicite,
        sauf hypothese homogene declaree. Voir
        `ThermodynamicCycles.Hydraulic.fluid_regime.adapt_singular_dp`.
        """
        self.fluid_regime = None
        self.quality = None
        self.flow_method = None
        self.delta_P_incompressible = dp
        if not getattr(self, "FLUID_REGIME_ADAPT", True):
            return dp
        inlet = getattr(self, "Inlet", None)
        p_ref = pout if upstream else pin
        if inlet is None or p_ref is None or not dp:
            return dp
        from ThermodynamicCycles.Hydraulic import fluid_regime
        new_dp, info = fluid_regime.adapt_singular_dp(
            getattr(inlet, "fluid", None), p_ref, getattr(inlet, "h", None), dp,
            upstream=upstream, two_phase_policy=self.two_phase_policy,
            chisholm_B=self.chisholm_B)
        self.fluid_regime = info['regime']
        self.quality = info['quality']
        self.flow_method = info['method']
        if new_dp is not dp:
            # la perte publiee par le modele suit la pression ecrite
            if getattr(self, "delta_P", None) == dp:
                self.delta_P = new_dp
        return new_dp

    def _adapt_branch_dp(self, dp, fluid, p_ref, h, upstream=False):
        """Variante de `_adapt_dp_to_fluid` pour une branche de te : l'etat
        de reference est donne explicitement. La premiere branche fixe les
        attributs publies (regime, titre) ; la methode retenue est la plus
        exigeante des branches."""
        if not getattr(self, "FLUID_REGIME_ADAPT", True) or p_ref is None or not dp:
            return dp
        from ThermodynamicCycles.Hydraulic import fluid_regime
        new_dp, info = fluid_regime.adapt_singular_dp(
            fluid, p_ref, h, dp, upstream=upstream,
            two_phase_policy=self.two_phase_policy,
            chisholm_B=self.chisholm_B)
        self.fluid_regime = info['regime']
        self.quality = info['quality']
        if new_dp is not dp or not getattr(self, "flow_method", None):
            self.flow_method = info['method']
        return new_dp

    def _pp_prefer_upstream(self, pin, pout):
        """Choisit le sens : aval->amont si la sortie est IMPOSEE. Surcharge possible
        (ex. reference forcee amont).

        ⚠️ Correction 2026-09 : une sortie que le modele a lui-meme calculee
        au tour precedent n'est pas une imposition. Sans ce garde-fou, la
        sequence << Fluid_connect (declenche un 1er calcul aux parametres par
        defaut) -> reglage des parametres -> calculate() >> -- celle de TOUS
        les noeuds PyqtSimulator -- basculait le 2e calcul en mode inverse et
        ECRASAIT la pression d'entree (Inlet.P = P_out_defaut + dP_reel) : la
        pression de sortie affichee restait celle des parametres par defaut.
        """
        mode = str(getattr(self, "pressure_propagation", "auto") or "auto").strip().lower()
        if mode == "forward":
            return False
        if mode == "upstream":
            return pout is not None
        if pout is None:
            return False
        if pin is not None and pout == getattr(self, "_pp_outlet_value", None):
            return False   # sortie calculee par nous-memes, entree connue : forward
        return True        # auto : une sortie IMPOSEE prime


class propagation_context:
    """Contexte activant un ordonnanceur differe.

        with propagation_context() as sched:
            sink.Inlet.P = 2e5      # empile, ne recalcule pas en cascade
        # -> drain automatique a la sortie (mode sync)

    En mode async, le drain est programme (QTimer) au lieu d'etre force a la sortie.
    """

    def __init__(self, async_mode=False):
        self.sched = PropagationScheduler(async_mode=async_mode)
        self._prev = None

    def __enter__(self):
        self._prev = set_active_scheduler(self.sched)
        return self.sched

    def __exit__(self, exc_type, exc, tb):
        try:
            if not self.sched._async:
                self.sched.solve()
        finally:
            set_active_scheduler(self._prev)
        return False
