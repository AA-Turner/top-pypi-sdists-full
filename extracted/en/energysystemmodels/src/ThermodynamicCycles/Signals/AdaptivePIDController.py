# -*- coding: utf-8 -*-
"""Regulateur PID adaptatif : il reestime le gain du procede et recale ses gains.

Ce module ne remplace pas ``PIDController`` : il en HERITE. Avec
``adaptation = 'off'`` il se comporte exactement comme un PID a gains fixes.

Pourquoi adapter
----------------
« The gain of a transfer function is the amount the output of the component
changes per unit of change of input under steady-state conditions. [...] many
control components are nonlinear and have gains that depend on the operating
conditions » (ASHRAE Fundamentals 2021 SI, ch.7 p.7.2). La p.7.3 donne le cas
type : « entering fluid temperatures at a coil affect the way the leaving
temperature responds to the valve position » -- une vanne 3 voies de depart
chauffage dont le primaire passe de 40 a 70 °C voit son gain multiplie par
(70 - T_retour) / (40 - T_retour). Un PI regle une fois devient trop
nerveux, puis oscille. « Adaptive Control. An adaptive controller adjusts the
parameters that define its response as the dynamic characteristics of the
process change. If the controller is PID based, then it adjusts feedback
gains » (meme page).

Loi de recalage
---------------
Les reglages en boucle ouverte d'ASHRAE (methode « first-order-plus-dead-time »,
p.7.20, eq. 10 a 16) donnent une bande proportionnelle PROPORTIONNELLE au gain
du procede (PI : PB = 0,9.Gain/(TC/TD), eq. 12) et des temps integral et
derive qui n'en dependent PAS (Ti = 3,33.TD, eq. 13 ; Td = 0,5.TD, eq. 16).
Le gain proportionnel etant l'inverse de la bande (p.7.3), un reglage
(Kp0, Ki0, Kd0) valide pour un gain de procede K0 se transpose a un gain K par

    Kp = Kp0.K0/K     Ki = Ki0.K0/K     Kd = Kd0.K0/K

(Ti = Kp/Ki et Td = Kd/Kp inchanges). Le gain de boucle Kp.K reste celui du
reglage d'origine. Le terme integral est conserve au changement de gain
(transfert sans a-coup : Ki.integrale ne saute pas).

D'ou vient le gain du procede
-----------------------------
* ``adaptation = 'signal'`` : ``process_gain`` est RECU (lien de signal) d'un
  equipement qui le calcule a partir de sa physique -- par exemple
  ``Valve3Way.gain_T_per_opening``. C'est un ordonnancement de gains par
  modele.
* ``adaptation = 'online'`` : ``process_gain`` est ESTIME en ligne a partir
  des seules commandes et mesures, sur le modele premier ordre + retard pur
  d'ASHRAE (p.7.2, Fig. 3 ; p.7.20) de constante de temps TC et de retard TD :

      y_k = a.y_k-1 + (1 - a).(K.u(t_k-1 - TD) + c),   a = exp(-dt/TC)

  La difference de deux pas elimine le decalage c (temperature de retour,
  inconnue et variable) :

      dz_k = (1 - a).K.du_k,   z_k = y_k - a.y_k-1

  et K est la solution des moindres carres ponderes par un oubli
  exponentiel de memoire ``memory_s`` (ce n'est pas une valeur physique,
  c'est un reglage). Sans excitation suffisante (``du_min``) l'estimation
  est GELEE -- elle ne derive pas. ECART CONNU : le modele est lineaire ; un
  procede non lineaire (caracteristique de vanne) donne le gain moyen sur la
  plage parcourue pendant la memoire.
* ``adaptation = 'off'`` : PID a gains fixes (Kp0, Ki0, Kd0).

Le gain estime est borne a [ratio_min, ratio_max] fois K0 et doit garder le
signe de K0 : un gain de signe contraire voudrait dire que le sens d'action
est faux, et le regulateur ne l'inverse pas de lui-meme (statut publie).
"""
import math

import pandas as pd

from ThermodynamicCycles.Signals.PIDController import Object as PIDController

