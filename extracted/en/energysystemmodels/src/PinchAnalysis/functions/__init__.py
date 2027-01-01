"""Fonctions d'analyse du pincement.

DEUX BLOCS DE NATURE DIFFERENTE, ET C'EST VOULU (story 80-19)
-------------------------------------------------------------
Ce paquet contient deux familles qui repondent a DEUX QUESTIONS
DIFFERENTES. Leurs prescriptions divergent, et la divergence est ENONCEE PAR
LA SOURCE elle-meme -- ce n'est pas une incoherence du module.

1. LE PINCEMENT CLASSIQUE (heuristique, 14 fichiers de ce dossier)
   I. C. Kemp, *Pinch Analysis and Process Integration*, 2e ed., 2007
   (IChemE User Guide). Intervalles de temperature decales, courbe composite
   grande, duties minimales. Sa regle centrale : NE PAS transferer de chaleur
   a travers le pincement.

   Question a laquelle il repond : *quelle est la consommation d'utilite
   minimale, et ou se situe le goulot thermique ?*

2. LA SUPERSTRUCTURE (optimisation, dossier HEN_superstructure/)
   T. F. Yee & I. E. Grossmann, Computers chem. Engng 14(10):1165-1184, 1990.
   Superstructure etagee resolue en MINLP, cout total (utilites + surface).

   Question a laquelle elle repond : *quel reseau coute le moins cher ?*

🔴 POURQUOI ILS NE DISENT PAS LA MEME CHOSE
--------------------------------------------
Yee & Grossmann montrent (p.1183) que les reseaux OPTIMAUX EN COUT placent
des echangeurs A TRAVERS le pincement -- precisement ce que l'heuristique
classique interdit.

Ce n'est pas que l'un ait tort. L'heuristique de Kemp optimise la
consommation d'utilite ; la superstructure optimise le cout total, qui
arbitre entre utilite et surface d'echange. Payer un peu plus d'utilite pour
economiser beaucoup de surface peut etre optimal -- et c'est invisible pour
une methode qui ne regarde que l'utilite.

⚠️ NE PAS << CORRIGER >> CETTE DIVERGENCE. Aligner un bloc sur l'autre
detruirait la validite de celui qu'on aligne. Le choix de la methode
appartient a l'utilisateur, en fonction de la question qu'il pose.

Les deux ouvrages sont declares au registre de sources sous les cles
`kemp_2007` et `yee_grossmann_1990`.

Point d'entree du bloc optimisation (ajoute le 2026-11-24)
----------------------------------------------------------
`PinchAnalysis.Object.optimal_hen_design(modele)` (module
`calculation_optimal_HEN.py`) minimise le TAC de la superstructure etagee ; il rend
un reseau aux MEMES colonnes que `df_exchangers`, dessinable par `draw_hen_from_df`,
et **inclut la proposition graphique parmi ses candidats** (l'optimum ne peut donc
pas lui etre inferieur). Le bloc heuristique n'est pas modifie d'une ligne.
Detail, limites et resultats mesures : `docs/HEN_OPTIMISATION_SUPERSTRUCTURE.md`.

Choix de la methode (ajoute le 2026-12-12)
------------------------------------------
`PinchAnalysis.Object.hen_design(method=...)` : "graphical" | "stagewise" |
"yang2025" (Yang et al. 2025, GA + IPOPT, sous-paquet `PinchAnalysis.HEN`) |
"layout" (methode de l'article : Yang 2025 + cout d'implantation par distance de
Manhattan). Les deux blocs ci-dessus ne sont pas modifies.
Detail : `docs/HEN_METHODES_YANG2025_LAYOUT.md`.
"""
