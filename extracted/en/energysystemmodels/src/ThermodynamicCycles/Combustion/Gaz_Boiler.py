"""Gaz_Boiler -- EBAUCHE de chaudiere gaz : le calcul est REFUSE, explicitement.

Etat au 28/09/2026 : ce modele n'a jamais calcule ni combustion ni sortie d'eau.
Son `calculate()` lisait la temperature de l'air comburant et s'arretait la :
`Outlet.T` et `Outlet.F` restaient a None, la propagation d'un schema s'arretait
en silence, et le `df` ne contenait que deux lignes sur l'air. Il importait en
outre `thermochem` (`burcat`, `combustion`) sans s'en servir.

Une ebauche silencieuse contredit l'invariant n. 2 du projet (jamais de
retombee silencieuse) : `calculate()` leve donc desormais
`NotImplementedError`, avec les modeles a utiliser a la place :

* `ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X.NG_Boiler_Efficiency`
  -- rendement
  de chaudiere gaz naturel par la methode des pertes (EN 12952-15 / 12953-11) ;
* `ThermodynamicCycles.Combustion.NG_Heating_Value.NG_Heating_Value` -- PCI/PCS d'un gaz naturel
  a partir de sa composition.

Les ports sont conserves pour ne pas casser le code qui construit l'objet.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort


class Object:
    def __init__(self):
        self.Timestamp = None
        self.air_Inlet = FluidPort()
        self.air_Inlet.fluid = "air"
        self.Inlet = FluidPort()
        self.Inlet.fluid = "water"
        self.Outlet = FluidPort()
        self.Outlet.fluid = "water"
        self.df = None

    def calculate(self):
        raise NotImplementedError(
            "Gaz_Boiler est une ebauche : ni la combustion ni la sortie d'eau "
            "ne sont modelisees (Outlet.T et Outlet.F resteraient a None). "
            "Utiliser NG_Boiler_Efficiency_EN1295X.NG_Boiler_Efficiency "
            "(rendement par la methode des pertes) et "
            "NG_Heating_Value.NG_Heating_Value (PCI/PCS), du paquet "
            "ThermodynamicCycles.Combustion, puis "
            "poser le bilan eau Q = rendement x debit_gaz x PCI."
        )
