# -*- coding: utf-8 -*-
"""Test de stabilite d'une phase (critere du plan tangent de Gibbs).

Repond a la question qu'un flash ne pose pas : a (T, P, z), le melange se
separe-t-il VRAIMENT en deux phases ? Un calcul de bulle ou de flash lance sur
une phase stable peut converger vers la solution TRIVIALE (vapeur de meme
composition que le liquide) et rendre une pression sans signal. Michelsen
propose de tester la stabilite ; le test fournit en plus la composition de la
phase qui apparait (amorce d'un flash).

PROPRIETES : CoolProp (``AbstractState``, backends cubiques 'PR' / 'SRK' ou
'HEOS') -- regle du depot : ne pas recoder une equation d'etat que CoolProp
fournit. Ce module n'ajoute QUE l'algorithme de stabilite, que CoolProp
n'expose pas.

SOURCE : M. L. Michelsen, *The isothermal flash problem. Part I. Stability*,
Fluid Phase Equilibria 9 (1982) 1-19 (`michelsen_1982_stabilite`) :

* critere (eq. 11) : z est stable si g(y) = Sum y_i (ln y_i + ln phi_i(y) - h_i)
  >= 0 pour toute composition d'essai y, avec h_i = ln z_i + ln phi_i(z) ;
* points stationnaires (eq. 16) en variables Y_i : ln Y_i + ln phi_i(y) - h_i = 0,
  y = Y / Sum Y, par substitution directe (eq. 19) ;
* valeur stationnaire (eq. 17) : g* = 1 - Sum Y. **Instable si Sum Y > 1** ;
* amorces (eq. 28-29, p. 9-10) : K_i = (Pc_i / P) exp(5,42 (1 - Tc_i / T)),
  Y = K z (essai « vapeur ») et Y = z / K (essai « liquide ») ;
* racine (p. 10) : celle de plus faible energie de Gibbs.

ECART MESURE SUR COOLPROP 8.0 (2026-12-01), ecrit plutot que masque :
pres du point critique du melange, ``update(QT_INPUTS, 0, T)`` du backend PR
rend une bulle TRIVIALE (gaz N2/CH4/C2H6/C3H8 a 220 K : 63,5 bar, vapeur de
meme composition que le liquide) -- le test de stabilite la detecte. Les
exemples chiffres de l'article (SRK ; H2S, C4-C6) ne sont pas rejoues.

NON IMPLEMENTE (Michelsen p. 11-15) : troisieme phase, acceleration (GDEM,
BFGS), recherche le long du vecteur propre minimal. Au-dela de `max_iter`,
le test LEVE `StabilityNotConvergedError` plutot que de conclure.

NOM DE LA PHASE (``feed_phase``, corrige le 23/12/2026, VB63)
-------------------------------------------------------------
Deux racines : la plus stable donne le nom (Michelsen p. 10). Racine UNIQUE :
rien dans la recherche des racines ne nomme la phase (avant, toujours « liquid »,
meme pour un gaz a 1 bar). Deux criteres publies tranchent alors SEULEMENT s'ils
s'accordent :

* parametre d'identification de phase (PIP, calcule par CoolProp) de
  Venkatarathnam et Oellrich 2011, compare a sa valeur pour le gaz parfait, 1 ;
* compressibilite isotherme de Poling, Grens et Prausnitz 1981, seuil de
  ``thermo.phase_identification.vapor_score_Poling``.

S'ils se contredisent (fluide dense, voisinage critique), ``feed_phase`` vaut
``None`` : « phase unique, non nommee ». Michelsen et Mollerup 2007, p. 268 : a
haute pression, une identification unique d'apres z seul n'est pas possible. Les
deux articles ne sont PAS detenus : criteres connus par CoolProp et ``thermo``. Le
verdict ``stable`` ne depend pas de ce nom.

VALIDATION (test/ThermodynamicCycles/FlashTank/test_stabilite_michelsen.py)
--------------------------------------------------------------------------
* Michelsen 1982 (`michelsen_1982_stabilite`) : critere et algorithme
  (eq. 11, 16, 17, 19, 28-29) ; ses exemples SRK ne sont pas rejoues ;
* reference numerique = coherence avec CoolProp 8.0 (PR, SRK) : la frontiere
  de stabilite retombe sur la bulle et la rosee ``QT_INPUTS`` a 1e-4
  (CH4/C3H8 250 K ; N2/CH4/C2H6/C3H8 180 K) ; phase d'essai = phase
  naissante a 5e-3 ; bulle triviale de CoolProp pres du critique detectee
  (gaz, 220 K : 63,5 bar annonce, frontiere ~68,2 bar).
"""

