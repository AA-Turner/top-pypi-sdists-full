# -*- coding: utf-8 -*-
"""Colonne a distiller a etages d'equilibre, liquide a COEFFICIENTS D'ACTIVITE
(gamma-phi, vapeur ideale) : equivalent du bloc RadFrac d'Aspen Plus avec la
methode de proprietes NRTL.

POURQUOI UN MODULE NOUVEAU
--------------------------
`DistillationColumn` (Deethanizer.py) est ecrite pour Peng-Robinson et pour
des hydrocarbures : condenseur PARTIEL, mise a jour des temperatures par la
methode Kb a constante 5,42, alimentations flashees a l'avance. Elle ne sait
pas traiter un liquide non ideal (eau, alcools, solvants polaires) : les
azeotropes et la distillation extractive en sont hors de portee. Ce module ne
la remplace pas ; il couvre ce qu'elle ne couvre pas, sans toucher a son code.

METHODE
-------
Newton-Raphson simultane sur les equations MESH ecrites en DEBITS PARTIELS
(methode de Naphtali & Sandholm, 1971) : Seader, Henley & Roper, *Separation
Process Principles*, 3e ed., Wiley 2011, §10.4 p. 393-398, eq. (10-54) a
(10-68). Variables par etage : debits liquides l_ij, debits vapeur v_ij,
temperature T_j. Equations par etage : bilan matiere par constituant,
equilibre v_ij = K_ij V_j l_ij / L_j, bilan enthalpique. Condenseur TOTAL
(etage 1) : pas de vapeur, temperature de bulle, et son bilan enthalpique est
remplace par la specification L_reflux + D (la puissance du condenseur en
sort ensuite). Le debit de distillat D est la seconde specification ; la
puissance du rebouilleur sort du bilan global. Newton amorti sur les
LOGARITHMES des debits partiels, jacobien par differences finies en trois
passes d'etages (un etage ne depend que de ses voisins), apres
une initialisation par la methode du point de bulle a debits molaires
constants (Seader §10.3, matrice tridiagonale de l'eq. 10-7).

THERMODYNAMIQUE (deleguee, invariant n.6)
-----------------------------------------
* K_i = gamma_i(T, x) P_i^sat(T) / P (vapeur ideale, sans correction de
  Poynting) ; gamma par `thermo.NRTL`, parametres au format Aspen
  (AIJ, AJI, BIJ, BJI, CIJ), comme `Separation.ThreePhaseFlash`.
* P_i^sat : equation d'Antoine etendue d'Aspen (PLXANT), coefficients
  FOURNIS par l'utilisateur (aucun defaut) :
      ln P = C1 + C2/(T + C3) + C4 T + C5 ln T + C6 T^C7
  T en K ; P dans l'unite des coefficients (`psat_unit_Pa` la convertit).
* Enthalpies : vapeur = sum y_i H_i^gp(T) (gaz parfait, Cp de
  `thermo.HeatCapacityGas`, reference 298,15 K) ; liquide = sum x_i
  (H_i^gp(T) - DeltaH_vap,i(T)) + H^E(T, x), DeltaH_vap par
  `thermo.EnthalpyVaporization`, H^E par le meme modele NRTL. C'est la
  construction de l'enthalpie liquide d'un modele gamma-phi ; les
  correlations de Cp et de DeltaH_vap ne sont PAS celles de la banque
  d'Aspen : l'ecart qui en resulte sur les puissances est mesure dans les
  tests, pas masque.

CE QUI EST REFUSE (invariant n.2)
---------------------------------
* une alimentation vapeur ou diphasique (T au-dessus de sa bulle) : son
  partage n'est pas code -> `NotImplementedError` ;
* un couple de constituants sans parametres NRTL -> `ValueError` ;
* des specifications incoherentes (D >= alimentation, reflux <= 0).

STATUT (invariant n.3)
----------------------
`residual` = plus grand residu normalise des equations MESH, MESURE apres
resolution ; `status` = 'converged' s'il est sous `tol`, 'not_converged'
sinon.

VALIDATION
----------
`test/Distillation/test_luyben_extractive_ipa_dmso.py` : Luyben & Chien 2010
(*Design and Control of Distillation Systems for Separating Azeotropes*,
Wiley-AIChE), ch. 10, Tables 10.1-10.2 p. 302, Fig. 10.14-10.15 p. 312.
Colonne C2 : Q_C -0,36 %, Q_R +4,7 %, IPA en tete +0,7 % ; colonne C1 :
eau 8,60e-7 pour 8,29e-7 en tete, Q_C +1,4 %.

CONVERGENCE (mesure 2026-12-23, `test/Distillation/test_activity_column_newton.py`)
Newton direct ; s'il echoue, distillat puis reflux croissants ; en dernier
recours, l'ancienne methode (Powell, `solve(method='powell')`), qui bloquait
quand un constituant disparait d'un produit.
  * C2 de Luyben : 48 s -> 5 s ; converge de 101 325 a 125 000 Pa au
    rebouilleur, la ou Powell echouait a 117 660 et 117 000 Pa. Memes valeurs.
  * isopropanol-eau, 20 a 40 etages, pied presque pur : converge en 7 a 20 s ;
    Powell rendait 'not_converged' et un pied faux (1e-12 au lieu de 4,2 %).
"""

