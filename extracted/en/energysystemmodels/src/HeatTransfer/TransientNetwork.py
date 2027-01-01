# -*- coding: utf-8 -*-
"""Réseau thermique transitoire : capacités et solveur à état.

Les éléments résistifs de :mod:`HeatTransfer.ThermalNetwork` résolvent un
régime **établi**. Une paroi qui accumule de la chaleur demande un état : c'est
l'objet de ce module, séparé pour ne pas alourdir le solveur stationnaire.

Origine : le calcul vivait dans ``Building.enveloppe.ReseauRC``, qui assemblait
ses propres matrices sans passer par les éléments du réseau. Il est ici parce
qu'il ne dépend d'aucune notion de bâtiment : c'est de l'algèbre thermique.

Forme résolue : ``C dx/dt = -S x + F u``, après élimination des nœuds sans
capacité (leur température est instantanément celle que le réseau leur impose).
``x`` sont les nœuds capacitifs, ``u`` les entrées (températures imposées et
puissances injectées).
"""
import numpy as np

__all__ = ["CapaciteThermique", "ReseauTransitoire"]


class CapaciteThermique:
    """Capacité thermique d'un nœud, en J/K.

    Elle ne s'utilise pas seule : c'est ``ReseauTransitoire`` qui l'intègre.
    Une capacité nulle déclare un nœud **sans masse**, dont la température suit
    instantanément le réseau.

    VALIDATION
    ----------
    Çengel & Ghajar 2015, Example 4-1 p. 242-243 (``cengel_2015``,
    thermocouple, analyse globale éq. 4-4) : b = 0,4632 1/s pour 0,462 publié
    (Lc arrondi à 1,67e-4 m par l'ouvrage), 99 % de l'écart en 9,94 s pour
    « 10 s » ; à 10 s, 99,03 °C (fraction_tau 1e-3) et 99,24 °C en Euler à
    fraction_tau 0,1 (écart du schéma, déclaré)
    (test/HeatTransfer/test_capacite_thermique_cengel_4_1.py). Réseau à 7
    capacités : Example 4-4 (test/Building/test_masse_interne_cengel_4_4.py).
    """

    def __init__(self, capacite_J_K):
        capacite = float(capacite_J_K)
        if capacite < 0:
            raise ValueError("capacité négative : %r J/K" % capacite)
        self.capacite_J_K = capacite

    def __repr__(self):
        return "CapaciteThermique(%g J/K)" % self.capacite_J_K


