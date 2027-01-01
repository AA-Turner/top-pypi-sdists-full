# -*- coding: utf-8 -*-
"""Generateurs de signaux scalaires en fonction du temps (2026-09-24).

Un seul endroit pour les formules : les noeuds PyqtSimulator « Constante »,
« Sinus », « Rampe », « Échelon » et « Créneau » les appellent avec leur champ
`t`, et la simulation temporelle (consigne variable d'un regulateur PID) avec
le temps simule. Il n'y a pas de valeur physique ici, seulement des formes de
signal.
"""
import math

from ThermodynamicCycles.saisie import lire_nombre


def constant(value):
    return float(value)


def sine(amp, freq_hz, phase_deg, offset, t):
    return float(amp) * math.sin(2.0 * math.pi * float(freq_hz) * float(t)
                                 + math.radians(float(phase_deg))) + float(offset)


def ramp(y0, slope, t):
    return float(y0) + float(slope) * float(t)


def step(before, after, t_step, t):
    return float(after) if float(t) >= float(t_step) else float(before)


def square(high, low, period, duty, t):
    period = float(period)
    if period <= 0:
        raise ValueError("Créneau : la période doit être strictement positive")
    duty = min(max(float(duty), 0.0), 1.0)
    phase = (float(t) % period) / period
    return float(high) if phase < duty else float(low)


def _num(params, key, default):
    return lire_nombre(params.get(key, default), default, key)


#: op_code du noeud PyqtSimulator -> signal(parametres du noeud, t)
BY_OPCODE = {
    830: lambda p, t: constant(_num(p, "value", 1.0)),
    840: lambda p, t: sine(_num(p, "amp", 1.0), _num(p, "freq", 1.0),
                           _num(p, "phase", 0.0), _num(p, "offset", 0.0), t),
    850: lambda p, t: ramp(_num(p, "y0", 0.0), _num(p, "slope", 1.0), t),
    860: lambda p, t: step(_num(p, "before", 0.0), _num(p, "after", 1.0),
                           _num(p, "tstep", 1.0), t),
    870: lambda p, t: square(_num(p, "high", 1.0), _num(p, "low", 0.0),
                             _num(p, "period", 1.0), _num(p, "duty", 0.5), t),
}
