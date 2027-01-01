# -*- coding: utf-8 -*-
"""Separateur de composants : la separation SPECIFIEE, pas calculee.

C'est le « separateur simple » des simulateurs de procedes : on impose, espece
par espece, la fraction qui part dans le premier produit, et l'appareil boucle
le bilan matiere. Il ne calcule aucun equilibre et n'en pretend aucun -- il
repond a la question de conception amont : *si cette colonne fait tel partage,
que valent les debits, les puretes et les recuperations en aval ?*

Source PRIMAIRE (invariant n.1) : J. D. Seader, E. J. Henley, D. K. Roper,
*Separation Process Principles*, 3e ed., Wiley 2011, ch.1 §1.7, p.14-16 :

    (1-1)  n_i^(F) = somme_p n_i^(p)        bilan par constituant
    (1-2)  SF_i,k  = n_i^(1) / n_i^(F)      « split fraction »
    (1-3)  SR_i,k  = n_i^(1) / n_i^(2) = SF / (1 - SF)      « split ratio »

Le livre ecrit pourquoi `SF` est le bon parametre : « SF may be a better
degree-of-separation indicator than SR because SF is bounded between 0 and 1,
while SR can range from 0 to a large value » (p.15). C'est donc `SF` que ce
modele demande, et `SR` qu'il rend en lecture.

CE QUE LE MODELE N'EST PAS
--------------------------
Il ne resout pas une colonne : les `SF` sont des DONNEES, pas des resultats.
Seader le dit p.14 -- le partage « depends on (1) the component thermodynamic
and transport properties, (2) the number of stages, and (3) the vapor and
liquid flows through the column ». Pour obtenir ces trois-la, il faut un
modele a etages (`Distillation/`) ou une cascade de groupe
(`Separation/KremserCascade`). Ce separateur sert a poser un flowsheet avant
de les avoir, et a verifier qu'un jeu de specifications est coherent.

Aucune enthalpie, aucune pression : un bilan matiere et rien d'autre. La
temperature et la charge thermique du separateur reel ne s'en deduisent pas,
et le modele ne les invente pas.
"""

from __future__ import annotations

from ThermodynamicCycles.References import registry as _refs

from .KremserCascade import CascadeSpecificationError

CITATION = _refs.cite(
    'seader_2011', chapter='1', section='1.7', page='14-16',
    note='split fractions et split ratios, eq. (1-1) a (1-3)',
)


def split_ratio(split_fraction):
    """`SR = SF/(1 - SF)` -- equation (1-3).

    Rend `math.inf` pour `SF = 1` : le livre ecrit « Large » dans cette case du
    tableau 1.6 plutot qu'un nombre. Rendre un tres grand flottant arbitraire
    serait inventer une valeur (invariant n.1)."""
    if not 0.0 <= split_fraction <= 1.0:
        raise CascadeSpecificationError(
            "split fraction hors [0, 1] : %r. (1-2) est une FRACTION du debit "
            "entrant." % (split_fraction,))
    if split_fraction == 1.0:
        return float('inf')
    return split_fraction / (1.0 - split_fraction)


