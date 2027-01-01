# -*- coding: utf-8 -*-
"""Ce qui a été lu sur un schéma, indépendamment de la façon de le lire."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


class LectureImpossible(Exception):
    """Fichier illisible, dépendance absente (message utilisateur)."""


@dataclass
class Texte:
    texte: str
    boite: Tuple[float, float, float, float]        # x0, y0, x1, y1 (pixels de l'image)

    @property
    def centre(self):
        x0, y0, x1, y1 = self.boite
        return (x0 + x1) / 2.0, (y0 + y1) / 2.0

    @property
    def hauteur(self):
        return self.boite[3] - self.boite[1]


@dataclass
class Valeur:
    """Grandeur LUE, en unité canonique (°C, bar absolu, kW, -) ; débit : unité du nœud Source."""
    grandeur: str       # temperature, pression, debit, puissance, rendement, humidite
    valeur: float
    unite: str = ""


@dataclass
class Equipement:
    id: str
    type: Optional[str]                              # clé du catalogue ; None = non identifié
    nom: str = ""
    boite: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    valeurs: List[Valeur] = field(default_factory=list)
    fluide: Optional[str] = None                     # nom CoolProp

    @property
    def centre(self):
        x0, y0, x1, y1 = self.boite
        return (x0 + x1) / 2.0, (y0 + y1) / 2.0


@dataclass
class Liaison:
    de: str
    vers: str
    sens_lu: bool = True                             # False : sens supposé
    cote: Optional[str] = None                       # « chaud » / « froid » à l'arrivée
    point_de: Optional[Tuple[float, float]] = None   # raccord sur l'équipement amont
    point_vers: Optional[Tuple[float, float]] = None


@dataclass
class Schema:
    largeur: float
    hauteur: float
    equipements: List[Equipement] = field(default_factory=list)
    liaisons: List[Liaison] = field(default_factory=list)
    fluide: Optional[str] = None                     # fluide écrit une seule fois sur le dessin
    avertissements: List[str] = field(default_factory=list)

    def par_id(self) -> Dict[str, Equipement]:
        return {e.id: e for e in self.equipements}

    def avertir(self, message):
        if message not in self.avertissements:
            self.avertissements.append(message)
