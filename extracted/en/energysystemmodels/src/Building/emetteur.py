# -*- coding: utf-8 -*-
"""Terminaux de chauffage : ce qui apporte la chaleur au nœud d'air du bâtiment.

Le modèle de zone ``Building.BuildingRC.BuildingRC`` ne contient ni CTA ni
émetteur : l'air neuf arrive par son port fluide, le chauffage par son
attribut ``puissance_chauffage_W`` (piloté par signal dans PyqtSimulator).
Ce module calcule cette puissance pour deux terminaux courants :

* :class:`ResistanceElectrique` — convecteur, panneau rayonnant, résistance
  de gaine : la chaleur cédée est la puissance électrique absorbée (effet
  Joule, conversion intégrale), bornée par la puissance nominale ;
* :class:`RadiateurEauChaude` — radiateur à eau chaude, loi caractéristique
  des émetteurs :

  .. math::

     Q = Q_{nom} \\left(\\frac{\\Delta T_{ln}}{\\Delta T_{ln,nom}}\\right)^n ,
     \\qquad \\Delta T_{ln} = \\frac{T_{dep} - T_{ret}}
     {\\ln\\frac{T_{dep} - T_{amb}}{T_{ret} - T_{amb}}}

  C'est la forme d'essai des émetteurs (EN 442-2). **La norme n'est pas
  détenue** dans la bibliothèque de référence : aucune valeur n'en est tirée.
  ``Q_nom``, le point nominal et l'exposant ``n`` sont des **données
  constructeur**, à saisir depuis la fiche du radiateur ; il n'y a pas de
  valeur par défaut.

Les deux terminaux peuvent **suivre la demande** de la zone (``besoin_W``,
reçu par signal du bâtiment) : la puissance rendue est alors la plus petite
de la demande et de la capacité — robinet thermostatique ou thermostat idéal.
Sans demande, le terminal rend sa capacité.
"""

import math
from dataclasses import dataclass

#: Pression de l'eau de chauffage pour ses proprietes (CoolProp), en Pa.
P_EAU = 2.0e5


def proprietes_eau(t_C):
    """(masse volumique kg/m3, capacite thermique J/(kg.K)) de l'eau (CoolProp)."""
    from CoolProp.CoolProp import PropsSI
    t = t_C + 273.15
    return (float(PropsSI('D', 'T', t, 'P', P_EAU, 'Water')),
            float(PropsSI('C', 'T', t, 'P', P_EAU, 'Water')))


def ecart_log(t_depart_C, t_retour_C, t_ambiante_C):
    """Écart de température logarithmique eau / ambiance, en K.

    Lève ``ValueError`` si l'eau n'est pas plus chaude que l'ambiance sur
    tout l'émetteur : l'écart logarithmique n'existe pas, et un radiateur
    plus froid que la pièce ne chauffe pas.
    """
    a = t_depart_C - t_ambiante_C
    b = t_retour_C - t_ambiante_C
    if a <= 0 or b <= 0:
        raise ValueError(
            "eau (depart %.1f, retour %.1f degC) pas plus chaude que "
            "l'ambiance (%.1f degC) : pas d'ecart logarithmique"
            % (t_depart_C, t_retour_C, t_ambiante_C))
    if abs(a - b) < 1e-9 * max(a, b):
        return a
    return (a - b) / math.log(a / b)


# --------------------------------------------------------------------------- #
@dataclass
class ResistanceElectrique:
    """Terminal électrique : chaleur = électricité absorbée, au plus ``P_nom``.

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015), Example 1-5
    p. 19-20 (``cengel_2015``) : maison chauffée à l'électricité, perte de la
    toiture 1690 W -> électricité 1689,6 W, 16,9 kWh en 10 h, 1,35 $ à
    0,08 $/kWh, retrouvés. Plafond à ``P_nom`` et besoin négatif ramené à 0
    vérifiés. Test : test/Building/test_resistance_electrique_cengel_1_5.py ;
    pas de scène dédiée (élément interne du nœud 995).
    """

    puissance_nominale_W: float
    besoin_W: float = None

    puissance_chauffage_W: float = None
    puissance_electrique_W: float = None
    taux_charge: float = None

    def __post_init__(self):
        if not self.puissance_nominale_W > 0:
            raise ValueError("puissance nominale nulle ou negative")

    def calculer(self):
        capacite = self.puissance_nominale_W
        q = capacite if self.besoin_W is None else min(max(self.besoin_W, 0.0),
                                                       capacite)
        self.puissance_chauffage_W = q
        self.puissance_electrique_W = q          # conversion integrale
        self.taux_charge = q / capacite
        return q