#: (cle, chapitre, page, objet) -- invariant n.1
CITATIONS = (
    ("ashrae_fundamentals_2021", "7", "p.7.2", "gain d'un procede, retards"),
    ("ashrae_fundamentals_2021", "7", "p.7.3", "regulation adaptative ; PB inverse de Kp"),
    ("ashrae_fundamentals_2021", "7", "p.7.20", "eq. 12, 13, 16 : PB ∝ Gain, Ti et Td independants du gain"),
)

ADAPTATIONS = ("off", "online", "signal")


class Object(PIDController):
    """PID dont les gains suivent le gain du procede (voir l'en-tete)."""

    #: Entrees propres a l'adaptation (contrat IHM). Les entrees du PID
    #: (consigne, mesure, Kp, Ki, Kd, bornes...) sont celles du parent ;
    #: Kp/Ki/Kd saisis deviennent Kp0/Ki0/Kd0, le reglage de reference.
    CONFIGURABLE_INPUTS = (
        "adaptation", "K0", "time_constant_s", "dead_time_s", "memory_s",
        "du_min", "change_threshold", "ratio_min", "ratio_max", "process_gain",
    )

    INTERFACE = {'titre': 'Régulateur PID adaptatif', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'setpoint', 'l': 'Consigne', 'u': '', 'defaut': 0.0}, {'k': 'measurement', 'l': 'Mesure', 'u': '', 'defaut': 0.0}, {'k': 'Kp', 'l': 'Gain proportionnel', 'u': '', 'defaut': 0.02}, {'k': 'Ki', 'l': 'Gain intégral', 'u': '', 'defaut': 0.0}, {'k': 'Kd', 'l': 'Gain dérivé', 'u': '', 'defaut': 0.0}, {'k': 'dt', 'l': 'Pas de temps', 'u': 's', 'defaut': 1.0}, {'k': 'out_min', 'l': 'Sortie minimale', 'u': '', 'defaut': 0.0}, {'k': 'out_max', 'l': 'Sortie maximale', 'u': '', 'defaut': 1.0}, {'k': 'K0', 'l': 'Gain du procédé au réglage de Kp/Ki/Kd', 'u': 'unité mesure / unité sortie', 'defaut': 1.0}, {'k': 'time_constant_s', 'l': 'Constante de temps du procédé', 'u': 's', 'defaut': 60.0}, {'k': 'dead_time_s', 'l': 'Retard pur du procédé', 'u': 's', 'defaut': 0.0}], 'choix': [{'k': 'adaptation', 'l': 'Adaptation', 'options': ['online', 'off'], 'defaut': 'online'}], 'resultats': [{'k': 'output', 'l': 'Sortie (commande)', 'u': ''}, {'k': 'process_gain', 'l': 'Gain du procédé estimé', 'u': ''}, {'k': 'gain_ratio', 'l': 'Rapport K0/K appliqué', 'u': '-'}, {'k': 'adaptation_status', 'l': "État de l'adaptation", 'u': ''}, {'k': 'prediction_error', 'l': 'Erreur de prédiction', 'u': ''}, {'k': 'regime_changes', 'l': 'Changements de régime détectés', 'u': '-'}]}

    def __init__(self):
        super().__init__()
        self.adaptation = "online"
        # Reglage de reference, valide pour le gain de procede K0
        self.Kp0 = self.Kp
        self.Ki0 = self.Ki
        self.Kd0 = self.Kd
        #: gain du procede pour lequel (Kp0, Ki0, Kd0) a ete regle, en unite
        #: de mesure par unite de sortie (ex. K par unite d'ouverture 0..1).
        #: Obligatoire des que l'adaptation est active.
        self.K0 = None
        #: gain du procede courant (estime en ligne, ou recu par signal)
        self.process_gain = None
        # Modele du procede pour l'estimation en ligne (ASHRAE p.7.2 / 7.20)
        self.time_constant_s = None     # TC
        self.dead_time_s = 0.0          # TD
        # Reglages de l'estimateur (pas des valeurs physiques)
        self.memory_s = None            # None : 5.(TC + TD)
        self.du_min = 0.005             # excitation minimale (unite de sortie)
        #: ecart de prediction (unite de mesure, rapporte au regime permanent)
        #: au-dela duquel la memoire est oubliee ; None = jamais
        self.change_threshold = None
        self.change_discount = 0.05     # part de la memoire conservee au changement
        self.ratio_min = 0.1            # bornes de K / K0
        self.ratio_max = 10.0
        # Etat de l'estimateur
        self._u_hist = []               # [(t s, u applique a partir de t)]
        self._prev = None               # (t, y, z) du pas precedent
        self._S = dict.fromkeys(("uu", "u1", "11", "uz", "1z"), 0.0)
        self._clock_s = None
        self._ki_applied = None
        # Sorties
        self.process_offset = None          # decalage c du modele (unite de mesure)
        self.command_excitation = 0.0       # ecart-type pondere de la commande
        self.prediction_error = None        # erreur de prediction du pas (z)
        self.regime_changes = 0
        self.process_gain_estimate = None   # estimation brute (non bornee)
        self.gain_ratio = 1.0               # K0 / K applique aux gains
        self.adaptation_status = "reference"
        self.samples_used = 0

    # ------------------------------------------------------------------
    def reset(self):
        super().reset()
        self._ki_applied = None
        self.reset_estimator()

    def reset_estimator(self):
        self._u_hist = []
        self._prev = None
        self._S = dict.fromkeys(("uu", "u1", "11", "uz", "1z"), 0.0)
        self._clock_s = None
        self.process_offset = None
        self.command_excitation = 0.0
        self.prediction_error = None
        self.regime_changes = 0
        self.samples_used = 0
        self.process_gain_estimate = None
        if self.adaptation == "online":
            self.process_gain = None

    def _u_at(self, t):
        """Commande appliquee a l'instant t (bloqueur d'ordre zero)."""
        u = None
        for tj, uj in self._u_hist:
            if tj <= t + 1e-9:
                u = uj
            else:
                break
        return u

    def _estimate(self, t, y):
        """Un pas de l'estimateur en ligne (voir l'en-tete)."""
        tc = self._safe_float(self.time_constant_s, float("nan"))
        if not (tc > 0.0):
            raise ValueError("PID adaptatif en ligne : la constante de temps du procédé "
                             "(time_constant_s) est obligatoire et > 0.")
        td = max(0.0, self._safe_float(self.dead_time_s, 0.0))
        prev = self._prev
        if prev is None:
            self._prev = (t, y)
            return
        t1, y1 = prev
        dt = t - t1
        if dt <= 0.0:
            return
        self._prev = (t, y)
        a = math.exp(-dt / tc)
        z = y - a * y1
        # commande vue par le procede pendant le pas : moyenne des commandes
        # retardees de TD aux deux bornes du pas (trapezes) -- insensible a la
        # convention d'echantillonnage du procede (debut ou fin de pas)
        ua, ub = self._u_at(t1 - td), self._u_at(t - td)
        if ua is None or ub is None:
            return
        ud = 0.5 * (ua + ub)
        b = 1.0 - a
        memory = self._safe_float(self.memory_s, float("nan"))
        if not (memory > 0.0):
            memory = 5.0 * (tc + td)
        lam = math.exp(-dt / memory)
        # Detection d'un changement de regime : le modele courant predit mal la
        # mesure. L'ancienne memoire est alors oubliee (elle decrit un procede
        # qui n'existe plus) ; desactive par defaut (seuil None).
        self.prediction_error = None
        if self.process_gain_estimate is not None and self.process_offset is not None:
            self.prediction_error = z - b * (self.process_gain_estimate * ud + self.process_offset)
            seuil = self.change_threshold
            if seuil is not None and abs(self.prediction_error) > (1.0 - a) * float(seuil):
                for key in self._S:
                    self._S[key] *= self.change_discount
                self.regime_changes += 1
        # moindres carres ponderes sur z = b.K.ud + b.c (regresseurs b.ud et b)
        S = self._S
        S["uu"] = lam * S["uu"] + b * b * ud * ud
        S["u1"] = lam * S["u1"] + b * b * ud
        S["11"] = lam * S["11"] + b * b
        S["uz"] = lam * S["uz"] + b * ud * z
        S["1z"] = lam * S["1z"] + b * z
        self.samples_used += 1
        if S["11"] <= 0.0:
            return
        # excitation : ecart-type pondere de la commande sur la memoire
        mean = S["u1"] / S["11"]
        var = S["uu"] / S["11"] - mean * mean
        self.command_excitation = math.sqrt(max(0.0, var))
        if self.command_excitation < max(1e-12, self._safe_float(self.du_min, 0.005)):
            return                                   # estimation gelee
        det = S["uu"] * S["11"] - S["u1"] * S["u1"]
        k = (S["uz"] * S["11"] - S["u1"] * S["1z"]) / det
        self.process_offset = (S["uu"] * S["1z"] - S["u1"] * S["uz"]) / det
        self.process_gain_estimate = k
        self.process_gain = k

    def _apply_gain(self):
        """Recalage des gains (loi en K0/K) ; rend le statut."""
        kp0 = self._safe_float(self.Kp0, 0.0)
        ki0 = self._safe_float(self.Ki0, 0.0)
        kd0 = self._safe_float(self.Kd0, 0.0)
        ratio = 1.0
        status = "reference"
        if self.adaptation != "off":
            k0 = self._safe_float(self.K0, float("nan"))
            if not math.isfinite(k0) or k0 == 0.0:
                raise ValueError("PID adaptatif : le gain de référence K0 (gain du procédé "
                                 "pour lequel Kp0/Ki0 ont été réglés) est obligatoire et non nul.")
            k = self.process_gain
            k = None if k is None else self._safe_float(k, float("nan"))
            if k is None or not math.isfinite(k):
                status = "gain inconnu : réglage de référence"
            elif k * k0 <= 0.0:
                status = "gain de signe contraire à K0 : réglage de référence (sens d'action ?)"
            else:
                r = k / k0
                lo = max(1e-12, self._safe_float(self.ratio_min, 0.1))
                hi = max(lo, self._safe_float(self.ratio_max, 10.0))
                if r < lo or r > hi:
                    status = "gain borné (K/K0 = %.3g)" % r
                    r = min(hi, max(lo, r))
                else:
                    status = "adapté"
                ratio = 1.0 / r
        # Ki avec lequel l'integrale a ete accumulee : le dernier APPLIQUE
        # (un appelant peut avoir reecrit Ki entre deux appels)
        ki_old = self._ki_applied
        self.Kp, self.Ki, self.Kd = kp0 * ratio, ki0 * ratio, kd0 * ratio
        # transfert sans a-coup : la contribution Ki.integrale est conservee
        if ki_old is not None and self.Ki != 0.0 and ki_old != 0.0 and self.Ki != ki_old:
            self.integral *= ki_old / self.Ki
        self._ki_applied = self.Ki
        self.gain_ratio = ratio
        self.adaptation_status = status

    # ------------------------------------------------------------------
    def calculate(self):
        if self.adaptation not in ADAPTATIONS:
            raise ValueError("PID adaptatif : adaptation %r inconnue (%s)"
                             % (self.adaptation, ", ".join(ADAPTATIONS)))
        y = self._safe_float(self.measurement, 0.0)
        # Horloge de l'estimateur : celle de l'appelant (Timestamp, secondes ou
        # date) ; sans horloge, un appel = un pas `dt`, comme le PID.
        if self.Timestamp is not None:
            t_now, _ = self._en_secondes(self.Timestamp)
        else:
            t_now = (self._clock_s + max(1e-6, self._safe_float(self.dt, 1.0))
                     if self._clock_s is not None else 0.0)
        self._clock_s = t_now
        if self.adaptation == "online":
            self._estimate(t_now, y)
        self._apply_gain()
        u = super().calculate()
        # la commande u est appliquee a partir de t_now
        if self._u_hist and abs(self._u_hist[-1][0] - t_now) < 1e-9:
            self._u_hist[-1] = (t_now, u)
        else:
            self._u_hist.append((t_now, u))
        # memoire bornee : garder ce qu'il faut pour remonter de TD + 2 pas
        td = max(0.0, self._safe_float(self.dead_time_s, 0.0))
        horizon = t_now - td - 10.0 * max(1e-6, self._safe_float(self.dt, 1.0))
        while len(self._u_hist) > 2 and self._u_hist[1][0] <= horizon:
            self._u_hist.pop(0)

        extra = pd.DataFrame(
            {"PID": [self.process_gain, self.gain_ratio, self.Kp, self.Ki, self.Kd,
                     self.adaptation_status]},
            index=["process_gain", "gain_ratio", "Kp", "Ki", "Kd", "adaptation_status"])
        self.df = pd.concat([self.df, extra])
        return u
