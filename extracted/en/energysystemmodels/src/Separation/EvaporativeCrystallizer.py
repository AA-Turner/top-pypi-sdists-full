# -*- coding: utf-8 -*-
"""Cristallisoir evaporatif : un solide, un liquide et une vapeur a l'equilibre.

Une solution aqueuse est concentree par evaporation jusqu'a saturation ; le
sel cristallise, eventuellement sous forme HYDRATEE -- et c'est la que le
bilan devient contre-intuitif, parce que les cristaux emportent avec eux une
part de l'eau qui reste, donc modifient la concentration de la solution qui
les produit.

Source PRIMAIRE (invariant n.1) : J. D. Seader, E. J. Henley, D. K. Roper,
*Separation Process Principles*, 3e ed., Wiley 2011, ch.4 §4.10.1 p.166,
equation (4-33) et **exemple 4.17** (« Evaporative Crystallizer »).

    (4-33)  P = P_sat,H2O * x_H2O

Le livre pose les hypotheses, et elles sont reprises telles quelles :

  * deux constituants seulement, le sel B et l'eau ;
  * le liquide est un melange d'eau et de B, **le solide est du B pur** (ou
    son hydrate) ;
  * « the solubility of B in the liquid is not influenced by the presence of
    the vapor » ;
  * la solution sort **a son point de bulle**, saturee en B, et la pression
    s'obtient par la loi de Raoult appliquee a la phase liquide.

CE QUI N'EST PAS CALCULE -- et n'est donc pas rendu
---------------------------------------------------
Ni la cinetique de nucleation, ni la croissance des cristaux, ni la
distribution granulometrique, ni le bilan enthalpique (donc ni la charge
thermique, ni le debit de vapeur de chauffe). Ce modele repond a la question
de bilan : *combien de cristaux, de quelle composition, et a quelle
pression ?* Un cristallisoir industriel se dimensionne avec davantage --
Mullin, *Crystallization*, qui n'est pas au registre.

La solubilite est une **donnee d'entree**, mesuree a la temperature de marche.
Le modele n'en possede aucune table et n'en invente aucune : une solubilite
sans source est un bug, pas une valeur par defaut.
"""

from __future__ import annotations

from ThermodynamicCycles.References import registry as _refs

from .KremserCascade import CascadeSpecificationError

CITATION = _refs.cite(
    'seader_2011', chapter='4', section='4.10.1', page='166',
    note="cristallisoir evaporatif, eq. (4-33) et exemple 4.17",
)

#: Masse molaire de l'eau, g/mol. CoolProp donne 18,015 268 ; l'exemple 4.17
#: emploie 18 tout rond, et le test le suit pour rester comparable au livre.
M_EAU_DEFAUT = 18.015268


class CrystallizerSpecificationError(CascadeSpecificationError):
    """Specification impossible : solubilite hors bornes, eau insuffisante
    pour hydrater les cristaux, fraction evaporee absurde."""


