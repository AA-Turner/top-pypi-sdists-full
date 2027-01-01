"""Catalogue des modeles d'echangeurs thermiques HEX.

Guide rapide d'utilisation:

Modeles de bilan/consigne:
- SingleStreamSetpointHEX (alias: SingleStreamBalanceSetpointHEX)
- TwoStreamEffectivenessNTUHEX
- TwoStreamDiscretizedCounterflowHEX
- TwoStreamPinchBalanceHEX (debits donnes + pincement, bilan enthalpique)

Modeles de dimensionnement (surface/UA/equipement):
- SingleStreamWallTemperatureHEX (alias: SingleStreamSurfaceDesignHEX)
- TwoStreamLMTDInverseDesignHEX
- TwoStreamPinchConstrainedDesignHEX
- AirCoolerDesignHEX

Le coeur unifie TwoStreamSteadyHEX couvre les anciens modes NUT, DTLM inverse
et pinch design via ses alias explicites.

Dimensionnement d'un echangeur a calandre (methode de Kern) :
- EchangeurCalandreDesignHEX (alias: ShellAndTubeDesignHEX) : la GEOMETRIE
  donne le UA, la puissance, les sorties et les deux pertes de charge

Condensation en calandre (correlations publiees, cf. HeatTransfer.FlowCondensation) :
- CondensationCalandreDesign : reprend la geometrie ci-dessus mais remplace le
  h monophasique cote calandre par une correlation de condensation : autour d'un
  faisceau ('faisceau_kern', Kakac 2020) ou en tube (Shah 2009, Cavallini 2006,
  hors de leur configuration : avertissement). Mesure du
  2026-11-28 : h de condensation 7,4 fois superieur au monophasique sur
  R-134a a 40 degC -- un condenseur dimensionne par Kern sort trop grand.
"""

from . import TwoStreamSteadyHEX
from . import SingleStreamBalanceSetpointHEX as _single_stream_balance_setpoint_module
from . import SingleStreamSurfaceDesignHEX as _single_stream_surface_design_module
from . import TwoStreamDiscretizedCounterflowHEX as _two_stream_discretized_module
from . import AirCoolerDesignHEX as _aircooler_design_module
from . import ShellAndTubeDesignHEX as _shell_and_tube_design_module

#: Dimensionnement a calandre (methode de Kern) : la geometrie donne le UA et
#: les deux pertes de charge, contrairement a tout le reste du catalogue.
EchangeurCalandreDesignHEX = _shell_and_tube_design_module.EchangeurCalandreDesignHEX
ShellAndTubeDesignHEX = _shell_and_tube_design_module.EchangeurCalandreDesignHEX

# Alias explicites recommandes
SingleStreamSetpointHEX = _single_stream_balance_setpoint_module.SingleStreamSetpointHEX
SingleStreamBalanceSetpointHEX = _single_stream_balance_setpoint_module.SingleStreamBalanceSetpointHEX
SingleStreamWallTemperatureHEX = _single_stream_surface_design_module.SingleStreamWallTemperatureHEX
SingleStreamSurfaceDesignHEX = _single_stream_surface_design_module.SingleStreamSurfaceDesignHEX
TwoStreamDiscretizedCounterflowHEX = _two_stream_discretized_module.TwoStreamDiscretizedCounterflowHEX
AirCoolerDesignHEX = _aircooler_design_module.AirCoolerDesignHEX
UnifiedTwoStreamSteadyHEX = TwoStreamSteadyHEX.TwoStreamSteadyHEX


class TwoStreamEffectivenessNTUHEX(TwoStreamSteadyHEX.TwoStreamSteadyHEX):
	def __init__(self):
		super().__init__(mode="ntu")


class TwoStreamLMTDInverseDesignHEX(TwoStreamSteadyHEX.TwoStreamSteadyHEX):
	"""Sorties imposées -> UA par la DTLM à contre-courant (flux 1 = flux CHAUD).

	VALIDATION (09/12/2026, VA91) : Çengel & Ghajar, *Heat and Mass Transfer*
	5e éd. SI (2015), Example 11-4 p. 668-669 (relu) : eau géothermale 2 kg/s
	160 -> 125 °C (flux 1), eau 20 -> 80 °C (flux 2, débit déduit), U = 640
	W/(m² K). DTLM 91,93 K pour 91,9 ; débit d'eau déduit 1,196 kg/s pour 1,2 ;
	A = UA/U = 5,102 m² pour 5,12 (−0,35 %) et L = 108,3 m pour 109 : l'écart
	vient de la puissance, 300,2 kW sur les enthalpies CoolProp pour 301 avec le
	cp 4,31 kJ/(kg K) du livre. Test : test/ThermodynamicCycles/HEX/
	test_lmtd_inverse_cengel_11_4.py.
	"""
	def __init__(self):
		super().__init__(mode="lmtd_inverse")


