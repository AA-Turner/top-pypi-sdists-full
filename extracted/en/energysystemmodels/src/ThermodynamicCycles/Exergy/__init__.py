"""Analyse exergetique -- ou l'energie se degrade, et de combien.

Le reste de la bibliotheque repond au premier principe : combien d'energie
passe. Ce module repond au second : combien de TRAVAIL cette energie peut
encore fournir, et ou ce potentiel est detruit. Deux composants qui bouclent
parfaitement leur bilan enthalpique peuvent detruire des quantites tres
differentes d'exergie -- c'est ce que le rendement energetique ne dit pas.

Guide rapide
------------

Grandeurs de flux (Exergy.py) :
- Environment              etat mort (T0, P0) -- a partager par toute l'etude
- specific_exergy          eps_ph d'un etat (J/kg)         Kotas eq. 2.9
- exergy_components        scission (thermique, pression)  Kotas p.109
- stream_exergy            flux d'exergie d'un FluidPort   Kotas eq. 3.10
- exergy_of_heat           exergie d'une chaleur           Kotas eq. 3.12
- carnot_factor            (T - T0)/T
- irreversibility_gouy_stodola   I = T0.S_gen

Bilans (ExergyBalance.py) :
- ControlRegion            bilan d'un composant, I et psi   Kotas eq. 3.9/3.38
- PlantExergyAnalysis      bilan d'installation, diagramme  Kotas eq. 3.42/3.43

Exemple
-------
>>> from ThermodynamicCycles.Exergy import Environment, ControlRegion
>>> env = Environment(T0=283.15)          # ambiance a 10 degC
>>> cr = ControlRegion('compresseur', env)
>>> cr.add_inlet(comp.Inlet)
>>> cr.add_outlet(comp.Outlet)
>>> cr.add_work_input(comp.P_ext, 'arbre')
>>> cr.set_product(['in', 'out']).calculate()   # la hausse d'exergie du gaz
>>> cr.I, cr.psi
(1832.4, 0.512)

Deux avertissements portes par le code lui-meme
-----------------------------------------------
1. psi n'est pas calculable sans declarer la sortie utile. Ce n'est pas une
   contrainte d'implementation : Kotas p.73 en fait une decision du
   concepteur, et p.112 rappelle qu'un procede purement dissipatif n'a
   simplement pas de rendement rationnel.
2. Seule l'exergie PHYSIQUE est calculee. Tout composant qui change la
   composition du fluide (combustion, reformage, electrolyse) exige en plus
   un terme d'exergie chimique, a apporter explicitement par
   ControlRegion.add_exergy_term() avec sa source.
"""

from ThermodynamicCycles.Exergy.Exergy import (
    DEFAULT_T0,
    DEFAULT_P0,
    DeadStateError,
    Environment,
    carnot_factor,
    exergy_components,
    exergy_function,
    exergy_of_heat,
    irreversibility_gouy_stodola,
    specific_exergy,
    stream_exergy,
)
from ThermodynamicCycles.Exergy.ExergyBalance import (
    ControlRegion,
    ExergyBalanceError,
    PlantExergyAnalysis,
)

__all__ = [
    'DEFAULT_T0',
    'DEFAULT_P0',
    'DeadStateError',
    'Environment',
    'ControlRegion',
    'ExergyBalanceError',
    'PlantExergyAnalysis',
    'carnot_factor',
    'exergy_components',
    'exergy_function',
    'exergy_of_heat',
    'irreversibility_gouy_stodola',
    'specific_exergy',
    'stream_exergy',
]