class EvaporativeCrystallizer:
    """Cristallisoir evaporatif a un sel, eventuellement hydrate.

    Parametres (masses dans une unite quelconque mais UNIQUE) :

    `masse_alimentation`    masse de solution entrante
    `fraction_massique_sel` titre de l'alimentation en sel ANHYDRE
    `fraction_eau_evaporee` part de l'eau d'alimentation qui part en vapeur
    `solubilite`            fraction massique de sel ANHYDRE dans la solution
                            saturee, a la temperature de marche -- une DONNEE
    `moles_eau_hydrate`     n dans B.nH2O : 0 pour un sel anhydre, 1 pour le
                            monohydrate de l'exemple 4.17, 7 pour l'epsomite
    `masse_molaire_sel`     du sel ANHYDRE, meme unite que `masse_molaire_eau`

    Exemple (exemple 4.17 : 5 000 lb de solution de MgSO4 a 20 %, 75 % de
    l'eau evaporee, solubilite 36 % a 160 F, monohydrate) ::

        c = EvaporativeCrystallizer(5000.0, 0.20, 0.75, 0.36,
                                    moles_eau_hydrate=1,
                                    masse_molaire_sel=120.4,
                                    masse_molaire_eau=18.0)
        r = c.calculate()
        r.masse_cristaux          # 550 lb
        r.pression(4.74)          # 4,38 psia
    """

    INTERFACE = {'titre': 'Cristalliseur évaporatoire (bilan de Seader)', 'entrees': [], 'sorties': [], 'constructeur': {'masse_alimentation': 1000.0, 'fraction_massique_sel': 0.2, 'fraction_eau_evaporee': 0.5, 'solubilite': 0.27}, 'parametres': [{'k': 'masse_alimentation', 'l': "Masse d'alimentation", 'u': 'kg', 'defaut': None}, {'k': 'fraction_massique_sel', 'l': "Fraction massique de sel de l'alimentation", 'u': '', 'defaut': None}, {'k': 'fraction_eau_evaporee', 'l': "Fraction d'eau évaporée", 'u': '', 'defaut': None}, {'k': 'solubilite', 'l': 'Solubilité (fraction massique de sel anhydre à saturation)', 'u': '', 'defaut': None}, {'k': 'moles_eau_hydrate', 'l': "Moles d'eau d'hydratation par mole de sel", 'u': '', 'defaut': 0}, {'k': 'masse_molaire_sel', 'l': 'Masse molaire du sel anhydre', 'u': 'g/mol', 'defaut': None}, {'k': 'masse_molaire_eau', 'l': "Masse molaire de l'eau", 'u': 'g/mol', 'defaut': 18.015268}], 'choix': [], 'resultats': [{'k': 'masse_eau_evaporee', 'l': 'Eau évaporée', 'u': 'kg'}, {'k': 'masse_sel_cristallise', 'l': 'Sel cristallisé (résultat renvoyé)', 'u': 'kg'}, {'k': 'masse_eau_cristallisation', 'l': 'Eau de cristallisation (résultat renvoyé)', 'u': 'kg'}, {'k': 'masse_sel_en_solution', 'l': 'Sel resté en solution (résultat renvoyé)', 'u': 'kg'}, {'k': 'concentration_solution', 'l': 'Concentration de la solution mère (résultat renvoyé)', 'u': ''}]}

    def __init__(self, masse_alimentation, fraction_massique_sel,
                 fraction_eau_evaporee, solubilite, moles_eau_hydrate=0,
                 masse_molaire_sel=None, masse_molaire_eau=M_EAU_DEFAUT):
        if masse_alimentation <= 0:
            raise CrystallizerSpecificationError(
                "masse d'alimentation nulle ou negative : %r."
                % (masse_alimentation,))
        if not 0.0 < fraction_massique_sel < 1.0:
            raise CrystallizerSpecificationError(
                "titre de l'alimentation : %r. Attendu dans ]0, 1[."
                % (fraction_massique_sel,))
        if not 0.0 <= fraction_eau_evaporee < 1.0:
            raise CrystallizerSpecificationError(
                "fraction d'eau evaporee : %r. Attendu dans [0, 1[ -- evaporer "
                "TOUTE l'eau ne laisse plus de solution, et le modele de "
                "Seader suppose une phase liquide saturee."
                % (fraction_eau_evaporee,))
        if not 0.0 < solubilite < 1.0:
            raise CrystallizerSpecificationError(
                "solubilite : %r. C'est une fraction massique de sel anhydre "
                "dans la solution saturee, attendue dans ]0, 1[."
                % (solubilite,))
        if moles_eau_hydrate < 0:
            raise CrystallizerSpecificationError(
                "moles d'eau d'hydratation negatives : %r."
                % (moles_eau_hydrate,))
        if moles_eau_hydrate and not masse_molaire_sel:
            raise CrystallizerSpecificationError(
                "un hydrate exige la masse molaire du sel anhydre : l'eau de "
                "cristallisation vaut n*M_eau/M_sel par unite de sel.")

        self.masse_alimentation = float(masse_alimentation)
        self.fraction_massique_sel = float(fraction_massique_sel)
        self.fraction_eau_evaporee = float(fraction_eau_evaporee)
        self.solubilite = float(solubilite)
        self.moles_eau_hydrate = float(moles_eau_hydrate)
        self.masse_molaire_sel = (float(masse_molaire_sel)
                                  if masse_molaire_sel else None)
        self.masse_molaire_eau = float(masse_molaire_eau)
        self.citation = CITATION

    # --------------------------------------------------------------- entrees
    @staticmethod
    def lire_courant(port):
        """``(sel, débit kg/s, titre en sel anhydre)`` d'un ``FluidPort`` portant une solution
        aqueuse d'UN sel ; refus explicite si le courant porte autre chose."""
        from ThermodynamicCycles.FluidPort.debits_especes import _cas, debits_massiques
        m = {e: v for e, v in debits_massiques(port).items() if v > 0}
        sels = [e for e in m if _cas(e) != '7732-18-5']
        if len(sels) != 1 or len(m) != 2:
            raise CrystallizerSpecificationError(
                "courant d'entree : un sel et de l'eau attendus, recu %s." % ", ".join(m))
        total = sum(m.values())
        return sels[0], total, m[sels[0]] / total

    @property
    def masse_sel(self):
        """Sel ANHYDRE entrant."""
        return self.masse_alimentation * self.fraction_massique_sel

    @property
    def masse_eau(self):
        return self.masse_alimentation - self.masse_sel

    @property
    def masse_eau_evaporee(self):
        return self.masse_eau * self.fraction_eau_evaporee

    @property
    def ratio_hydratation(self):
        """`r` : masse d'eau de cristallisation par unite de sel anhydre.

        Exemple 4.17 : monohydrate de MgSO4, r = 18/120,4 = 0,1495 -- le livre
        ecrit « (1,000 - W)(18/120.4) = 0.15(1,000 - W) »."""
        if not self.moles_eau_hydrate:
            return 0.0
        return (self.moles_eau_hydrate * self.masse_molaire_eau
                / self.masse_molaire_sel)

    # --------------------------------------------------------------- calcul
    def calculate(self):
        """Resout le bilan. Rend un `ResultatCristallisoir`.

        Le systeme se ramene a une equation lineaire en `W`, la masse de sel
        RESTEE EN SOLUTION. En notant `B` le sel entrant, `E` l'eau restante
        avant hydratation et `r` le ratio d'hydratation :

            eau en solution = E - r(B - W)
            solubilite      = W / (E - r(B - W) + W)

        d'ou  W = s(E - rB) / (1 - s(1 + r)).
        """
        B = self.masse_sel
        E = self.masse_eau - self.masse_eau_evaporee
        r = self.ratio_hydratation
        s = self.solubilite

        denominateur = 1.0 - s * (1.0 + r)
        if denominateur <= 0.0:
            raise CrystallizerSpecificationError(
                "solubilite %.4g incompatible avec un hydrate de ratio %.4g : "
                "la solution saturee emporterait plus de matiere que les "
                "cristaux n'en produisent (denominateur %.4g <= 0)."
                % (s, r, denominateur))

        W = s * (E - r * B) / denominateur
        if W >= B:
            # La solution n'a pas atteint la saturation : aucun cristal. Ce
            # n'est pas une erreur, c'est un regime de marche -- mais il doit
            # se LIRE, pas se deviner (invariant n.2).
            concentration = B / (E + B) if (E + B) > 0 else 1.0
            return ResultatCristallisoir(
                masse_sel_en_solution=B,
                masse_sel_cristallise=0.0,
                masse_eau_cristallisation=0.0,
                masse_eau_en_solution=E,
                masse_eau_evaporee=self.masse_eau_evaporee,
                saturee=False,
                concentration_solution=concentration,
                masse_molaire_sel=self.masse_molaire_sel,
                masse_molaire_eau=self.masse_molaire_eau,
                citation=self.citation,
            )

        sel_cristallise = B - W
        eau_cristallisation = r * sel_cristallise
        eau_en_solution = E - eau_cristallisation
        if eau_en_solution <= 0.0:
            raise CrystallizerSpecificationError(
                "eau insuffisante : les cristaux hydrates en reclament %.4g "
                "pour %.4g restante apres evaporation. Reduire la fraction "
                "evaporee." % (eau_cristallisation, E))
        return ResultatCristallisoir(
            masse_sel_en_solution=W,
            masse_sel_cristallise=sel_cristallise,
            masse_eau_cristallisation=eau_cristallisation,
            masse_eau_en_solution=eau_en_solution,
            masse_eau_evaporee=self.masse_eau_evaporee,
            saturee=True,
            concentration_solution=s,
            masse_molaire_sel=self.masse_molaire_sel,
            masse_molaire_eau=self.masse_molaire_eau,
            citation=self.citation,
        )