# --------------------------------------------------------------------------- #
@dataclass
class RadiateurEauChaude:
    """Radiateur à eau chaude, loi Q = Q_nom (ΔT_ln / ΔT_ln,nom)^n.

    Point nominal (fiche constructeur) : ``puissance_nominale_W`` obtenue avec
    ``t_depart_nom_C`` / ``t_retour_nom_C`` / ``t_ambiante_nom_C`` ;
    ``exposant_n`` : exposant de la fiche.

    Fonctionnement : ``t_depart_C`` et soit ``t_retour_C``, soit
    ``debit_m3h`` (le retour est alors **calculé** : la puissance émise doit
    égaler ce que l'eau cède, ``ṁ c_p (T_dep − T_ret)``). ``t_ambiante_C`` :
    température de la zone (signal ``t_zone_C`` du bâtiment).

    VALIDATION (partielle)
    ----------------------
    ASHRAE Handbook HVAC Systems and Equipment 2024, ch. 36, éq. (1)
    p. 36.3 (q = c (t_s − t_a)^n) et Table 2 p. 36.4, colonne « Radiator »
    (conditions standard 102 °C / 21 °C) : à la limite arithmétique (départ
    et retour à 1e-3 K), l'éq. (1) est retrouvée à 1e-6 ; les 27 facteurs de
    la Table 2 à 0,013 près avec n = 1,3. ÉCART DE L'OUVRAGE : le texte
    donne n = 1,2 pour la fonte, qui s'écarte de la Table 2 de 0,096.
    L'écart logarithmique (départ ≠ retour) n'a pas de valeur publiée
    détenue (EN 442-2 non détenue). Test :
    test/Building/test_radiateur_ashrae_2024_ch36_table2.py.
    """

    puissance_nominale_W: float
    t_depart_nom_C: float
    t_retour_nom_C: float
    t_ambiante_nom_C: float
    exposant_n: float
    t_depart_C: float
    t_retour_C: float = None
    debit_m3h: float = None
    t_ambiante_C: float = 20.0
    besoin_W: float = None

    puissance_chauffage_W: float = None
    capacite_W: float = None
    t_retour_calcule_C: float = None
    debit_calcule_m3h: float = None
    taux_charge: float = None
    #: débit auquel l'émission égale la demande (robinet thermostatique idéal), voir `_debit_requis`
    debit_requis_kg_s: float = None
    debit_requis_m3h: float = None
    t_retour_requis_C: float = None
    etat_debit_requis: str = None

    def __post_init__(self):
        if not self.puissance_nominale_W > 0:
            raise ValueError("puissance nominale nulle ou negative")
        if not self.exposant_n > 0:
            raise ValueError(
                "exposant n a saisir (fiche constructeur) : %r" % self.exposant_n)
        if not self.t_depart_nom_C > self.t_retour_nom_C:
            raise ValueError("point nominal : depart <= retour")
        if (self.t_retour_C is None) == (self.debit_m3h is None):
            raise ValueError(
                "donner SOIT la temperature de retour, SOIT le debit d'eau")
        self._dt_nom = ecart_log(self.t_depart_nom_C, self.t_retour_nom_C,
                                 self.t_ambiante_nom_C)

    def alimenter(self, port):
        """Départ d'eau lu sur un ``FluidPort`` : température et débit ; le retour est alors calculé."""
        port.calculate_properties()
        self.Inlet = port
        self.t_depart_C = port.T - 273.15
        self.t_retour_C = None
        self.debit_m3h = 3600.0 * port.F / proprietes_eau(self.t_depart_C)[0]
        return self

    def retour(self):
        """Retour d'eau (``FluidPort``) : le départ moins la puissance réellement émise."""
        from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
        a = self.Inlet
        sortie = FluidPort(a.fluid, F=a.F)
        sortie.h = a.h - self.puissance_chauffage_W / a.F
        sortie.P = a.P                    # calcule T et les autres propriétés
        return sortie

    def puissance_a(self, t_retour_C):
        """Puissance émise pour un retour donné (départ et ambiance courants)."""
        if t_retour_C > self.t_depart_C:         # VB131
            raise ValueError("RadiateurEauChaude : retour %.1f degC plus chaud que le depart %.1f degC"
                             % (t_retour_C, self.t_depart_C))
        dt = ecart_log(self.t_depart_C, t_retour_C, self.t_ambiante_C)
        return self.puissance_nominale_W * (dt / self._dt_nom) ** self.exposant_n

    def calculer(self):
        # résultats vidés d'abord : un refus ne laisse pas ceux du calcul précédent
        self.puissance_chauffage_W = self.capacite_W = self.taux_charge = None
        self.t_retour_calcule_C = self.debit_calcule_m3h = None
        self.debit_requis_kg_s = self.debit_requis_m3h = self.t_retour_requis_C = None
        self.etat_debit_requis = None
        if self.t_retour_C is not None and self.t_retour_C >= self.t_depart_C:
            raise ValueError("RadiateurEauChaude : retour %.1f degC au moins aussi chaud que le depart "
                             "%.1f degC" % (self.t_retour_C, self.t_depart_C))
        if self.t_depart_C <= self.t_ambiante_C:
            raise ValueError(
                "depart %.1f degC pas plus chaud que l'ambiance %.1f degC"
                % (self.t_depart_C, self.t_ambiante_C))
        if self.t_retour_C is not None:
            t_ret = self.t_retour_C
            capacite = self.puissance_a(t_ret)
        else:
            if not self.debit_m3h > 0:
                raise ValueError("debit d'eau nul ou negatif")
            rho, cp = proprietes_eau(self.t_depart_C)
            m_cp = rho * self.debit_m3h / 3600.0 * cp
            # retour dans ]T_amb ; T_dep[ : bilan eau = puissance emise
            from scipy.optimize import brentq
            bas = self.t_ambiante_C + 1e-9 * (self.t_depart_C - self.t_ambiante_C)
            haut = self.t_depart_C - 1e-12

            def ecart(t_ret):
                return m_cp * (self.t_depart_C - t_ret) - self.puissance_a(t_ret)
            t_ret = brentq(ecart, bas, haut, xtol=1e-10)
            capacite = self.puissance_a(t_ret)
        self.capacite_W = capacite
        self.t_retour_calcule_C = t_ret
        if self.debit_m3h is None:
            rho, cp = proprietes_eau(self.t_depart_C)
            self.debit_calcule_m3h = (capacite / (cp * (self.t_depart_C - t_ret))
                                      / rho * 3600.0)
        else:
            self.debit_calcule_m3h = self.debit_m3h
        q = capacite if self.besoin_W is None else min(max(self.besoin_W, 0.0),
                                                       capacite)
        self.puissance_chauffage_W = q
        self.taux_charge = q / capacite if capacite > 0 else 0.0
        self._debit_requis()
        return q

    def _debit_requis(self):
        """Débit d'eau auquel le radiateur émet exactement la demande ``besoin_W``, au départ et à
        l'ambiance courants : ce que laisse passer un robinet thermostatique idéal, qui étrangle
        le débit jusqu'à ce que l'émission égale la demande.

        La loi du radiateur donne le retour : ``puissance_a(T_ret) = besoin`` (l'émission croît
        avec le retour, de 0 quand il tombe à l'ambiance jusqu'à sa limite quand il rejoint le
        départ, débit infini). Le bilan de l'eau donne le débit : ``besoin = m c_p (T_dep −
        T_ret)``, avec le ``c_p`` au départ, comme dans `calculer`. Aucune donnée de plus que la
        fiche du radiateur. Publie ``debit_requis_kg_s``, ``debit_requis_m3h``,
        ``t_retour_requis_C`` et ``etat_debit_requis`` ; ne modifie ni la puissance rendue ni le
        retour calculé au débit reçu.

        Contrôle de cohérence (pas de valeur publiée) : alimenté à ce débit, `calculer` rend une
        capacité égale à la demande -- test/Building/test_radiateur_debit_requis.py.
        """
        if self.besoin_W is None:
            self.etat_debit_requis = "sans demande reçue"
            return
        besoin = float(self.besoin_W)
        if not besoin > 0.0:
            self.debit_requis_kg_s = self.debit_requis_m3h = 0.0
            self.etat_debit_requis = "demande nulle : débit nul"
            return
        # Inconnue x = ln((T_dep − T_amb) / (T_ret − T_amb)) : l'écart logarithmique vaut
        # a (1 − e^−x) / x, avec a = T_dep − T_amb. Il décroît de a (x → 0, débit infini) vers 0
        # (x → ∞, débit nul). Chercher x plutôt que T_ret garde un sens aux petites demandes, où
        # le retour rejoint l'ambiance à mieux que la précision d'une température.
        a = self.t_depart_C - self.t_ambiante_C
        cible = self._dt_nom * (besoin / self.puissance_nominale_W) ** (1.0 / self.exposant_n)
        if cible >= a:
            limite = self.puissance_nominale_W * (a / self._dt_nom) ** self.exposant_n
            self.etat_debit_requis = ("demande %.0f W au-dessus de l'émission à débit infini "
                                      "%.0f W (départ %.1f °C)" % (besoin, limite, self.t_depart_C))
            return
        from scipy.optimize import brentq
        x = brentq(lambda x: -a * math.expm1(-x) / x - cible, 1e-12, a / cible, xtol=1e-14, rtol=1e-14)
        chute = -a * math.expm1(-x)                      # T_dep − T_ret
        rho, cp = proprietes_eau(self.t_depart_C)
        self.t_retour_requis_C = self.t_depart_C - chute
        self.debit_requis_kg_s = besoin / (cp * chute)
        self.debit_requis_m3h = self.debit_requis_kg_s / rho * 3600.0
        self.etat_debit_requis = "ok"
