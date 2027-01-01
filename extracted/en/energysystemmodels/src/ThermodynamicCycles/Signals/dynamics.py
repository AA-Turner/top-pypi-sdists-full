# -*- coding: utf-8 -*-
"""Retards physiques d'une boucle de regulation -- blocs reutilisables.

ASHRAE Handbook-Fundamentals 2021 SI, ch.7 « Fundamentals of Control », p.7.2,
distingue deux retards, et ce sont les deux seuls que ce module modelise :

* le **retard du premier ordre** (« first-order lag ») : sa constante de temps
  est « le temps que met la grandeur reglee d'un systeme lineaire du premier
  ordre pour atteindre 63,2 % de sa valeur finale apres un echelon d'entree ».
  C'est le cas d'une sonde de temperature (« slow sensor ») ;
* le **retard pur** (« dead time ») : « le plus souvent le temps de transport
  du fluide modifie par l'organe de reglage d'un point a un autre ». C'est le
  cas du tuyau entre une vanne 3 voies et la sonde de depart.

Ces blocs ne portent aucune valeur physique par defaut : la constante de temps
d'une sonde est une donnee constructeur, le volume d'un tuyau sort de sa
geometrie. Ils sont pilotes par l'horloge ``Timestamp`` de l'appelant
(secondes ou date, meme convention que ``PIDController``) ; ``None`` veut dire
**regime permanent** : la sortie vaut l'entree et la memoire est effacee.
"""
import math
import warnings

from ThermodynamicCycles.Signals.PIDController import Object as _PID

#: References de ce module (invariant n.1 : aucune loi sans citation).
CITATION_RETARDS = ("ashrae_fundamentals_2021", "7", "p.7.2",
                    "first-order lag (63,2 %) et dead time (transport)")


def seconds_of(t):
    """Horodatage -> (secondes, nature) ; meme convention que le PID."""
    return _PID._en_secondes(t)


def _entree_finie(bloc, t, x):
    """Refuse une entree nan ou infinie, qui contaminerait toute la suite."""
    x = float(x)
    if not math.isfinite(x):
        raise ValueError("%s : entree %r a l'instant %r" % (bloc, x, t))
    return x


class FirstOrderLag:
    """Retard du premier ordre : tau.dy/dt = x - y.

    Integration EXACTE pour une entree constante sur le pas (bloqueur d'ordre
    zero) : y <- y + (1 - exp(-dt/tau)).(x - y). Apres un echelon et un pas
    egal a tau, la sortie a parcouru 1 - 1/e = 63,2 % de l'ecart : c'est la
    definition de la constante de temps d'ASHRAE (p.7.2). tau = 0 : sortie
    instantanee ; tau < 0 ou entree non finie : refus (VB41, 23/12/2026).
    """

    def __init__(self, tau_s=0.0):
        self.tau_s = float(tau_s)
        if not self.tau_s >= 0.0:
            raise ValueError("FirstOrderLag : tau_s >= 0 requis, recu %r" % (tau_s,))
        self.y = None
        self._t = None
        self._nature = None

    def reset(self):
        self.y = None
        self._t = None
        self._nature = None

    def update(self, t, x):
        x = _entree_finie("FirstOrderLag", t, x)
        if t is None or self.tau_s <= 0.0:
            # regime permanent, ou sonde instantanee
            self.reset()
            self.y = x
            return x
        s, nature = seconds_of(t)
        if self.y is None or self._t is None:
            self.y, self._t, self._nature = x, s, nature
            return x
        if nature != self._nature:
            raise ValueError("FirstOrderLag : horodatage en %s apres un horodatage en %s"
                             % (nature, self._nature))
        dt = s - self._t
        if dt < 0.0:
            raise ValueError("FirstOrderLag : le temps recule (%g s) ; appeler reset()" % dt)
        self.y += (1.0 - math.exp(-dt / self.tau_s)) * (x - self.y)
        self._t = s
        return self.y


