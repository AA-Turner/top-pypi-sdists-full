# -*- coding: utf-8 -*-
"""Detendeur spiro (scroll) semi-empirique de Lemort, pour cycles de Rankine
organiques (ORC) : debit, puissance a l'arbre et temperature d'echappement.

    Inlet (alimentation) --> |DETENDEUR SPIRO| --> Outlet (echappement a P_out)

SOURCE : V. Lemort, S. Quoilin, C. Cuevas, J. Lebrun, *Testing and modeling a
scroll expander integrated into an Organic Rankine Cycle*, Appl. Therm. Eng.
29 (2009) 3094-3102 (`lemort_2009`), section 3 p. 3097-3100 :

* perte de charge d'alimentation : tuyere isentropique de section A_su (eq. 4) ;
* refroidissement su1 -> su2 vers une enveloppe fictive t_w (eq. 5), AU variant
  en (M/M_n)^0,8 (eq. 6) ; idem a l'echappement ;
* fuite interne : tuyere A_leak, col a max(P_ex, P_crit), P_crit en gaz
  parfait (eq. 7-9) ;
* debit transvase : M = N V_s,exp / v_su2 + M_leak (eq. 10) ;
* detente isentropique jusqu'a la pression adaptee (v_ad = r_v,in v_su2), puis
  a volume constant jusqu'a P_ex : W_in = M_in [(h_su2 - h_ad) + v_ad (P_ad - P_ex)]
  (eq. 17 ; sous- et sur-detente) ;
* pertes mecaniques : couple constant, W_sh = W_in - 2 pi N T_loss (eq. 18) ;
* bilan de l'enveloppe : W_loss - Q_ex + Q_su - AU_amb (t_w - t_amb) = 0 (eq. 19-20).

Inconnues : debit M et temperature d'enveloppe t_w (``fsolve`` ; statut et
residu MESURES). Proprietes : ``ThermoPropsSI`` (CoolProp). Parametres sans
defaut ; ceux identifies par l'article (Table 3 p. 3100, R-123) sont dans
``PARAMETRES_LEMORT_2009``. La temperature ambiante n'est pas publiee : elle
reste une donnee de l'utilisateur.

VALIDATION (test/ThermodynamicCycles/Turbine/test_detendeur_spiro_lemort.py, 2026-12-02)
--------------------------------------------------------------------------------------
Fig. 11 p. 3101 (P_su 10,03 bar, T_su 142 C, 2 296 tr/min, rapport de
pression 3 a 10, parametres de la Table 3) :
* modele complet : epsilon_s = 0,562 / 0,654 / 0,672 / 0,660 / 0,626 aux
  rapports 3 / 4 / 5 / 7 / 10, pour 0,57 / 0,66 / 0,67 / 0,66 / 0,625 lus sur
  la courbe « + leakage » (tolerance 0,01, lecture de figure), t_amb 15 a 25 C
  (sensibilite a t_amb : 8e-4 pour 10 K) ;
* pertes de sous/sur-detente seules (A_su, A_leak, AU, T_loss nuls ou infinis) :
  epsilon_s = 1 au rapport interne P_su/P_ad, comme la courbe du haut ;
* au point mesure (rapport 4,99) : epsilon_s dans la plage 0,424-0,680 de la
  Table 2 et debit, puissance, T_ex dans les plages de la Table 2.
Les 39 points d'essai ne sont publies qu'en figures (Fig. 8-10) : les ecarts
de 2 % / 5 % / 3 K de l'article ne sont pas rejoues point par point.
"""
from __future__ import annotations

import math

from scipy.optimize import brentq, fsolve

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Mixer.Mixer import mixing_enthalpy
from ThermodynamicCycles.References import cite

CITATION = cite('lemort_2009', page='3097-3101', note='eq. 4-20, Table 3, Fig. 11')

#: Table 3 p. 3100 (detendeur spiro ouvert sans huile, R-123), unites SI.
PARAMETRES_LEMORT_2009 = dict(AU_amb=6.4, AU_su_n=21.2, AU_ex_n=34.2, M_n=0.12,
                              A_leak=4.6e-6, r_v_in=4.05, Vs_exp=36.54e-6,
                              A_su=27.43e-6, T_loss=0.47)


class ScrollExpanderError(ValueError):
    """Specification incomplete ou calcul non converge."""


def _tuyere(f, P0, h0, s0, P_col):
    """Debit surfacique d'une tuyere isentropique (kg/s/m2) au col P_col."""
    h = ThermoPropsSI('H', 'P', P_col, 'S', s0, f)
    rho = ThermoPropsSI('D', 'P', P_col, 'S', s0, f)
    return rho * math.sqrt(max(2.0 * (h0 - h), 0.0))