class ResultatCristallisoir:
    """Sorties d'un cristallisoir : vapeur, cristaux, solution mere."""

    def __init__(self, masse_sel_en_solution, masse_sel_cristallise,
                 masse_eau_cristallisation, masse_eau_en_solution,
                 masse_eau_evaporee, saturee, concentration_solution,
                 masse_molaire_sel, masse_molaire_eau, citation):
        self.masse_sel_en_solution = masse_sel_en_solution
        self.masse_sel_cristallise = masse_sel_cristallise
        self.masse_eau_cristallisation = masse_eau_cristallisation
        self.masse_eau_en_solution = masse_eau_en_solution
        self.masse_eau_evaporee = masse_eau_evaporee
        self.saturee = saturee
        self.concentration_solution = concentration_solution
        self.masse_molaire_sel = masse_molaire_sel
        self.masse_molaire_eau = masse_molaire_eau
        self.citation = citation

    @property
    def masse_cristaux(self):
        """Cristaux HYDRATES : sel anhydre + son eau de cristallisation."""
        return self.masse_sel_cristallise + self.masse_eau_cristallisation

    def courants(self, sel, facteur=1.0, P=None):
        """Trois ``FluidPort`` : vapeur d'eau, cristaux (sel et son eau de cristallisation),
        solution mère. ``facteur`` ramène l'unité de masse du calcul au kg/s. La température
        n'est pas portée : le modèle est un bilan matière."""
        from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
        from ThermodynamicCycles.FluidPort.debits_especes import porter_debits_massiques
        return [porter_debits_massiques(FluidPort(), {e: v * facteur for e, v in d.items()}, P=P)
                for d in ({'water': self.masse_eau_evaporee},
                          {sel: self.masse_sel_cristallise, 'water': self.masse_eau_cristallisation},
                          {sel: self.masse_sel_en_solution, 'water': self.masse_eau_en_solution})]

    @property
    def masse_solution(self):
        """Solution mere restante."""
        return self.masse_sel_en_solution + self.masse_eau_en_solution

    @property
    def fraction_molaire_eau(self):
        """`x_H2O` de la solution mere -- ce qui entre dans (4-33).

        Exige les deux masses molaires : une fraction MOLAIRE ne se deduit pas
        de masses seules."""
        if not self.masse_molaire_sel:
            raise CrystallizerSpecificationError(
                "fraction molaire : la masse molaire du sel anhydre n'a pas "
                "ete fournie. Elle ne se devine pas.")
        moles_eau = self.masse_eau_en_solution / self.masse_molaire_eau
        moles_sel = self.masse_sel_en_solution / self.masse_molaire_sel
        return moles_eau / (moles_eau + moles_sel)

    def pression(self, pression_vapeur_eau):
        """`P = P_sat,H2O * x_H2O` -- equation (4-33), loi de Raoult.

        `pression_vapeur_eau` est la tension de vapeur de l'eau PURE a la
        temperature de marche, dans l'unite voulue pour le resultat. Le modele
        ne la calcule pas : la fournir depuis une table ou CoolProp, jamais de
        memoire."""
        if pression_vapeur_eau <= 0:
            raise CrystallizerSpecificationError(
                "tension de vapeur nulle ou negative : %r."
                % (pression_vapeur_eau,))
        return pression_vapeur_eau * self.fraction_molaire_eau

    def to_frame(self):
        """`pandas` n'est importe qu'ici : le chemin de calcul ne le paie pas."""
        import pandas as pd

        return pd.DataFrame(
            {'masse': [self.masse_eau_evaporee, self.masse_cristaux,
                       self.masse_solution]},
            index=['vapeur', 'cristaux', 'solution_mere'],
        )