class PlugFlowDelay:
    """Retard de transport d'un ecoulement piston dans un volume V.

    La grandeur transportee (enthalpie, temperature...) sort du volume quand
    le fluide qui la porte a parcouru tout le volume : la sortie a l'instant t
    est l'entree a l'instant t' tel que le volume ENTRE entre t' et t vaille V.
    C'est exact a debit variable ; a debit constant le retard vaut V/Qv.

    Hypotheses declarees : ecoulement piston (ni dispersion axiale ni melange),
    pas d'echange avec la paroi, debit jamais negatif (un debit nul fige le
    contenu du tuyau). Le contenu initial est uniforme, egal a la premiere
    entree recue.

    CONVENTION DE TENUE de l'entree (``hold``, 2026-11-26) :

    * ``'forward'`` (defaut, historique) : la valeur recue a l'instant t est
      celle du fluide qui entre A PARTIR de t. C'est la convention du regulateur
      echantillonne (PID adaptatif) : la commande calculee a t est tenue jusqu'au
      pas suivant (il la repasse a t, pas de temps nul) ;
    * ``'backward'`` : la valeur recue a t est celle du fluide entre PENDANT
      l'intervalle ecoule [t_prec, t]. C'est la convention du rejeu d'une serie
      chronologique (noeud 980) : la valeur du pas i est tenue sur
      [t_i, t_i + dt[ et l'horloge publiee est la FIN du pas, t_i + dt.
      Lire une telle serie en ``'forward'`` retarde la sortie d'UN PAS de trop
      (mesure : un retard de 1,5 pas rendait x_{i-2} au lieu de x_{i-1}).

    Le debit est, dans les deux cas, celui de l'intervalle ecoule.
    """

    HOLDS = ("forward", "backward")

    def __init__(self, volume_m3=0.0, hold="forward"):
        self.volume_m3 = float(volume_m3)
        if not self.volume_m3 >= 0.0:
            raise ValueError("PlugFlowDelay : volume_m3 >= 0 requis, recu %r" % (volume_m3,))
        self.hold = hold
        self._hist = []          # [(volume cumule entre, valeur entree)]
        self._cum = 0.0
        self._t = None
        self._nature = None
        self._seg = None         # debut (volume cumule) du dernier intervalle, 'backward'
        self.delay_s = None      # retard au debit courant, V/Qv (s)

    def reset(self):
        self._hist = []
        self._cum = 0.0
        self._t = None
        self._nature = None
        self._seg = None
        self.delay_s = None

    def _set_point(self, cum, x):
        """Rupture (cum, x) : remplace le dernier point s'il est au meme volume."""
        if self._hist and abs(self._hist[-1][0] - cum) <= 1e-12 * max(1.0, abs(cum)):
            self._hist[-1] = (self._hist[-1][0], x)
        else:
            self._hist.append((cum, x))

    def update(self, t, x, volume_flow_m3s):
        if self.hold not in self.HOLDS:
            raise ValueError("PlugFlowDelay : tenue %r inconnue (attendu %s)"
                             % (self.hold, " ou ".join(self.HOLDS)))
        x = _entree_finie("PlugFlowDelay", t, x)
        q = float(volume_flow_m3s)
        if not q >= 0.0:
            warnings.warn("PlugFlowDelay : debit %r a l'instant %r, traite comme nul"
                          % (volume_flow_m3s, t), stacklevel=2)
            q = 0.0
        self.delay_s = (self.volume_m3 / q) if q > 0.0 else math.inf
        if t is None or self.volume_m3 <= 0.0:
            self.reset()
            self.delay_s = (self.volume_m3 / q) if q > 0.0 else math.inf
            return x
        s, nature = seconds_of(t)
        if self._t is None:
            # tuyau rempli d'un fluide uniforme a la valeur d'entree
            self._t, self._nature = s, nature
            self._cum = 0.0
            self._hist = [(-self.volume_m3, x), (0.0, x)]
            return x
        if nature != self._nature:
            raise ValueError("PlugFlowDelay : horodatage en %s apres un horodatage en %s"
                             % (nature, self._nature))
        dt = s - self._t
        if dt < 0.0:
            raise ValueError("PlugFlowDelay : le temps recule (%g s) ; appeler reset()" % dt)
        self._t = s
        # le debit du pas est celui lu maintenant (bloqueur d'ordre zero)
        start = self._cum
        self._cum += q * dt
        if self.hold == "backward":
            # la valeur est celle du fluide entre pendant [t_prec, t] : rupture
            # au DEBUT de l'intervalle ; une reevaluation au meme instant
            # (dt = 0) corrige la valeur de ce meme intervalle
            if dt > 0.0:
                self._seg = start
                self._set_point(start, x)
            elif self._seg is not None:
                self._set_point(self._seg, x)
            else:
                # meme instant que le remplissage initial : contenu uniforme
                self._hist = [(-self.volume_m3, x), (0.0, x)]
        elif dt > 0.0:
            self._hist.append((self._cum, x))
        else:
            self._hist[-1] = (self._cum, x)
        target = self._cum - self.volume_m3
        # oublier ce qui est sorti depuis longtemps (garder un point avant la cible)
        while len(self._hist) > 2 and self._hist[1][0] <= target:
            self._hist.pop(0)
        # Chaque point (cum_k, x_k) est une rupture : a partir du volume cumule
        # cum_k, le fluide entre porte x_k. La sortie est la valeur du dernier
        # point dont le volume cumule ne depasse pas `target`.
        for k in range(len(self._hist) - 1, -1, -1):
            if self._hist[k][0] <= target + 1e-12 * max(1.0, abs(target)):
                return self._hist[k][1]
        return self._hist[0][1]