class ReseauTransitoire:
    """Assemblage d'un réseau de conductances à capacités, et son intégration.

    ``C dx/dt = -S x + F u`` après élimination des nœuds sans capacité.

    Le réseau s'écrit par ``noeud()``, ``lien()``, ``borne()`` et ``flux()``,
    puis s'intègre par ``avancer()``. Le découpage s'appuie sur
    ``constantes_de_temps_s()`` : un pas plus grand qu'une fraction de la plus
    petite constante de temps est instable en Euler explicite.

    **Origine** : l'algèbre est reprise telle quelle de
    ``Building.enveloppe.ReseauRC`` (mêmes méthodes ``matrices`` et
    ``assembleur_variable``), dont les résultats ont été figés avant
    déplacement (106 sorties identiques au bit près).

    VALIDATION
    ----------
    Çengel & Ghajar 2015, Example 4-4 p. 257-258 (plaque de laiton au four,
    surface 282 °C publiée, 279,6 °C à un terme) : réseau de 7 capacités
    279,78 °C (test/Building/test_masse_interne_cengel_4_4.py). ``avancer``
    corrigé le 08/12/2026 : il ne faisait qu'un sous-pas sur n (aucun
    appelant dans src/ ni test/).
    """

    def __init__(self, nb_entrees):
        self.nb_entrees = int(nb_entrees)
        self.capacites = []
        self._liens = []          # (noeud i, noeud j, G)
        self._bornes = []         # (noeud, indice d'entree, G)
        self._flux = []           # (noeud, indice d'entree, coefficient)

    # -- construction ------------------------------------------------------- #
    def noeud(self, capacite_J_K=0.0):
        """Déclare un nœud ; rend son indice. ``0`` = nœud sans masse.

        Accepte un nombre (J/K) ou une ``CapaciteThermique`` (VB83).
        """
        c = float(getattr(capacite_J_K, "capacite_J_K", capacite_J_K))
        if not c >= 0:
            raise ValueError("capacité négative : %r J/K" % c)
        self.capacites.append(c)
        return len(self.capacites) - 1

    @staticmethod
    def _conductance(g_W_K):
        g = float(g_W_K)
        if not g >= 0:
            raise ValueError("conductance >= 0 requise, reçu %r W/K" % (g_W_K,))
        return g

    def _verifier_sans_masse(self, sans_masse, kzz):
        """Nomme les nœuds sans masse que rien ne relie au reste du réseau."""
        # un groupe isolé (nœud seul ou nœuds sans masse reliés entre eux) rend
        # kzz singulière : on propage depuis les nœuds qui ont une fuite
        relies = {a for a in range(len(sans_masse))
                  if kzz[a].sum() > 1e-12 * max(abs(kzz[a, a]), 1e-300)}
        pile = list(relies)
        while pile:
            a = pile.pop()
            for b in np.flatnonzero(kzz[a]):
                if int(b) not in relies:
                    relies.add(int(b))
                    pile.append(int(b))
        isoles = [sans_masse[a] for a in range(len(sans_masse)) if a not in relies]
        if isoles:
            raise ValueError("nœud(s) sans masse isolé(s) : %s ; les relier à une "
                             "capacité ou à une borne" % ", ".join(map(str, isoles)))

    def lien(self, i, j, g_W_K):
        self._liens.append((i, j, self._conductance(g_W_K)))

    def borne(self, i, entree, g_W_K):
        """Conductance entre le nœud ``i`` et la température ``u[entree]``."""
        self._bornes.append((i, entree, self._conductance(g_W_K)))

    def flux(self, i, entree, coefficient=1.0):
        """Puissance ``coefficient * u[entree]`` injectée au nœud ``i``."""
        self._flux.append((i, entree, float(coefficient)))

    # -- assemblage --------------------------------------------------------- #
    def _globales(self):
        """``(K, F)`` sur tous les nœuds."""
        n = len(self.capacites)
        k = np.zeros((n, n))
        f = np.zeros((n, self.nb_entrees))
        for i, j, g in self._liens:
            k[i, i] += g
            k[j, j] += g
            k[i, j] -= g
            k[j, i] -= g
        for i, e, g in self._bornes:
            k[i, i] += g
            f[i, e] += g
        for i, e, a in self._flux:
            f[i, e] += a
        return k, f

    def matrices(self):
        """``(S, F, indices_capacitifs)`` tels que ``C dx/dt = -S x + F u``."""
        n = len(self.capacites)
        k, f = self._globales()
        x = [i for i in range(n) if self.capacites[i] > 0]
        z = [i for i in range(n) if self.capacites[i] <= 0]
        if not z:
            return k[np.ix_(x, x)], f[x], x
        kzz = k[np.ix_(z, z)]
        self._verifier_sans_masse(z, kzz)
        kxz = k[np.ix_(x, z)]
        inverse_kzz_kzx = np.linalg.solve(kzz, k[np.ix_(z, x)])
        inverse_kzz_fz = np.linalg.solve(kzz, f[z])
        s = k[np.ix_(x, x)] - kxz @ inverse_kzz_kzx
        return s, f[x] - kxz @ inverse_kzz_fz, x

    def assembleur_variable(self, bornes):
        """Pour des conductances de borne qui changent d'un pas à l'autre.

        ``bornes`` : liste de ``(noeud, indice d'entree)``, à ajouter à celles
        déjà déclarées. Rend ``(capacitifs, sans_masse, assembler)`` ;
        ``assembler(g)`` rend ``(S, F, Zx, Zu)`` pour les conductances ``g``,
        les nœuds sans capacité valant ``z = Zu u - Zx x``.
        """
        k0, f0 = self._globales()
        n = len(self.capacites)
        x = [i for i in range(n) if self.capacites[i] > 0]
        z = [i for i in range(n) if self.capacites[i] <= 0]
        noeuds = np.array([i for i, _ in bornes], dtype=int)
        entrees = np.array([e for _, e in bornes], dtype=int)

        def assembler(g):
            k, f = k0.copy(), f0.copy()
            np.add.at(k, (noeuds, noeuds), g)
            np.add.at(f, (noeuds, entrees), g)
            kxz = k[np.ix_(x, z)]
            reponses = np.linalg.solve(
                k[np.ix_(z, z)],
                np.hstack((k[np.ix_(z, x)], f[z])))
            zx, zu = reponses[:, :len(x)], reponses[:, len(x):]
            return k[np.ix_(x, x)] - kxz @ zx, f[x] - kxz @ zu, zx, zu

        return x, z, assembler

    def temperatures(self, x, u):
        """Température de TOUS les nœuds, dans l'ordre de déclaration.

        ``x`` : nœuds à capacité (l'état de ``avancer``) ; les nœuds sans masse
        en sont déduits sous les entrées ``u``.
        """
        x = np.asarray(x, dtype=float)
        u = np.asarray(u, dtype=float)
        n = len(self.capacites)
        k, f = self._globales()
        capacitifs = [i for i in range(n) if self.capacites[i] > 0]
        z = [i for i in range(n) if self.capacites[i] <= 0]
        t = np.empty(n)
        t[capacitifs] = x
        if z:
            kzz = k[np.ix_(z, z)]
            self._verifier_sans_masse(z, kzz)
            t[z] = np.linalg.solve(kzz, f[z] @ u - k[np.ix_(z, capacitifs)] @ x)
        return t

    # -- intégration -------------------------------------------------------- #
    def constantes_de_temps_s(self):
        """Constantes de temps ``C_i / S_ii`` de chaque nœud capacitif, en s.

        Elles bornent le pas : en Euler explicite, un pas plus grand qu'une
        constante de temps diverge au lieu de converger.
        """
        s, _, x = self.matrices()
        c = np.array([self.capacites[i] for i in x], dtype=float)
        diag = np.diag(s)
        if np.any(diag <= 0):
            raise ValueError(
                "nœud capacitif sans fuite : constante de temps infinie "
                "(diagonale de S nulle ou négative)")
        return c / diag

    def avancer(self, x, dt_s, u, fraction_tau=0.1):
        """Avance l'état ``x`` de ``dt_s`` sous les entrées ``u`` (Euler explicite).

        ``fraction_tau`` découpe le pas en sous-pas d'au plus cette fraction de
        la plus petite constante de temps. Un ``fraction_tau`` à ``None``
        fait un seul pas, sans contrôle : l'appelant assume le risque. Hors de
        ]0 ; 1], il est refusé (VB36) : le schéma ne bouge pas ou diverge.
        """
        if fraction_tau is not None and not 0 < fraction_tau <= 1:
            raise ValueError("fraction_tau doit être dans ]0 ; 1], reçu %r" % (fraction_tau,))
        x = np.array(x, dtype=float)
        u = np.asarray(u, dtype=float)
        dt = float(dt_s)
        if dt <= 0:
            raise ValueError("pas de temps nul ou négatif")
        s, f, indices = self.matrices()
        c = np.array([self.capacites[i] for i in indices], dtype=float)

        if fraction_tau is not None:
            tau = self.constantes_de_temps_s().min()
            pas_max = fraction_tau * tau
            if dt > pas_max:
                # n sous-pas enchaînés (corrigé le 08/12/2026 : un seul sous-pas
                # était fait, l'état n'avançait que de dt / n ; aucun appelant)
                n = int(np.ceil(dt / pas_max))
                for _ in range(n):
                    x = self.avancer(x, dt / n, u, None)
                return x

        # C dx/dt = -S x + F u  ->  x_{n+1} = x_n + dt (F u - S x_n) / C
        return x + dt * (f @ u - s @ x) / c