class Object:
    PARAMS = ('P_out', 'N', 'T_amb', 'AU_amb', 'AU_su_n', 'AU_ex_n', 'M_n',
              'A_leak', 'r_v_in', 'Vs_exp', 'A_su', 'T_loss')

    INTERFACE = {'exemple_entrees': [{'fluide': 'R123', 'debit_kg_s': 0.1, 't_c': 140, 'p_bar': 10}], 'titre': 'Détendeur scroll (Lemort)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'P_out', 'l': 'Pression d’échappement', 'u': 'Pa', 'defaut': 201000.0}, {'k': 'N', 'l': 'Vitesse de rotation', 'u': 'tr/s', 'defaut': 38.27}, {'k': 'T_amb', 'l': 'Température ambiante', 'u': 'K', 'defaut': 293.15}, {'k': 'AU_amb', 'l': 'Conductance vers l’ambiance', 'u': 'W/K', 'defaut': 6.4}, {'k': 'AU_su_n', 'l': 'Conductance nominale à l’admission', 'u': 'W/K', 'defaut': 21.2}, {'k': 'AU_ex_n', 'l': 'Conductance nominale à l’échappement', 'u': 'W/K', 'defaut': 34.2}, {'k': 'M_n', 'l': 'Débit nominal', 'u': 'kg/s', 'defaut': 0.12}, {'k': 'A_leak', 'l': 'Section de fuite', 'u': 'm²', 'defaut': 4.6e-06}, {'k': 'r_v_in', 'l': 'Rapport volumétrique interne', 'u': '', 'defaut': 4.05}, {'k': 'Vs_exp', 'l': 'Volume balayé', 'u': 'm³', 'defaut': 3.654e-05}, {'k': 'A_su', 'l': 'Section d’admission', 'u': 'm²', 'defaut': 2.743e-05}, {'k': 'T_loss', 'l': 'Couple de pertes mécaniques', 'u': 'N·m', 'defaut': 0.47}], 'choix': [], 'resultats': [{'k': 'M', 'l': 'Débit massique', 'u': 'kg/s'}, {'k': 'M_leak', 'l': 'Débit de fuite', 'u': 'kg/s'}, {'k': 'W_sh', 'l': 'Puissance à l’arbre', 'u': 'W'}, {'k': 'T_out', 'l': 'Température d’échappement', 'u': 'K'}, {'k': 'Q_amb', 'l': 'Chaleur cédée à l’ambiance', 'u': 'W'}, {'k': 'epsilon_s', 'l': 'Rendement isentropique', 'u': ''}, {'k': 'filling_factor', 'l': 'Facteur de remplissage', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        for k in self.PARAMS:
            setattr(self, k, None)          # P_out Pa, N tr/s, T_amb K, A m2, Vs m3
        self.M = self.M_leak = self.W_sh = self.W_in = self.W_loss = None
        self.T_wall = self.Q_amb = self.P_su1 = self.P_ad = self.T_out = None
        self.epsilon_s = self.filling_factor = None
        self.status = 'unknown'
        self.residual = None

    def set_parameters(self, **params):
        for k, v in params.items():
            if k not in self.PARAMS:
                raise ScrollExpanderError("parametre inconnu %r" % k)
            setattr(self, k, v)
        return self

    def _psu1(self, M):
        f, P, h = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        if self.A_su is None or math.isinf(self.A_su):
            return P
        s = ThermoPropsSI('S', 'P', P, 'H', h, f)
        g = M / self.A_su
        lo = 0.3 * P
        if _tuyere(f, P, h, s, lo) < g:
            raise ScrollExpanderError("debit superieur au debit critique de la tuyere d'alimentation")
        return brentq(lambda p: _tuyere(f, P, h, s, p) - g, lo, P * (1 - 1e-12), xtol=1e-6)

    def _etats(self, M, Tw):
        f, h_su = self.Inlet.fluid, self.Inlet.h
        P1 = self._psu1(M)
        T1 = ThermoPropsSI('T', 'P', P1, 'H', h_su, f)
        cp1 = ThermoPropsSI('C', 'P', P1, 'H', h_su, f)
        AU_su = self.AU_su_n * (M / self.M_n) ** 0.8
        T2 = T1 - (1.0 - math.exp(-AU_su / (M * cp1))) * (T1 - Tw)
        h2 = ThermoPropsSI('H', 'P', P1, 'T', T2, f)
        s2 = ThermoPropsSI('S', 'P', P1, 'T', T2, f)
        rho2 = ThermoPropsSI('D', 'P', P1, 'T', T2, f)
        v2 = 1.0 / rho2
        M_in = self.N * self.Vs_exp / v2
        # detente adaptee : v_ad = r_v v_su2, s = s_su2
        rho_ad = rho2 / self.r_v_in
        h_ad = ThermoPropsSI('H', 'D', rho_ad, 'S', s2, f)
        P_ad = ThermoPropsSI('P', 'D', rho_ad, 'S', s2, f)
        Pex = self.P_out
        W_in = M_in * ((h2 - h_ad) + (P_ad - Pex) / rho_ad)
        h_ex2 = h2 - W_in / M_in
        # fuite (eq. 7-9)
        if self.A_leak:
            gam = cp1 / ThermoPropsSI('O', 'P', P1, 'T', T2, f)
            P_crit = P1 * (2.0 / (gam + 1.0)) ** (gam / (gam - 1.0))
            M_leak = self.A_leak * _tuyere(f, P1, h2, s2, max(Pex, P_crit))
        else:
            M_leak = 0.0
        h_ex1 = mixing_enthalpy((M_in, M_leak), (h_ex2, h2))
        T_ex1 = ThermoPropsSI('T', 'P', Pex, 'H', h_ex1, f)
        cpe = ThermoPropsSI('C', 'P', Pex, 'H', h_ex1, f)
        AU_ex = self.AU_ex_n * (M / self.M_n) ** 0.8
        T_ex = T_ex1 + (1.0 - math.exp(-AU_ex / (M * cpe))) * (Tw - T_ex1)
        h_ex = ThermoPropsSI('H', 'P', Pex, 'T', T_ex, f)
        W_loss = 2.0 * math.pi * self.N * self.T_loss
        Q_su, Q_ex = M * (h_su - h2), M * (h_ex - h_ex1)
        Q_amb = self.AU_amb * (Tw - self.T_amb)
        echelle = max(abs(W_in), 1.0)
        return dict(res=[(M_in + M_leak - M) / M, (W_loss - Q_ex + Q_su - Q_amb) / echelle],
                    M_in=M_in, M_leak=M_leak, W_in=W_in, W_loss=W_loss, Q_amb=Q_amb,
                    P1=P1, P_ad=P_ad, h_ex=h_ex, T_ex=T_ex, v2=v2)

    def calculate(self, tol=1e-10):
        manquants = [k for k in self.PARAMS if getattr(self, k) is None]
        if manquants:
            raise ScrollExpanderError("Lemort : a specifier : %s" % ", ".join(manquants))
        if None in (self.Inlet.P, self.Inlet.h, self.Inlet.fluid):
            raise ScrollExpanderError("Lemort : etat d'alimentation requis")
        if self.P_out >= self.Inlet.P:
            raise ScrollExpanderError("P_out doit etre inferieure a la pression d'alimentation")
        f, P, h = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        T_su = ThermoPropsSI('T', 'P', P, 'H', h, f)
        rho = ThermoPropsSI('D', 'P', P, 'H', h, f)
        x0 = [self.N * self.Vs_exp * rho, 0.5 * (T_su + self.T_amb)]
        x, info, ier, msg = fsolve(lambda v: self._etats(v[0], v[1])['res'], x0,
                                   full_output=True, xtol=tol)
        e = self._etats(x[0], x[1])
        self.residual = max(abs(r) for r in e['res'])
        # critere = residu MESURE des deux equations (fsolve peut signaler un
        # progres lent alors que le residu est deja a 1e-15)
        self.status = 'converged' if self.residual < 1e-6 else 'not_converged'
        if self.status != 'converged':
            raise ScrollExpanderError("Lemort : pas de convergence (%s ; residu %.2e)"
                                      % (msg, self.residual))
        self.M, self.T_wall = float(x[0]), float(x[1])
        self.M_leak, self.W_in, self.W_loss = e['M_leak'], e['W_in'], e['W_loss']
        self.W_sh = self.W_in - self.W_loss
        self.Q_amb, self.P_su1, self.P_ad, self.T_out = e['Q_amb'], e['P1'], e['P_ad'], e['T_ex']
        s_su = ThermoPropsSI('S', 'P', P, 'H', h, f)
        h_ex_s = ThermoPropsSI('H', 'P', self.P_out, 'S', s_su, f)
        self.epsilon_s = self.W_sh / (self.M * (h - h_ex_s))                 # eq. 1
        self.filling_factor = self.M / (rho * self.N * self.Vs_exp)          # eq. 3
        self.Inlet.F = self.M
        self.Outlet.fluid, self.Outlet.F = f, self.M
        self.Outlet.P, self.Outlet.h = self.P_out, e['h_ex']
        return self