class ComponentSeparator:
    """Separateur a deux produits, pilote par les `SF` de chaque espece.

    `split_fractions` : {espece: SF} -- fraction du debit ENTRANT de l'espece
    qui part dans le PREMIER produit. Une espece presente dans l'alimentation
    et absente de ce dictionnaire leve : une `SF` inconnue n'est ni 0 ni 1.

    Exemple (colonne C2 de la figure 1.8 de Seader, qui separe le C3) ::

        colonne = ComponentSeparator({'C2': 1.0, 'C3': 0.9614,
                                      'iC4': 0.0035, 'nC4': 0.0,
                                      'iC5': 0.0, 'nC5': 0.0})
        tete, pied = colonne.calculate({'C2': 0.60, 'C3': 57.00, ...})
    """

    INTERFACE = {'titre': 'Séparateur par fractions de partage', 'entrees': [], 'sorties': [], 'constructeur': {'split_fractions': {'eau': 0.9}}, 'parametres': [{'k': 'split_fractions', 'l': 'Fractions de partage par espèce (vers le produit 1)', 'u': '-', 'defaut': None}, {'k': 'nom_produits', 'l': 'Noms des deux produits', 'u': '', 'defaut': ('produit_1', 'produit_2')}], 'choix': [], 'resultats': []}

    def __init__(self, split_fractions, nom_produits=('produit_1', 'produit_2')):
        self.split_fractions = dict(split_fractions or {})
        for espece, sf in self.split_fractions.items():
            if not 0.0 <= float(sf) <= 1.0:
                raise CascadeSpecificationError(
                    "split fraction de %r hors [0, 1] : %r." % (espece, sf))
        self.nom_produits = tuple(nom_produits)
        self.citation = CITATION

    def calculate(self, alimentation):
        """Rend `(produit_1, produit_2)`, deux dicts {espece: debit}.

        L'unite est celle de l'alimentation -- molaire ou massique, le bilan
        (1-1) est le meme. Aucune conversion n'est faite.
        """
        alimentation = dict(alimentation or {})
        produit_1, produit_2 = {}, {}
        for espece, debit in alimentation.items():
            debit = float(debit)
            if debit < 0:
                raise CascadeSpecificationError(
                    "debit d'alimentation negatif pour %r : %r."
                    % (espece, debit))
            try:
                sf = float(self.split_fractions[espece])
            except KeyError:
                raise CascadeSpecificationError(
                    "espece %r sans split fraction. Une SF inconnue n'est ni 0 "
                    "ni 1 : la fournir, ou retirer l'espece de "
                    "l'alimentation." % (espece,)) from None
            produit_1[espece] = debit * sf                  # (1-2)
            produit_2[espece] = debit * (1.0 - sf)          # (1-1)
        return produit_1, produit_2

    def split_ratios(self, alimentation=None):
        """`SR` de chaque espece -- equation (1-3). `math.inf` quand SF = 1."""
        especes = (self.split_fractions if alimentation is None
                   else alimentation)
        return {espece: split_ratio(float(self.split_fractions[espece]))
                for espece in especes}


# ---------------------------------------------------------------------------
# Mesures que le livre applique aux produits (§1.7, p.15-16)
# ---------------------------------------------------------------------------

def purete(produit, especes):
    """Fraction du produit constituee de `especes` -- « product purity ».

    `especes` accepte un nom ou un ensemble de noms : le livre calcule aussi
    bien la purete en C3 d'un distillat que celle d'un produit
    MULTI-CONSTITUANT (« 99,66 % pur en pentanes et plus lourds »).
    """
    total = sum(produit.values())
    if total <= 0:
        raise CascadeSpecificationError(
            "purete d'un produit de debit nul : elle n'est pas definie.")
    if isinstance(especes, str):
        especes = (especes,)
    return sum(produit.get(e, 0.0) for e in especes) / total


def recuperation(produit, alimentation, espece):
    """Fraction de l'espece, presente dans l'alimentation, qui finit dans
    `produit` -- « percent recovery », derniere colonne du tableau 1.6."""
    entrant = alimentation.get(espece, 0.0)
    if entrant == 0:
        raise CascadeSpecificationError(
            "recuperation de %r : l'espece n'entre pas, le taux n'est pas "
            "defini." % (espece,))
    return produit.get(espece, 0.0) / entrant


def split_fractions_mesurees(alimentation, produit_1):
    """`SF` deduites d'un bilan matiere existant -- (1-2) lue a l'envers.

    C'est ainsi que Seader remplit le tableau 1.6 a partir du tableau 1.5 :
    les `SF` d'un procede en marche se MESURENT, elles ne se postulent pas.
    """
    mesurees = {}
    for espece, debit in alimentation.items():
        if debit == 0:
            continue            # 0/0 : le livre laisse la case vide (« — »)
        mesurees[espece] = produit_1.get(espece, 0.0) / float(debit)
    return mesurees