from __future__ import annotations

import math

import CoolProp.CoolProp as CP

from ThermodynamicCycles.References import cite

CITATION = cite('michelsen_1982_stabilite', page='4-10')

#: Constante de l'estimation des K a basse pression, Michelsen eq. (28), p. 9.
_C_K_MICHELSEN = 5.42

#: PIP du gaz parfait, frontiere vapeur (<=) / liquide (>) : avec P = R T / V,
#: V [(d2P/dVdT)/(dP/dT) - (d2P/dV2)/(dP/dV)] = -1 + 2 = 1.
_PIP_GAZ_PARFAIT = 1.0


class StabilityNotConvergedError(RuntimeError):
    """La substitution directe n'a pas atteint de point stationnaire.

    Conclure « stable » sans point stationnaire serait affirmer ce qui n'a pas
    ete mesure (invariant 3 du depot)."""


def _kij_par_nom(kij, especes):
    """``{(a, b): k}`` par nom ; a et b sont des noms ou des rangs dans ``especes``."""
    def nom(e):
        if isinstance(e, int) and 0 <= e < len(especes):
            return especes[e]
        if e in especes:
            return e
        raise ValueError("kij : espece inconnue %r ; attendu un nom parmi %s, ou son rang"
                         % (e, ', '.join(especes)))
    return {(nom(a), nom(b)): k for (a, b), k in (kij or {}).items()}


class _Melange:
    """Enveloppe minimale d'un AbstractState CoolProp pour un jeu d'especes."""

    def __init__(self, especes, backend, kij):
        self.especes = list(especes)
        self.AS = CP.AbstractState(backend, '&'.join(self.especes))
        for (a, b), k in _kij_par_nom(kij, self.especes).items():
            # par INDICE : par nom, CoolProp refuse les cubiques (« not defined
            # for AbstractCubic ») et tout kij levait une erreur avant VB63
            self.AS.set_binary_interaction_double(
                self.especes.index(a), self.especes.index(b), 'kij', float(k))
        self.Tc, self.Pc = [], []
        for i in range(len(self.especes)):
            self.Tc.append(self.AS.get_fluid_constant(i, CP.iT_critical))
            self.Pc.append(self.AS.get_fluid_constant(i, CP.iP_critical))

    def ln_phi_phase(self, P, T, x, phase):
        """ln phi_i a la racine imposee ('liquid' ou 'vapor')."""
        cp_phase = CP.iphase_liquid if phase == 'liquid' else CP.iphase_gas
        self.AS.set_mole_fractions(list(x))
        self.AS.specify_phase(cp_phase)
        try:
            self.AS.update(CP.PT_INPUTS, P, T)
            return [math.log(self.AS.fugacity_coefficient(i)) for i in range(len(x))]
        finally:
            self.AS.unspecify_phase()

    def ln_phi(self, P, T, x):
        """ln phi_i a la racine de plus faible energie de Gibbs (Michelsen p. 10)."""
        meilleur = None
        for phase in (CP.iphase_liquid, CP.iphase_gas):
            try:
                self.AS.set_mole_fractions(list(x))
                self.AS.specify_phase(phase)
                self.AS.update(CP.PT_INPUTS, P, T)
                g = self.AS.gibbsmolar()
                lp = [math.log(self.AS.fugacity_coefficient(i))
                      for i in range(len(x))]
            except ValueError:
                continue
            finally:
                self.AS.unspecify_phase()
            nom = 'liquid' if phase == CP.iphase_liquid else 'vapor'
            if meilleur is None or g < meilleur[0]:
                meilleur = (g, lp, nom)
        if meilleur is None:
            raise ValueError("stabilite : CoolProp ne rend aucune racine a "
                             "T = %.3f K, P = %.6g Pa" % (T, P))
        return meilleur[1], meilleur[2]

    def nom_phase(self, P, T, x, nom):
        """``nom`` (celui de ``ln_phi``) s'il est fonde sur deux racines ; a racine
        unique, le nom sur lequel PIP et compressibilite s'accordent, sinon None."""
        etats = []
        for phase in (CP.iphase_liquid, CP.iphase_gas):
            try:
                self.AS.set_mole_fractions(list(x))
                self.AS.specify_phase(phase)
                self.AS.update(CP.PT_INPUTS, P, T)
                etats.append((self.AS.rhomolar(), self.AS.PIP(),
                              self.AS.isothermal_compressibility()))
            except ValueError:
                return nom          # CoolProp refuse une des deux phases : il a tranche
            finally:
                self.AS.unspecify_phase()
        (rho_l, pip, kappa), (rho_v, _, _) = etats
        if abs(rho_l - rho_v) > 1e-6 * rho_l:
            return nom
        from thermo.phase_identification import vapor_score_Poling
        pip_vapeur = pip <= _PIP_GAZ_PARFAIT
        kappa_vapeur = vapor_score_Poling(kappa) > 0.0
        if pip_vapeur != kappa_vapeur:
            return None
        return 'vapor' if pip_vapeur else 'liquid'


