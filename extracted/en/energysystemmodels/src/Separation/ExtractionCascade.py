# -*- coding: utf-8 -*-
"""Extraction liquide-liquide a solvants NON miscibles : les trois cascades.

Co-courant, courant croise, contre-courant. C'est l'operation « extraction
liquide-liquide » des simulateurs de procedes, dans sa forme a facteur
d'extraction constant -- celle qui repond a la question de dimensionnement :
*combien d'etages, et dans quel arrangement, pour extraire tant de pour cent ?*

Source PRIMAIRE (invariant n.1) : J. D. Seader, E. J. Henley, D. K. Roper,
*Separation Process Principles*, 3e ed., Wiley 2011, ch.5 §5.3, p.182-185.
Equations, avec leur numero du livre :

    (5-13)  E = K'_D S / F_A                    facteur d'extraction
    (5-19)  X_R/X_F = 1/(1 + E)                 co-courant, tout N
    (5-21)  X_R/X_F = 1/(1 + E/N)^N             courant croise, N etages
    (5-23)  X_R/X_F = 1/exp(E)                  courant croise, N -> infini
    (5-29)  X_R/X_F = (E - 1)/(E^(N+1) - 1)     contre-courant, N etages
    (5-31)  X_R/X_F = 0        pour E >= 1  \\  contre-courant, N -> infini
    (5-32)  X_R/X_F = 1 - E    pour E <= 1  /

`X` est un RAPPORT massique (masse de solute par masse de diluant), pas une
fraction : c'est ce qui rend ces equations exactes a debits de diluant et de
solvant constants.

(5-29) est, au symbole pres, l'equation de Kremser (5-48) : Seader le dit
explicitement -- « An absorption factor A, analogous to the extraction factor
E ». Les deux modeles partagent donc `fraction_non_transferee`, ecrite une
seule fois dans `KremserCascade`.

CE QUE LE MODELE SUPPOSE -- et qui n'est pas negociable en silence
------------------------------------------------------------------
  * diluant et solvant MUTUELLEMENT INSOLUBLES : leurs debits traversent la
    cascade inchanges. Un systeme partiellement miscible exige un calcul
    triangulaire (Seader ch.8), que ce modele ne fait pas et REFUSE de
    simuler ;
  * coefficient de distribution K'_D constant, independant de la
    concentration : c'est l'hypothese de l'exemple 5.2, ou le livre retient
    1,2 sur une plage mesuree de 1,0 a 1,4 -- soit +-17 % sur la donnee
    d'entree ;
  * etages a l'equilibre ;
  * courant croise : le solvant est divise en portions EGALES (5-20). Une
    repartition inegale ne rend pas (5-21).
"""

from __future__ import annotations

import math

from ThermodynamicCycles.References import registry as _refs

from .KremserCascade import (
    CascadeSpecificationError,
    fraction_non_transferee,
)

CITATION = _refs.cite(
    'seader_2011', chapter='5', section='5.3', page='182-185',
    note="cascades d'extraction, eq. (5-13) a (5-32)",
)

#: Les trois arrangements du livre (figure 5.5).
ARRANGEMENTS = ('cocourant', 'croise', 'contrecourant')


class UnsupportedArrangementError(CascadeSpecificationError):
    """Arrangement inconnu, ou hypothese du modele non satisfaite.

    Herite de `CascadeSpecificationError` : c'est une specification refusee,
    pas un defaut de convergence."""


def facteur_extraction(K_D, debit_solvant, debit_diluant):
    """`E = K'_D S / F_A` -- equation (5-13).

    `K'_D` est le rapport des RAPPORTS massiques Y/X entre phase extrait et
    phase raffinat, `S` le debit de solvant, `F_A` le debit de DILUANT (et non
    le debit total d'alimentation : dans l'exemple 5.2, 3 402 kg/h d'eau pour
    4 536 kg/h de solution a 25 % de solute).
    """
    if debit_diluant <= 0:
        raise CascadeSpecificationError(
            "debit de diluant nul ou negatif (%r) : (5-13) n'est pas definie."
            % (debit_diluant,))
    if debit_solvant < 0 or K_D < 0:
        raise CascadeSpecificationError(
            "debit de solvant (%r) et K'_D (%r) doivent etre positifs."
            % (debit_solvant, K_D))
    return K_D * debit_solvant / debit_diluant


def fraction_non_extraite(E, n_stages, arrangement='contrecourant'):
    """`X_R/X_F` : la fraction de solute qui RESTE dans le raffinat.

    `n_stages` peut valoir `math.inf` : les limites (5-23), (5-31) et (5-32)
    sont alors rendues -- elles sont dans le livre, ce n'est pas une
    extrapolation.
    """
    if arrangement not in ARRANGEMENTS:
        raise UnsupportedArrangementError(
            "arrangement %r inconnu. Le livre en traite trois : %s."
            % (arrangement, ', '.join(ARRANGEMENTS)))
    if E < 0:
        raise CascadeSpecificationError(
            "facteur d'extraction negatif : %r." % (E,))
    infini = (n_stages == math.inf)
    if not infini:
        n_stages = int(n_stages)
        if n_stages < 1:
            raise CascadeSpecificationError(
                "nombre d'etages d'equilibre : %r. Il en faut au moins un."
                % (n_stages,))

    if arrangement == 'cocourant':
        # (5-19) : au-dela du premier etage, les deux courants sortent deja a
        # l'equilibre -- ajouter des etages n'extrait RIEN de plus.
        return 1.0 / (1.0 + E)

    if arrangement == 'croise':
        if infini:
            return 1.0 / math.exp(E)                            # (5-23)
        return 1.0 / (1.0 + E / n_stages) ** n_stages           # (5-21)

    if infini:
        # (5-31) et (5-32) : la separation complete n'est atteignable qu'avec
        # E > 1 -- resultat central du chapitre, pas un cas limite decoratif.
        return 0.0 if E >= 1.0 else 1.0 - E
    return fraction_non_transferee(E, n_stages)                 # (5-29)