from __future__ import annotations

import numpy as np

from ThermodynamicCycles.References import registry as _refs

_REF_METHODE = _refs.cite(
    'seader_2011', chapter='10', section='10.4 Newton-Raphson (NR) Method',
    page='393-398',
    note="Naphtali-Sandholm : equations MESH en debits partiels, eq. 10-54 a 10-68")

P_ATM = 101325.0
H_REF_T = 298.15


class ActivityCoefficientColumn:
    """Colonne a etages d'equilibre gamma-phi, condenseur total.

    Numerotation d'Aspen RadFrac : l'etage 1 est le condenseur, l'etage
    `n_stages` le rebouilleur.

    Parametres
    ----------
    species : identifiants `thermo` (nom ou CAS), dans l'ordre des donnees.
    n_stages : nombre total d'etages, condenseur et rebouilleur compris.
    nrtl : {(i, j): (a_ij, a_ji, b_ij, b_ji, c_ij)} par couple (noms de
        `species`) ; tous les couples sont obligatoires.
    antoine : {espece: (C1, C2, C3, C4, C5, C6, C7)} (equation PLXANT, T en K).
    psat_unit_Pa : facteur de conversion de l'unite de pression des
        coefficients vers Pa (101325 pour l'atm).
    pressure : pression uniforme (Pa), ou couple (P_condenseur, P_rebouilleur)
        pour un profil lineaire, ou une valeur par etage.
    """

    def __init__(self, species, n_stages, nrtl, antoine, pressure,
                 psat_unit_Pa=P_ATM):
        self.species = list(species)
        self.nc = len(self.species)
        if self.nc < 2:
            raise ValueError("Colonne : au moins deux constituants.")
        self.N = int(n_stages)
        if self.N < 3:
            raise ValueError("Colonne : au moins 3 etages (condenseur, un "
                             "plateau, rebouilleur).")
        # matrices NRTL (tau = a + b/T, alpha) ; noms internes : `self.B` est
        # le debit de pied publie par solve()
        self._tau_a, self._tau_b, self._alpha = self._matrices(nrtl)
        manquants = [s for s in self.species if s not in antoine]
        if manquants:
            raise ValueError("Coefficients d'Antoine manquants pour %s."
                             % manquants)
        self.antoine = np.array([antoine[s] for s in self.species], dtype=float)
        self.psat_unit_Pa = float(psat_unit_Pa)
        self.P = self._profil_pression(pressure)

        from thermo import ChemicalConstantsPackage
        const, cor = ChemicalConstantsPackage.from_IDs(self.species)
        self.MW = np.array(const.MWs) / 1000.0
        self._cp_gaz = cor.HeatCapacityGases
        self._hvap = cor.EnthalpyVaporizations

        self._h_purs, self._hv_purs = {}, {}

        self.feeds = []
        self.distillate = None
        self.reflux = None
        self.residual = None
        self.status = 'unknown'
        self.converged = False
        self.T = self.l = self.v = None
        self.QC = self.QR = None

    # ------------------------------------------------------------------
    def _matrices(self, nrtl):
        idx = {s: k for k, s in enumerate(self.species)}
        n = self.nc
        A, B, C = (np.zeros((n, n)) for _ in range(3))
        vus = set()
        for (i, j), valeurs in nrtl.items():
            if i not in idx or j not in idx:
                raise ValueError("Couple NRTL (%s, %s) : constituant absent de "
                                 "species %s" % (i, j, self.species))
            a_ij, a_ji, b_ij, b_ji, c_ij = (float(v) for v in valeurs)
            p, q = idx[i], idx[j]
            A[p, q], A[q, p], B[p, q], B[q, p] = a_ij, a_ji, b_ij, b_ji
            C[p, q] = C[q, p] = c_ij
            vus.add(frozenset((p, q)))
        manquants = [(self.species[p], self.species[q])
                     for p in range(n) for q in range(p + 1, n)
                     if frozenset((p, q)) not in vus]
        if manquants:
            raise ValueError("Parametres NRTL manquants pour %s : les fournir "
                             "ou declarer le couple ideal avec des zeros."
                             % manquants)
        return A, B, C

    def _profil_pression(self, pressure):
        p = np.atleast_1d(np.asarray(pressure, dtype=float)).ravel()
        if p.size == 1:
            prof = np.full(self.N, p[0])
        elif p.size == 2:
            prof = np.linspace(p[0], p[1], self.N)
        elif p.size == self.N:
            prof = p.copy()
        else:
            raise ValueError("pressure : 1, 2 ou %d valeurs attendues, recu %d"
                             % (self.N, p.size))
        if np.any(prof <= 0):
            raise ValueError("pressure : pression nulle ou negative")
        return prof

    # ------------------------------------------------------------------
    # Thermodynamique
    # ------------------------------------------------------------------
    def psat(self, T):
        """Pressions de vapeur (Pa) des constituants a T (K), equation PLXANT."""
        c = self.antoine
        lnp = (c[:, 0] + c[:, 1] / (T + c[:, 2]) + c[:, 3] * T
               + c[:, 4] * np.log(T) + c[:, 5] * T ** c[:, 6])
        return np.exp(lnp) * self.psat_unit_Pa

    def _nrtl(self, T, x):
        from thermo import NRTL
        return NRTL(T=T, xs=list(x), tau_as=self._tau_a.tolist(),
                    tau_bs=self._tau_b.tolist(), alpha_cs=self._alpha.tolist())

    def gammas(self, T, x):
        return np.array(self._nrtl(T, x).gammas())

    def K(self, T, x, P):
        return self.gammas(T, x) * self.psat(T) / P

    def _h_gaz_purs(self, T):
        # memes temperatures redemandees sans cesse par le jacobien
        h = self._h_purs.get(T)
        if h is None:
            if len(self._h_purs) > 2000:
                self._h_purs.clear()
            h = self._h_purs[T] = np.array(
                [cp.T_dependent_property_integral(H_REF_T, T)
                 for cp in self._cp_gaz])
        return h

    def _dh_vap_purs(self, T):
        # thermo rend None au-dela du point critique : None -> nan, puis refus
        h = self._hv_purs.get(T)
        if h is None:
            if len(self._hv_purs) > 2000:
                self._hv_purs.clear()
            h = self._hv_purs[T] = np.array(
                [np.nan if v is None else v
                 for v in (f(T) for f in self._hvap)], dtype=float)
        return h

    def h_vapor(self, T, y):
        """Enthalpie molaire de la vapeur (J/mol), gaz parfait."""
        return float(np.dot(y, self._h_gaz_purs(T)))

    def h_liquid(self, T, x, modele=None):
        """Enthalpie molaire du liquide (J/mol) : gaz parfait - DeltaHvap + HE.

        `modele` : objet NRTL deja construit a (T, x), pour ne pas le refaire.
        """
        hv = self._dh_vap_purs(T)
        if np.any(~np.isfinite(hv)):
            raise ValueError("Enthalpie de vaporisation indisponible a %.2f K "
                             "(au-dela du point critique ?)" % T)
        ge = modele if modele is not None else self._nrtl(T, x)
        return float(np.dot(x, self._h_gaz_purs(T) - hv) + ge.HE())

    def bubble_T(self, x, P, T0=350.0):
        """Temperature de bulle (K) du liquide x a P (Pa)."""
        from scipy.optimize import brentq
        x = np.asarray(x, dtype=float)
        x = x / x.sum()

        def f(T):
            return np.log(np.dot(self.K(T, x, P), x))
        lo, hi = 150.0, 700.0
        # ln P^sat est monotone en T ; ln(sum K x) aussi a composition fixee
        return brentq(f, lo, hi, xtol=1e-10)

    # ------------------------------------------------------------------
    # Donnees
    # ------------------------------------------------------------------
    def add_feed(self, stage, F, z, T=None):
        """Alimentation LIQUIDE a l'etage `stage` (numerotation RadFrac).

        F en mol/s, z fractions molaires ; T en K, ou None pour un liquide a
        sa temperature de bulle sous la pression de l'etage. Une alimentation
        au-dessus de sa bulle (diphasique ou vapeur) est refusee.
        """
        stage = int(stage)
        if not 2 <= stage <= self.N:
            raise ValueError("Alimentation : etage %d hors de 2..%d"
                             % (stage, self.N))
        z = np.asarray(z, dtype=float)
        if z.shape != (self.nc,) or F <= 0:
            raise ValueError("Alimentation : %d fractions et un debit > 0 "
                             "attendus" % self.nc)
        z = z / z.sum()
        Tb = self.bubble_T(z, self.P[stage - 1])
        if T is None:
            T = Tb
        elif T > Tb + 1e-6:
            raise NotImplementedError(
                "Alimentation a %.2f K au-dessus de sa bulle (%.2f K) : le "
                "partage d'une alimentation diphasique ou vapeur n'est pas "
                "code dans cette colonne." % (T, Tb))
        self.feeds.append({'stage': stage, 'F': float(F), 'z': z,
                           'T': float(T), 'h': self.h_liquid(T, z)})

    def set_specs(self, distillate, reflux):
        """Debit de distillat D et debit de reflux L (mol/s)."""
        F = sum(f['F'] for f in self.feeds)
        if not self.feeds:
            raise ValueError("Specifications : ajouter les alimentations d'abord")
        if not 0 < distillate < F:
            raise ValueError("Distillat %.6g mol/s hors de ]0, F = %.6g["
                             % (distillate, F))
        if reflux <= 0:
            raise ValueError("Reflux nul ou negatif")
        self.distillate = float(distillate)
        self.reflux = float(reflux)

    # ------------------------------------------------------------------
    # Resolution
    # ------------------------------------------------------------------
    def _f_par_etage(self):
        f = np.zeros((self.N, self.nc))
        hf = np.zeros(self.N)
        for a in self.feeds:
            f[a['stage'] - 1] += a['F'] * a['z']
            hf[a['stage'] - 1] += a['F'] * a['h']
        return f, hf

    def _initialiser(self, n_iter=30):
        """Methode du point de bulle a debits molaires constants."""
        N, nc = self.N, self.nc
        f, _ = self._f_par_etage()
        F = f.sum()
        D, LR = self.distillate, self.reflux
        r = LR / (LR + D)
        # debits CMO : liquides et vapeurs, toutes alimentations liquides
        L = np.zeros(N)
        V = np.zeros(N)
        L[0] = LR + D
        cumul = 0.0
        for j in range(1, N):
            cumul += f[j].sum()
            L[j] = LR + cumul
            V[j] = LR + D
        L[N - 1] = F - D
        z = f.sum(axis=0) / F
        T = np.full(N, self.bubble_T(z, self.P[N // 2]))
        X = np.tile(z, (N, 1))
        for _ in range(n_iter):
            Kmat = np.array([self.K(T[j], X[j], self.P[j]) for j in range(N)])
            l = np.zeros((N, nc))
            for i in range(nc):
                M = np.zeros((N, N))
                b = f[:, i].copy()
                S = Kmat[:, i] * V / np.maximum(L, 1e-30)
                M[0, 0] = 1.0
                M[0, 1] = -S[1]
                for j in range(1, N):
                    M[j, j] = 1.0 + S[j]
                    M[j, j - 1] = -(r if j == 1 else 1.0)
                    if j + 1 < N:
                        M[j, j + 1] = -S[j + 1]
                l[:, i] = np.linalg.solve(M, b)
            l = np.maximum(l, 1e-300)
            X = l / l.sum(axis=1, keepdims=True)
            T = np.array([self.bubble_T(X[j], self.P[j], T[j])
                          for j in range(N)])
        Kmat = np.array([self.K(T[j], X[j], self.P[j]) for j in range(N)])
        v = Kmat * X * V[:, None]
        v[0] = 0.0
        l = X * L[:, None]
        return l, v, T

    def _residus(self, l, v, T):
        N, nc = self.N, self.nc
        f, hf = self._f_par_etage()
        Fs = f.sum()
        D, LR = self.distillate, self.reflux
        r = LR / (LR + D)
        lp = np.maximum(l, 1e-300)
        Lt = l.sum(axis=1)
        Vt = v.sum(axis=1)
        X = lp / lp.sum(axis=1, keepdims=True)
        Y = np.maximum(v, 1e-300)
        Y = Y / Y.sum(axis=1, keepdims=True)
        modeles = [self._nrtl(T[j], X[j]) for j in range(N)]
        hL = np.array([self.h_liquid(T[j], X[j], modeles[j]) for j in range(N)])
        Kall = [np.array(modeles[j].gammas()) * self.psat(T[j]) / self.P[j]
                for j in range(N)]
        hV = np.zeros(N)
        for j in range(1, N):
            hV[j] = self.h_vapor(T[j], Y[j])
        R = []
        # condenseur total
        R.append((l[0] - v[1]) / Fs)
        R.append([np.log(np.dot(Kall[0], X[0]))])
        R.append([(Lt[0] - (LR + D)) / Fs])
        for j in range(1, N):
            lin = r * l[0] if j == 1 else l[j - 1]
            hin = r * Lt[0] * hL[0] if j == 1 else Lt[j - 1] * hL[j - 1]
            vin = v[j + 1] if j + 1 < N else np.zeros(nc)
            Hin = Vt[j + 1] * hV[j + 1] if j + 1 < N else 0.0
            R.append((l[j] + v[j] - lin - vin - f[j]) / Fs)
            Kj = Kall[j]
            R.append((v[j] - Kj * X[j] * Vt[j]) / Fs)
            if j < N - 1:
                R.append([(Lt[j] * hL[j] + Vt[j] * hV[j] - hin - Hin - hf[j])
                          / (Fs * 1e4)])
        return np.concatenate([np.atleast_1d(np.asarray(x, dtype=float))
                               for x in R]), hL, hV

    # Inconnues : debits par constituant rapportes au debit d'alimentation et
    # T/100 ; en mode `log`, LOGARITHME de ces debits. Le calcul brut (Powell)
    # amorce ; la finition en logarithmes garde les traces (DMSO en tete, eau
    # en pied, 1e-7 et moins) positives par construction. En debits bruts seuls,
    # Powell les poussait sous zero, la borne a 1e-300 du residu creait un
    # plancher (2e-5 a P_B = 117 000 Pa) et la colonne ne convergeait que pour
    # quelques pressions de pied (mesure 2026-12-12).
    _PLANCHER = 1e-30

    def _empaqueter(self, l, v, T, log=False):
        Fs = sum(a['F'] for a in self.feeds)
        if log:
            g = lambda x: np.log(np.maximum(x / Fs, self._PLANCHER))
        else:
            g = lambda x: x / Fs
        return np.concatenate([g(l[0]), [T[0] / 100.0]] +
                              [np.concatenate([g(l[j]), g(v[j]),
                                               [T[j] / 100.0]])
                               for j in range(1, self.N)])

    def _depaqueter(self, u, log=False):
        N, nc = self.N, self.nc
        Fs = sum(a['F'] for a in self.feeds)
        u = np.array(u, dtype=float)
        if log:
            # bornes : un point d'essai hors domaine ne doit pas deborder (exp)
            borne = np.log(self._PLANCHER)
            u = np.where(np.isfinite(u), u, borne)
            g = lambda x: np.exp(np.clip(x, borne, 5.0)) * Fs
        else:
            g = lambda x: x * Fs
        l = np.zeros((N, nc))
        v = np.zeros((N, nc))
        T = np.zeros(N)
        l[0] = g(u[:nc])
        T[0] = u[nc] * 100.0
        k = nc + 1
        for j in range(1, N):
            l[j] = g(u[k:k + nc])
            v[j] = g(u[k + nc:k + 2 * nc])
            T[j] = u[k + 2 * nc] * 100.0
            k += 2 * nc + 1
        return l, v, T

    # ------------------------------------------------------------------
    # Newton par blocs d'etages, inconnues : ln(debits partiels) et T/100
    # ------------------------------------------------------------------
    def _residus_log(self, w, f, hf, Fs):
        """Residus par etage (N, 2 nc + 1), mis a l'echelle LOCALE : un
        constituant a l'etat de trace pese autant qu'un constituant majeur.

        Memes equations que `_residus`, a deux ecritures pres : l'equilibre est
        en logarithmes, et la specification de debit porte sur le pied
        (L_N = F - D, equivalente par le bilan global) pour que chaque etage ne
        depende que de ses voisins."""
        N, nc = self.N, self.nc
        D, LR = self.distillate, self.reflux
        r = LR / (LR + D)
        ll, lv, T = w[:, :nc], w[:, nc:2 * nc], w[:, 2 * nc] * 100.0
        l, v = np.exp(ll) * Fs, np.exp(lv) * Fs
        v[0] = 0.0
        Lt, Vt = l.sum(axis=1), v.sum(axis=1)
        X = l / Lt[:, None]
        lnK, hL, hV = np.zeros((N, nc)), np.zeros(N), np.zeros(N)
        for j in range(N):
            m = self._nrtl(T[j], X[j])
            lnK[j] = np.log(m.gammas()) + np.log(self.psat(T[j]) / self.P[j])
            hL[j] = self.h_liquid(T[j], X[j], m)
            if j:
                hV[j] = self.h_vapor(T[j], v[j] / Vt[j])
        R = np.zeros((N, 2 * nc + 1))
        R[0, :nc] = ll[0] - lv[1]
        R[0, nc:2 * nc] = lv[0]                       # vapeur sans objet au condenseur
        R[0, 2 * nc] = np.log(np.dot(np.exp(lnK[0]), X[0]))
        for j in range(1, N):
            lin = r * l[0] if j == 1 else l[j - 1]
            hin = r * Lt[0] * hL[0] if j == 1 else Lt[j - 1] * hL[j - 1]
            vin = v[j + 1] if j + 1 < N else 0.0
            Hin = Vt[j + 1] * hV[j + 1] if j + 1 < N else 0.0
            R[j, :nc] = np.log((l[j] + v[j]) / (lin + vin + f[j]))
            R[j, nc:2 * nc] = lv[j] - np.log(Vt[j] / Fs) - lnK[j] - ll[j] + np.log(Lt[j] / Fs)
            R[j, 2 * nc] = ((Lt[j] * hL[j] + Vt[j] * hV[j] - hin - Hin - hf[j]) / (Fs * 1e4)
                            if j < N - 1 else (Lt[j] - (Fs - D)) / Fs)
        return R

    def _newton_progressif(self, tol):
        """Newton par etapes, chaque colonne partant de la precedente : peu de
        distillat et peu de reflux, puis distillat croissant, puis reflux
        croissant jusqu'aux valeurs demandees.

        Un produit presque pur place un front de composition dans la colonne ;
        l'initialisation le met au mauvais etage et Newton ne sait pas l'y
        deplacer d'un coup. A faible reflux, il n'y a pas encore de front."""
        D, LR = self.distillate, self.reflux
        L0 = min(LR, 0.5 * D)

        def etape(sol, a, b, regler):
            """Mene la specification de a vers b, a pas geometriques adaptes."""
            q = 1.5
            while a < b * (1.0 - 1e-12):
                cible = min(a * q, b)
                regler(cible)
                essai = self._newton(*sol, tol)
                if essai is None:
                    q = 1.0 + 0.5 * (q - 1.0)
                    if q < 1.01:
                        return None
                else:
                    sol, a, q = essai, cible, min(1.0 + 1.5 * (q - 1.0), 3.0)
            return sol

        try:
            for debut in (0.5, 0.2):
                self.distillate, self.reflux = debut * D, L0
                sol = self._newton(*self._initialiser(), tol)
                if sol is not None:
                    break
            else:
                return None
            sol = etape(sol, debut * D, D, lambda x: setattr(self, 'distillate', x))
            return sol and etape(sol, L0, LR, lambda x: setattr(self, 'reflux', x))
        finally:
            self.distillate, self.reflux = D, LR

    def _newton(self, l0, v0, T0, tol, max_iter=30):
        """(l, v, T) par Newton amorti, ou None si la methode n'aboutit pas.

        Un etage ne depend que de ses voisins : trois passes par inconnue
        (etages 0, 3, 6... puis 1, 4... puis 2, 5...) donnent tout le jacobien,
        quel que soit le nombre d'etages."""
        N, nc = self.N, self.nc
        m = 2 * nc + 1
        f, hf = self._f_par_etage()
        Fs = f.sum()
        w = np.zeros((N, m))
        w[:, :nc] = np.log(np.maximum(l0 / Fs, self._PLANCHER))
        w[1:, nc:2 * nc] = np.log(np.maximum(v0[1:] / Fs, self._PLANCHER))
        w[:, 2 * nc] = T0 / 100.0
        pas = 1e-7

        def residus(x):
            with np.errstate(all='ignore'):
                R = self._residus_log(x, f, hf, Fs)
            if not np.all(np.isfinite(R)):
                raise ValueError("residu non fini")
            return R

        try:
            R = residus(w)
            for _ in range(max_iter):
                if np.max(np.abs(R)) < 1e-3 * tol:
                    break
                J = np.zeros((N * m, N * m))
                for couleur in range(3):
                    etages = np.arange(couleur, N, 3)
                    for k in range(m):
                        wp = w.copy()
                        wp[etages, k] += pas
                        dR = (residus(wp) - R) / pas
                        for j in etages:
                            a, b = max(j - 1, 0), min(j + 2, N)
                            J[a * m:b * m, j * m + k] = dR[a:b].ravel()
                dw = np.linalg.solve(J, -R.ravel()).reshape(N, m)
                # amortissement : 3 en logarithme (facteur 20), 15 K
                lim = max(np.max(np.abs(dw[:, :2 * nc])) / 3.0, np.max(np.abs(dw[:, 2 * nc])) / 0.15, 1.0)
                t, norme = 1.0 / lim, np.linalg.norm(R)
                for _ in range(8):
                    try:
                        Rn = residus(w + t * dw)
                    except ValueError:
                        Rn = None
                    # une hausse passagere (x 3) est admise : le front de
                    # composition se deplace en remontant le residu
                    if Rn is not None and (np.linalg.norm(Rn) < 3 * norme or norme < 1e-9):
                        break
                    t *= 0.5
                if Rn is None or t * lim < 1e-2:
                    return None                       # bloque : pas devenu negligeable
                fini = np.max(np.abs(t * dw)) < 1e-13
                w, R = w + t * dw, Rn
                if fini:
                    break
        except (ValueError, np.linalg.LinAlgError):
            return None
        l, v = np.exp(w[:, :nc]) * Fs, np.exp(w[:, nc:2 * nc]) * Fs
        v[0] = 0.0
        T = w[:, 2 * nc] * 100.0
        return (l, v, T) if np.max(np.abs(self._residus(l, v, T)[0])) < tol else None

    def solve(self, tol=1e-9, maxfev=0, method='auto'):
        """Resout la colonne ; rend `self` (resultats en attributs).

        method='auto' : Newton par blocs d'etages, puis methode de Powell si son
        residu reste au-dessus de `tol` ; 'powell' : Powell seul (calcul
        d'avant le 2026-12-23)."""
        if method not in ('auto', 'powell'):
            raise ValueError("method %r inconnue ; admises : 'auto', 'powell'" % (method,))
        if self.distillate is None:
            raise ValueError("Specifications manquantes : set_specs(D, reflux)")
        l0, v0, T0 = self._initialiser()
        if method == 'auto':
            sol = self._newton(l0, v0, T0, tol) or self._newton_progressif(tol)
            if sol is not None:
                return self._publier(*sol, *self._residus(*sol), tol)
        return self._powell(l0, v0, T0, tol, maxfev)

    def _powell(self, l0, v0, T0, tol, maxfev):
        from scipy.optimize import root

        n_res = None

        mode_log = False

        def fun(u):
            nonlocal n_res
            l, v, T = self._depaqueter(u, log=mode_log)
            try:
                r = self._residus(l, v, T)[0]
            except ValueError:
                # point d'essai hors domaine (T au-dela d'un point critique) :
                # residu eleve et fini, Powell raccourcit son pas. Le residu
                # FINAL est mesure apres coup, sans ce garde-fou.
                return np.full(n_res, 1e3)
            if not np.all(np.isfinite(r)):
                return np.full(r.size, 1e3)
            n_res = r.size
            return r

        u = self._empaqueter(l0, v0, T0)
        n_res = self._residus(l0, v0, T0)[0].size
        # Powell peut s'arreter sur un pas trop petit avant le residu vise :
        # on relance depuis le dernier point (jacobien recalcule), 4 fois au
        # plus. Le residu final est mesure ci-dessous, quoi qu'il arrive.
        for _ in range(5):
            sol = root(fun, u, method='hybr',
                       options={'xtol': 1e-13, 'maxfev': maxfev})
            u = sol.x
            if np.max(np.abs(sol.fun)) < tol:
                break
        l, v, T = self._depaqueter(u)
        if np.max(np.abs(fun(u))) >= tol:
            # finition en logarithmes des debits, depuis la solution brute
            # ramenee au positif (traces negatives -> plancher)
            mode_log = True
            u = self._empaqueter(np.abs(l), np.abs(v), T, log=True)
            for _ in range(5):
                sol = root(fun, u, method='hybr',
                           options={'xtol': 1e-13, 'maxfev': maxfev})
                u = sol.x
                if np.max(np.abs(sol.fun)) < tol:
                    break
            l, v, T = self._depaqueter(u, log=True)
        res, hL, hV = self._residus(l, v, T)
        return self._publier(l, v, T, res, hL, hV, tol)

    def _publier(self, l, v, T, res, hL, hV, tol):
        self.residual = float(np.max(np.abs(res)))
        self.converged = bool(self.residual < tol)
        self.status = 'converged' if self.converged else 'not_converged'
        self.l, self.v, self.T = l, v, T
        lp = np.maximum(l, 0.0)
        self.x = lp / lp.sum(axis=1, keepdims=True)
        D, LR = self.distillate, self.reflux
        self.x_D = self.x[0]
        self.x_B = self.x[-1]
        self.B = float(l[-1].sum())
        # puissances : condenseur par son bilan, rebouilleur par le bilan global
        V2 = float(v[1].sum())
        self.QC = (LR + D) * hL[0] - V2 * hV[1]
        _, hf = self._f_par_etage()
        self.QR = D * hL[0] + self.B * hL[-1] - hf.sum() - self.QC
        self.reflux_ratio = LR / D
        return self