class TwoStreamPinchConstrainedDesignHEX(TwoStreamSteadyHEX.TwoStreamSteadyHEX):
	"""Débits donnés, pincement imposé -> puissance maximale et surface (cp d'entrée).

	VALIDATION (09/12/2026, VA92) : Çengel & Ghajar, *Heat and Mass Transfer*
	5e éd. SI (2015), Example 11-4 p. 668-669 (relu) : eau géothermale 2 kg/s à
	160 °C, eau 1,2 kg/s à 20 °C, U = 640 W/(m² K) ; avec le pincement publié de
	80 K (bout chaud), Q 301,05 kW pour 301, A 5,110 m² pour 5,12 (−0,2 %), DTLM
	92,06 K pour 91,9 (cp pris à l'entrée, 4,34 kJ/(kg K) côté chaud contre 4,31
	dans le livre). Test : test/ThermodynamicCycles/HEX/test_pincement_cengel_11_3_11_4.py.

	LIMITES : fluides MONOPHASIQUES. Un flux qui change d'état est refusé depuis
	le 23/12/2026 (VB40 ; ammoniac 110 -> 35 °C condensant contre de l'eau :
	23 kW rendus pour 92, sans message) : employer `TwoStreamPinchBalanceHEX`.
	U <= 0 et pincement négatif sont refusés.
	"""
	def __init__(self):
		super().__init__(mode="pinch_design")


class TwoStreamPinchBalanceHEX(TwoStreamSteadyHEX.TwoStreamSteadyHEX):
	"""Bilan enthalpique sous pincement : debits donnes, changement de phase admis.

	VALIDATION (09/12/2026, VA92) : Çengel & Ghajar, *Heat and Mass Transfer*
	5e éd. SI (2015), Example 11-3 p. 667-668 (relu) : vapeur condensant à 30 °C
	contre eau de lac 14 -> 22 °C, U = 2 100 W/(m² K), A = 45 m². Débit d'eau
	déduit du Q publié (32,47 kg/s), pincement 8 K : Q 1 087,3 kW pour 1 087,
	sortie d'eau 22,000 °C, A 44,86 m² pour 45 (−0,3 % : DTLM exacte 11,54 K,
	arrondie à 11,5 dans le livre). Test : test/ThermodynamicCycles/HEX/
	test_pincement_cengel_11_3_11_4.py.

	VALIDATION (19/12/2026, VB96) : Meunier, Rivet et al., *Froid industriel*
	2e éd. (Dunod 2010), tableau 4.6 p. 138-140 : échangeur liquide-vapeur
	IDÉAL (pincement 0 K) d'un cycle R-134a -10/+40 °C : h1 - h6 = 43,19 kJ/kg
	pour 43,2, T4 = 9,66 °C pour 9,66 ; à pincement nul la surface vaut
	l'infini (A = inf, LMTD = 0), R-134a comme R-717. Test :
	test/ThermodynamicCycles/HEX/test_pincement_nul_meunier_4_6.py.

	PINCEMENT INTERNE (23/12/2026, VB40) : les points de rosée et de bulle des
	deux flux font partie du profil. Contrôle à la main (pas de cas publié) :
	ammoniac 0,1 kg/s 110 °C condensant à 35 °C, eau 1 kg/s à 15 °C, pincement
	3 K, 92,05 kW quel que soit `n_segments` ; `saturation_points = False` rend
	l'ancien profil (100,9 kW à 10 segments). U <= 0 et pincement négatif sont
	refusés. Test : test/Reference/test_vb40_60_64_corrections.py.
	"""
	def __init__(self):
		super().__init__(mode="pinch_balance")


__all__ = [
	"TwoStreamSteadyHEX",
	"SingleStreamBalanceSetpointHEX",
	"SingleStreamSurfaceDesignHEX",
	"TwoStreamDiscretizedCounterflowHEX",
	"SingleStreamSetpointHEX",
	"SingleStreamWallTemperatureHEX",
	"TwoStreamEffectivenessNTUHEX",
	"TwoStreamLMTDInverseDesignHEX",
	"TwoStreamPinchConstrainedDesignHEX",
	"TwoStreamPinchBalanceHEX",
	"AirCoolerDesignHEX",
	"UnifiedTwoStreamSteadyHEX",
	"EchangeurCalandreDesignHEX",
	"ShellAndTubeDesignHEX",
]