def _essai(m, P, T, h, Y0, tol, max_iter):
    """Substitution directe (eq. 19) depuis Y0. Rend (Sum Y, y, iterations)."""
    lnY = [math.log(v) for v in Y0]
    for it in range(1, max_iter + 1):
        S = math.fsum(math.exp(v) for v in lnY)
        y = [math.exp(v) / S for v in lnY]
        lp, _ = m.ln_phi(P, T, y)
        nouveau = [hi - li for hi, li in zip(h, lp)]
        ecart = math.fsum((a - b) ** 2 for a, b in zip(nouveau, lnY))
        lnY = nouveau
        if ecart < tol:
            S = math.fsum(math.exp(v) for v in lnY)
            return S, [math.exp(v) / S for v in lnY], it
    raise StabilityNotConvergedError(
        "stabilite : pas de point stationnaire apres %d substitutions "
        "(region critique ?) a T = %.3f K, P = %.6g Pa" % (max_iter, T, P))


def stability_test(P, T, composition_mole, backend='PR', kij=None, tol=1e-12,
                   max_iter=2000, trivial_tol=1e-6):
    """Teste la stabilite de la phase z a (T [K], P [Pa]).

    ``composition_mole`` : {nom CoolProp : fraction molaire}, p. ex.
    ``{'Methane': 0.5, 'n-Propane': 0.5}``. ``kij`` : {(a, b): k} transmis a
    CoolProp (backends cubiques).

    Rend un dictionnaire : ``stable`` ; ``tm_min`` (plus petite valeur
    stationnaire g* = 1 - Sum Y, negative <=> instable) ; ``trial`` (composition
    de la phase qui apparait, ``None`` si stable) ; ``feed_phase`` ('liquid',
    'vapor', ou ``None`` si la phase unique ne se nomme pas : voir l'en-tete) ;
    ``trials`` (detail des deux essais).
    """
    if P <= 0 or T <= 0:
        raise ValueError("stabilite : T et P doivent etre strictement positives")
    if any(v < 0 for v in composition_mole.values()):
        raise ValueError("stabilite : fraction molaire negative")
    presents = {e: float(v) for e, v in composition_mole.items() if v > 0}
    tot = math.fsum(presents.values())
    if tot <= 0:
        raise ValueError("stabilite : composition vide")
    if len(presents) < 2:
        # Un corps pur ne se separe pas en deux phases de compositions differentes.
        return dict(stable=True, tm_min=0.0, trial=None, feed_phase=None,
                    trials=[], source=CITATION)
    especes = list(presents)
    z = [presents[e] / tot for e in especes]
    # une espece de fraction nulle est ecartee, ses kij aussi
    absents = set(composition_mole) - set(especes)
    m = _Melange(especes, backend, {c: k for c, k in _kij_par_nom(kij, list(composition_mole)).items()
                                    if not absents.intersection(c)})
    lp_z, phase_z = m.ln_phi(P, T, z)
    h = [math.log(zi) + li for zi, li in zip(z, lp_z)]
    K = [pc / P * math.exp(_C_K_MICHELSEN * (1.0 - tc / T))
         for tc, pc in zip(m.Tc, m.Pc)]

    essais = []
    for nom, Y0 in (('vapeur', [k * zi for k, zi in zip(K, z)]),
                    ('liquide', [zi / k for k, zi in zip(K, z)])):
        S, y, it = _essai(m, P, T, h, Y0, tol, max_iter)
        trivial = math.fsum((a - b) ** 2 for a, b in zip(y, z)) < trivial_tol
        essais.append(dict(essai=nom, sum_Y=S, tm=1.0 - S,
                           y=dict(zip(especes, y)), iterations=it,
                           trivial=trivial))

    non_triviaux = [e for e in essais if not e['trivial']]
    tm_min = min((e['tm'] for e in non_triviaux), default=0.0)
    instable = tm_min < -1e-10
    trial = min(non_triviaux, key=lambda e: e['tm'])['y'] if instable else None
    return dict(stable=not instable, tm_min=tm_min, trial=trial,
                feed_phase=m.nom_phase(P, T, z, phase_z), trials=essais, source=CITATION)