class ExtractionCascade:
    """Cascade d'extraction a `n_stages` etages, dans l'un des trois
    arrangements.

    Les debits sont massiques et l'alimentation est donnee telle qu'elle
    arrive -- solute ET diluant -- pour que `F_A` soit calcule et non suppose.

    Exemple (exemple 5.2 de Seader : p-dioxane extrait de l'eau par le
    benzene) ::

        cascade = ExtractionCascade(
            debit_alimentation=4536.0, fraction_massique_solute=0.25,
            debit_solvant=6804.0, K_D=1.2,
        )
        cascade.taux_extraction(2, 'contrecourant')   # 0,891
    """

    def __init__(self, debit_alimentation, fraction_massique_solute,
                 debit_solvant, K_D):
        if not 0.0 < fraction_massique_solute < 1.0:
            raise CascadeSpecificationError(
                "fraction massique de solute : %r. Attendu dans ]0, 1[ -- une "
                "alimentation sans solute, ou sans diluant, ne s'extrait pas."
                % (fraction_massique_solute,))
        self.debit_alimentation = float(debit_alimentation)
        self.fraction_massique_solute = float(fraction_massique_solute)
        self.debit_solvant = float(debit_solvant)
        self.K_D = float(K_D)
        self.citation = CITATION

    @property
    def debit_diluant(self):
        """`F_A` : le debit de DILUANT, seul terme de (5-13)."""
        return self.debit_alimentation * (1.0 - self.fraction_massique_solute)

    @property
    def debit_solute(self):
        return self.debit_alimentation * self.fraction_massique_solute

    @property
    def rapport_massique_alimentation(self):
        """`X_F` : masse de solute par masse de diluant."""
        return self.fraction_massique_solute / (
            1.0 - self.fraction_massique_solute)

    @property
    def E(self):
        """Facteur d'extraction (5-13)."""
        return facteur_extraction(self.K_D, self.debit_solvant,
                                  self.debit_diluant)

    def fraction_restante(self, n_stages, arrangement='contrecourant'):
        """`X_R/X_F` : ce qui reste dans le raffinat."""
        return fraction_non_extraite(self.E, n_stages, arrangement)

    def taux_extraction(self, n_stages, arrangement='contrecourant'):
        """Fraction du solute effectivement extraite, entre 0 et 1."""
        return 1.0 - self.fraction_restante(n_stages, arrangement)

    def debit_solute_extrait(self, n_stages, arrangement='contrecourant'):
        """Debit massique de solute passe dans l'extrait."""
        return self.debit_solute * self.taux_extraction(n_stages, arrangement)

    def etages_pour_taux(self, taux_vise, arrangement='contrecourant',
                         n_max=200):
        """Plus petit `N` atteignant `taux_vise`. Leve si c'est inatteignable.

        Le refus est le point du chapitre : en co-courant, aucun nombre
        d'etages ne depasse 1/(1+E) ; en croise, la borne est 1/exp(E) ; en
        contre-courant avec E < 1, c'est `1 - E` (5-32)."""
        if not 0.0 < taux_vise < 1.0:
            raise CascadeSpecificationError(
                "taux d'extraction vise : %r. Attendu dans ]0, 1[."
                % (taux_vise,))
        borne = 1.0 - self.fraction_restante(math.inf, arrangement)
        if taux_vise > borne:
            raise UnsupportedArrangementError(
                "taux vise %.4g inatteignable en %s avec E = %.4g : la borne "
                "a nombre d'etages infini vaut %.4g (Seader, eq. 5-19/5-23/"
                "5-32)." % (taux_vise, arrangement, self.E, borne))
        for n in range(1, int(n_max) + 1):
            if self.taux_extraction(n, arrangement) >= taux_vise:
                return n
        raise UnsupportedArrangementError(
            "taux vise %.4g non atteint en %d etages (taux obtenu %.4g) : "
            "augmenter n_max, ou le solvant." % (
                taux_vise, n_max, self.taux_extraction(n_max, arrangement)))

    def to_frame(self, n_stages_max=5):
        """Tableau des trois arrangements, facon figure 5.7 du livre.

        `pandas` n'est importe qu'ici : le chemin de calcul ne le paie pas."""
        import pandas as pd

        etages = list(range(1, int(n_stages_max) + 1))
        return pd.DataFrame(
            {arrangement: [self.taux_extraction(n, arrangement)
                           for n in etages]
             for arrangement in ARRANGEMENTS},
            index=pd.Index(etages, name='etages'),
        )
