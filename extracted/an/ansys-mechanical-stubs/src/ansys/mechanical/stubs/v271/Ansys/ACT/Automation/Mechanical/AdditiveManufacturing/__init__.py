"""AdditiveManufacturing module."""
from __future__ import annotations
import typing
if typing.TYPE_CHECKING:
    import Ansys


class IInterpolationMethod(object):

    pass

class InverseDistanceWeightedInterpolationMethod(object):

    @property
    def Power(self) -> typing.Optional[float]:
        """
        Power property.
        """
        return None

    @Power.setter
    def Power(self, value: typing.Optional[float]) -> None:
        """
        Power property.
        """
        pass

    def __init__(self) -> None:
        """
        __init__ method.
        """
        pass


class AMBuildSequenceStep(object):
    """
    
            An AM build sequence step contains properties such as step type (Heat or Dwell), step time, machine settings for the step, etc.
            
    """

    @property
    def StepNumber(self) -> typing.Optional[int]:
        """
        StepNumber property.
        """
        return None

    @StepNumber.setter
    def StepNumber(self, value: typing.Optional[int]) -> None:
        """
        StepNumber property.
        """
        pass

    @property
    def StepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildSequenceStepType]:
        """
        
             Gets or sets the build sequence step type.
            
             An exception is thrown if the step type is set on the first or last steps since these steps
             must be Heat and Dwell, respectively.
             
        """
        return None

    @StepType.setter
    def StepType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildSequenceStepType]) -> None:
        """
        
             Gets or sets the build sequence step type.
            
             An exception is thrown if the step type is set on the first or last steps since these steps
             must be Heat and Dwell, respectively.
             
        """
        pass

    @property
    def Geometry(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        
            Gets or sets the build sequence step geometry.
            
        """
        return None

    @Geometry.setter
    def Geometry(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        
            Gets or sets the build sequence step geometry.
            
        """
        pass

    @property
    def ActiveArea(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the build sequence active area.
            
             An exception is thrown if the supplied value is less than 0.
             
        """
        return None

    @ActiveArea.setter
    def ActiveArea(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the build sequence active area.
            
             An exception is thrown if the supplied value is less than 0.
             
        """
        pass

    @property
    def StepTime(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
             Gets or sets the build sequence step duration.
            
             An exception is thrown if the supplied value is less than or equal to 0.  An exception is also
             thrown if this is called with the StepTimeBasis equal to MachineSettings.
             
        """
        return None

    @StepTime.setter
    def StepTime(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
             Gets or sets the build sequence step duration.
            
             An exception is thrown if the supplied value is less than or equal to 0.  An exception is also
             thrown if this is called with the StepTimeBasis equal to MachineSettings.
             
        """
        pass

    @property
    def StepTimeBasis(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildSequenceStepTimeBasis]:
        """
        
             Gets or sets the build sequence step time basis.
            
             All build sequence steps require a StepTimeBasis. The default is AMBuildSequenceStepTimeBasis.Time
             
        """
        return None

    @StepTimeBasis.setter
    def StepTimeBasis(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildSequenceStepTimeBasis]) -> None:
        """
        
             Gets or sets the build sequence step time basis.
            
             All build sequence steps require a StepTimeBasis. The default is AMBuildSequenceStepTimeBasis.Time
             
        """
        pass

    @property
    def StepTimeVolumeAdjustment(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildSequenceStepTimeVolumeAdjustment]:
        """
        
            Gets or sets the build sequence step time volume adjustment.
            
        """
        return None

    @StepTimeVolumeAdjustment.setter
    def StepTimeVolumeAdjustment(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildSequenceStepTimeVolumeAdjustment]) -> None:
        """
        
            Gets or sets the build sequence step time volume adjustment.
            
        """
        pass

    @property
    def DepositionThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
             Gets or sets the build sequence step deposition thickness.
            
             An exception is thrown if the value is less than or equal to 0. An exception
             is also thrown if the following is not satisfied:
            
             StepTimeBasis property = Time (with StepTimeVolumeAdjustment = Modified).
             StepTimeBasis property = Layer.
             StepTimeBasis property = Area (with StepTimeVolumeAdjustment = True or Modified).
             StepTimeBasis property = Volume (with StepTimeVolumeAdjustment = Modified).
             StepTimeBasis property = MachineSettings.
             
        """
        return None

    @DepositionThickness.setter
    def DepositionThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
             Gets or sets the build sequence step deposition thickness.
            
             An exception is thrown if the value is less than or equal to 0. An exception
             is also thrown if the following is not satisfied:
            
             StepTimeBasis property = Time (with StepTimeVolumeAdjustment = Modified).
             StepTimeBasis property = Layer.
             StepTimeBasis property = Area (with StepTimeVolumeAdjustment = True or Modified).
             StepTimeBasis property = Volume (with StepTimeVolumeAdjustment = Modified).
             StepTimeBasis property = MachineSettings.
             
        """
        pass

    @property
    def HatchSpacing(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        >Gets or sets the build sequence step hatch spacing.
            
             An exception is thrown if the value is less than or equal to 0. An exception is also
             thrown if the StepTimeBasis property is not MachineSettings.
             
        """
        return None

    @HatchSpacing.setter
    def HatchSpacing(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        >Gets or sets the build sequence step hatch spacing.
            
             An exception is thrown if the value is less than or equal to 0. An exception is also
             thrown if the StepTimeBasis property is not MachineSettings.
             
        """
        pass

    @property
    def ScanSpeed(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the build sequence step scan speed.
            
             An exception is thrown if the value is less than or equal to 0. An exception is also
             thrown if the StepTimeBasis property is not MachineSettings.
             
        """
        return None

    @ScanSpeed.setter
    def ScanSpeed(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the build sequence step scan speed.
            
             An exception is thrown if the value is less than or equal to 0. An exception is also
             thrown if the StepTimeBasis property is not MachineSettings.
             
        """
        pass

    @property
    def BeamPower(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the build sequence step beam power.
            
             An exception is thrown if the value is less than or equal to 0. An exception is also
             thrown if the HeatingMethod property is not Power or the StepType is not Heat.
             
        """
        return None

    @BeamPower.setter
    def BeamPower(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the build sequence step beam power.
            
             An exception is thrown if the value is less than or equal to 0. An exception is also
             thrown if the HeatingMethod property is not Power or the StepType is not Heat.
             
        """
        pass

    @property
    def Absorptivity(self) -> typing.Optional[float]:
        """
        Gets or sets the build sequence step absorptivity.
            
             An exception is thrown if the current step type is not Heat. An exception is also thrown
             if the HeatingMethod property is not Power. An exception is also thrown if the value is
             less than 0 or greater than 1.
             
        """
        return None

    @Absorptivity.setter
    def Absorptivity(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the build sequence step absorptivity.
            
             An exception is thrown if the current step type is not Heat. An exception is also thrown
             if the HeatingMethod property is not Power. An exception is also thrown if the value is
             less than 0 or greater than 1.
             
        """
        pass

    @property
    def HeatingTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the build sequence step heating temperature.
            
             An exception is thrown if the current heat step type is not Heat. An exception is thrown if the
             HeatingMethod property is not Temperature. An exception is also thrown if the value is less than 0.
             
        """
        return None

    @HeatingTemperature.setter
    def HeatingTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the build sequence step heating temperature.
            
             An exception is thrown if the current heat step type is not Heat. An exception is thrown if the
             HeatingMethod property is not Temperature. An exception is also thrown if the value is less than 0.
             
        """
        pass

    @property
    def HeatingMethod(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingMethod]:
        """
        Gets or sets the build sequence step heating method.
            
             An exception is thrown if the current heat step type is not Heat.  An exception
             is also thrown if the value is not AMHeatingMethod.Power or AMHeatingMethod.Temperature.
             
        """
        return None

    @HeatingMethod.setter
    def HeatingMethod(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingMethod]) -> None:
        """
        Gets or sets the build sequence step heating method.
            
             An exception is thrown if the current heat step type is not Heat.  An exception
             is also thrown if the value is not AMHeatingMethod.Power or AMHeatingMethod.Temperature.
             
        """
        pass

    def __init__(self, amProcessSettings: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSettingsAuto, stepNumber: int) -> None:
        """
        __init__ method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass

    def __repr(self) -> str:
        """
        __repr method.
        """
        pass


class AMBuildSequence(object):
    """
    
             An AM build sequence contains a minimum of two steps - a heating step followed by a dwell step.
            
             All sequences must begin with a heat step and end with a dwell step.
             
    """

    @property
    def NumberOfSteps(self) -> typing.Optional[int]:
        """
        
             Gets or sets the number of steps in the build sequence. [Default = 2, Minimum = 2, Maximum = 31]
            
             An exception is thrown if the EnableBuildSequence property is not True. An exception is also thrown
             if the value is less than 2 or greater than 31.
             
        """
        return None

    @NumberOfSteps.setter
    def NumberOfSteps(self, value: typing.Optional[int]) -> None:
        """
        
             Gets or sets the number of steps in the build sequence. [Default = 2, Minimum = 2, Maximum = 31]
            
             An exception is thrown if the EnableBuildSequence property is not True. An exception is also thrown
             if the value is less than 2 or greater than 31.
             
        """
        pass

    @property
    def CombineSteps(self) -> typing.Optional[bool]:
        """
        
             Gets or sets the Combine Sequence Steps flag. [Default = False]
            
             An exception is thrown if the EnableBuildSequence property is not True.
             
        """
        return None

    @CombineSteps.setter
    def CombineSteps(self, value: typing.Optional[bool]) -> None:
        """
        
             Gets or sets the Combine Sequence Steps flag. [Default = False]
            
             An exception is thrown if the EnableBuildSequence property is not True.
             
        """
        pass

    @property
    def CombinedDurationType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingDurationType]:
        """
        
             Gets or sets the combined heating duration type.  [Default = ScanTime]
            
             An exception is thrown if the EnableBuildSequence property is not True.
             
        """
        return None

    @CombinedDurationType.setter
    def CombinedDurationType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingDurationType]) -> None:
        """
        
             Gets or sets the combined heating duration type.  [Default = ScanTime]
            
             An exception is thrown if the EnableBuildSequence property is not True.
             
        """
        pass

    def __init__(self, amProcessSettings: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSettingsAuto) -> None:
        """
        __init__ method.
        """
        pass

    def GetStep(self, stepNumber: int) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMBuildSequenceStep:
        """
        Gets the build sequence step at the 1-based step number.
            
             An exception is thrown if the stepNumber is less than 1 or greater than the number of steps. An exception is
             also thrown if the EnableBuildSequence property is not True.
             
        """
        pass


class AMBuildSettings(object):
    """
    Defines a AMBuildSettings.
    """

    @property
    def HeatingMethod(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingMethod]:
        """
        Gets or sets the HeatingMethod.
        """
        return None

    @HeatingMethod.setter
    def HeatingMethod(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingMethod]) -> None:
        """
        Gets or sets the HeatingMethod.
        """
        pass

    @property
    def LayerHeightType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMLayerHeightType]:
        """
        
            LayerHeightType - Get/Sets the layer height type.
            
        """
        return None

    @LayerHeightType.setter
    def LayerHeightType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMLayerHeightType]) -> None:
        """
        
            LayerHeightType - Get/Sets the layer height type.
            
        """
        pass

    @property
    def ThermalStrainMaterialModel(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMThermalStrainMaterialModel]:
        """
        Gets or sets the MachineLearningModel using the deprecated ThermalStrainMaterialModel methods.
        """
        return None

    @ThermalStrainMaterialModel.setter
    def ThermalStrainMaterialModel(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMThermalStrainMaterialModel]) -> None:
        """
        Gets or sets the MachineLearningModel using the deprecated ThermalStrainMaterialModel methods.
        """
        pass

    @property
    def GeneratedStartLayerAngle(self) -> typing.Optional[typing.Any]:
        """
        
             Gets or sets the generated start layer angle.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than 0 or greater than 180 degrees.
             
        """
        return None

    @GeneratedStartLayerAngle.setter
    def GeneratedStartLayerAngle(self, value: typing.Optional[typing.Any]) -> None:
        """
        
             Gets or sets the generated start layer angle.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than 0 or greater than 180 degrees.
             
        """
        pass

    @property
    def GeneratedLayerRotationAngle(self) -> typing.Optional[typing.Any]:
        """
        
             Gets or sets the generated layer rotation angle.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than 0 or greater than 180 degrees.
             
        """
        return None

    @GeneratedLayerRotationAngle.setter
    def GeneratedLayerRotationAngle(self, value: typing.Optional[typing.Any]) -> None:
        """
        
             Gets or sets the generated layer rotation angle.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than 0 or greater than 180 degrees.
             
        """
        pass

    @property
    def ScanStripeWidth(self) -> typing.Optional[typing.Any]:
        """
        
             Gets or sets the scan stripe width.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than 0 with inherent strain disabled.
            
             An exception will be thrown if the value is less than 0.001 or greater than 0.1 meters
             when inherent strain is enabled and the inherent strain definition is Thermal Strain.
             
        """
        return None

    @ScanStripeWidth.setter
    def ScanStripeWidth(self, value: typing.Optional[typing.Any]) -> None:
        """
        
             Gets or sets the scan stripe width.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than 0 with inherent strain disabled.
            
             An exception will be thrown if the value is less than 0.001 or greater than 0.1 meters
             when inherent strain is enabled and the inherent strain definition is Thermal Strain.
             
        """
        pass

    @property
    def BeamDiameter(self) -> typing.Optional[typing.Any]:
        """
        
             Gets or sets the beam diameter.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than or equal to 0 with inherent strain disabled.
            
             An exception will be thrown if the value is less than 0.00002 or greater than 0.00014 meters when
             inherent strain is enabled and the inherent strain definition is Thermal Strain.
             
        """
        return None

    @BeamDiameter.setter
    def BeamDiameter(self, value: typing.Optional[typing.Any]) -> None:
        """
        
             Gets or sets the beam diameter.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception will be thrown if the value is less than or equal to 0 with inherent strain disabled.
            
             An exception will be thrown if the value is less than 0.00002 or greater than 0.00014 meters when
             inherent strain is enabled and the inherent strain definition is Thermal Strain.
             
        """
        pass

    @property
    def BeamPower(self) -> typing.Optional[typing.Any]:
        """
        
             Gets or sets the beam power.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception  will be thrown if the value is less than or equal to 0 with inherent strain disabled.
            
             An exception  will be thrown if the value is less than 50 or greater than 700 watts when
             inherent strain is enabled and the inherent strain definition is Thermal Strain.
             
        """
        return None

    @BeamPower.setter
    def BeamPower(self, value: typing.Optional[typing.Any]) -> None:
        """
        
             Gets or sets the beam power.
            
             The type for the setter can be either double or Quantity.
             Support for double is deprecated and will be removed in a future release.
             The type returned by the getter is a Quantity.
            
             An exception will be thrown for unsupported types.
            
             An exception  will be thrown if the value is less than or equal to 0 with inherent strain disabled.
            
             An exception  will be thrown if the value is less than 50 or greater than 700 watts when
             inherent strain is enabled and the inherent strain definition is Thermal Strain.
             
        """
        pass

    @property
    def StrainScalingFactor(self) -> typing.Optional[typing.Any]:
        """
        Gets or sets the StrainScalingFactor.
        """
        return None

    @StrainScalingFactor.setter
    def StrainScalingFactor(self, value: typing.Optional[typing.Any]) -> None:
        """
        Gets or sets the StrainScalingFactor.
        """
        pass

    @property
    def StrainScalingFactorX(self) -> typing.Optional[typing.Any]:
        """
        Gets or sets the StrainScalingFactorX.
        """
        return None

    @StrainScalingFactorX.setter
    def StrainScalingFactorX(self, value: typing.Optional[typing.Any]) -> None:
        """
        Gets or sets the StrainScalingFactorX.
        """
        pass

    @property
    def StrainScalingFactorY(self) -> typing.Optional[typing.Any]:
        """
        Gets or sets the StrainScalingFactorY.
        """
        return None

    @StrainScalingFactorY.setter
    def StrainScalingFactorY(self, value: typing.Optional[typing.Any]) -> None:
        """
        Gets or sets the StrainScalingFactorY.
        """
        pass

    @property
    def StrainScalingFactorZ(self) -> typing.Optional[typing.Any]:
        """
        Gets or sets the StrainScalingFactorZ.
        """
        return None

    @StrainScalingFactorZ.setter
    def StrainScalingFactorZ(self, value: typing.Optional[typing.Any]) -> None:
        """
        Gets or sets the StrainScalingFactorZ.
        """
        pass

    @property
    def StrainScalingFactorInterpolationMethod(self) -> typing.Optional[typing.Any]:
        """
        StrainScalingFactorInterpolationMethod property.
        """
        return None

    @StrainScalingFactorInterpolationMethod.setter
    def StrainScalingFactorInterpolationMethod(self, value: typing.Optional[typing.Any]) -> None:
        """
        StrainScalingFactorInterpolationMethod property.
        """
        pass

    @property
    def StrainScalingFactorXInterpolationMethod(self) -> typing.Optional[typing.Any]:
        """
        StrainScalingFactorXInterpolationMethod property.
        """
        return None

    @StrainScalingFactorXInterpolationMethod.setter
    def StrainScalingFactorXInterpolationMethod(self, value: typing.Optional[typing.Any]) -> None:
        """
        StrainScalingFactorXInterpolationMethod property.
        """
        pass

    @property
    def StrainScalingFactorYInterpolationMethod(self) -> typing.Optional[typing.Any]:
        """
        StrainScalingFactorYInterpolationMethod property.
        """
        return None

    @StrainScalingFactorYInterpolationMethod.setter
    def StrainScalingFactorYInterpolationMethod(self, value: typing.Optional[typing.Any]) -> None:
        """
        StrainScalingFactorYInterpolationMethod property.
        """
        pass

    @property
    def StrainScalingFactorZInterpolationMethod(self) -> typing.Optional[typing.Any]:
        """
        StrainScalingFactorZInterpolationMethod property.
        """
        return None

    @StrainScalingFactorZInterpolationMethod.setter
    def StrainScalingFactorZInterpolationMethod(self, value: typing.Optional[typing.Any]) -> None:
        """
        StrainScalingFactorZInterpolationMethod property.
        """
        pass

    @property
    def BuildUseRadiationBC(self) -> typing.Optional[bool]:
        """
        
             Gets or sets whether to use the radiation boundary condition during the build phase.
            
        """
        return None

    @BuildUseRadiationBC.setter
    def BuildUseRadiationBC(self, value: typing.Optional[bool]) -> None:
        """
        
             Gets or sets whether to use the radiation boundary condition during the build phase.
            
        """
        pass

    @property
    def CooldownUseRadiationBC(self) -> typing.Optional[bool]:
        """
        
            Gets or sets whether to use the radiation boundary condition during the cool down phase.
            
        """
        return None

    @CooldownUseRadiationBC.setter
    def CooldownUseRadiationBC(self, value: typing.Optional[bool]) -> None:
        """
        
            Gets or sets whether to use the radiation boundary condition during the cool down phase.
            
        """
        pass

    @property
    def BuildRadiationEmissivity(self) -> typing.Optional[float]:
        """
        Gets or sets the radiation emissivity for the build phase. If the input value is outside the accepted range of 0–1,
            an ArgumentOutOfRangeException is thrown. An InvalidOperationException is also thrown if BuildUseRadiationBC is set to false. 
        """
        return None

    @BuildRadiationEmissivity.setter
    def BuildRadiationEmissivity(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the radiation emissivity for the build phase. If the input value is outside the accepted range of 0–1,
            an ArgumentOutOfRangeException is thrown. An InvalidOperationException is also thrown if BuildUseRadiationBC is set to false. 
        """
        pass

    @property
    def CooldownRadiationEmissivity(self) -> typing.Optional[float]:
        """
        Gets or sets the radiation emissivity for the cool down phase. If the input value is outside the accepted range of 0–1,
            an ArgumentOutOfRangeException is thrown. An InvalidOperationException is also thrown if CooldownUseRadiationBC is set to false. 
        """
        return None

    @CooldownRadiationEmissivity.setter
    def CooldownRadiationEmissivity(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the radiation emissivity for the cool down phase. If the input value is outside the accepted range of 0–1,
            an ArgumentOutOfRangeException is thrown. An InvalidOperationException is also thrown if CooldownUseRadiationBC is set to false. 
        """
        pass

    @property
    def BuildSequence(self) -> typing.Optional[Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMBuildSequence]:
        """
        Gets the build sequence. An exception is thrown if the EnableBuildSequence property is False. 
        """
        return None

    @property
    def ProcessTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the temperature of the feed material as it is exiting the nozzle—usually melting temperature or above. This value automatically defaults to the build material's melting temperature (or 1000 °C if the melting temperature is not defined). Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        return None

    @ProcessTemperature.setter
    def ProcessTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the temperature of the feed material as it is exiting the nozzle—usually melting temperature or above. This value automatically defaults to the build material's melting temperature (or 1000 °C if the melting temperature is not defined). Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        pass

    @property
    def DEDClusterCoolingTimeRatio(self) -> typing.Optional[float]:
        """
        
            Gets or sets the ratio defining the cooling portion of total cluster time. Lower values shorten cooling and lengthen effective heating, increasing temperature spikes. A value of 0.8 means ~20 % of cluster time is heating and ~80 % is cooling. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than or equal to 0, or greater than 1.
            
        """
        return None

    @DEDClusterCoolingTimeRatio.setter
    def DEDClusterCoolingTimeRatio(self, value: typing.Optional[float]) -> None:
        """
        
            Gets or sets the ratio defining the cooling portion of total cluster time. Lower values shorten cooling and lengthen effective heating, increasing temperature spikes. A value of 0.8 means ~20 % of cluster time is heating and ~80 % is cooling. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than or equal to 0, or greater than 1.
            
        """
        pass

    @property
    def DEDBuildGasConvectionCoefficientPart(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the convection coefficient from build surfaces to chamber gas during printing. Automatically applied to each activated cluster. Low values approximate adiabatic conditions; higher values increase cooling, especially important for bulky structures. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        return None

    @DEDBuildGasConvectionCoefficientPart.setter
    def DEDBuildGasConvectionCoefficientPart(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the convection coefficient from build surfaces to chamber gas during printing. Automatically applied to each activated cluster. Low values approximate adiabatic conditions; higher values increase cooling, especially important for bulky structures. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        pass

    @property
    def DEDBuildGasConvectionCoefficientBase(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the convection coefficient from base plate outer surfaces to chamber gas during printing. Controls how strongly the base plate acts as a heat sink. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        return None

    @DEDBuildGasConvectionCoefficientBase.setter
    def DEDBuildGasConvectionCoefficientBase(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the convection coefficient from base plate outer surfaces to chamber gas during printing. Controls how strongly the base plate acts as a heat sink. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        pass

    @property
    def DEDCooldownGasConvectionCoefficientPart(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the convection coefficient from build surfaces to chamber gas during cooldown. Higher values increase cooling after deposition stops; very low values can nearly disable convection for sensitivity studies. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        return None

    @DEDCooldownGasConvectionCoefficientPart.setter
    def DEDCooldownGasConvectionCoefficientPart(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the convection coefficient from build surfaces to chamber gas during cooldown. Higher values increase cooling after deposition stops; very low values can nearly disable convection for sensitivity studies. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        pass

    @property
    def DEDCooldownGasConvectionCoefficientBase(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the convection coefficient from base plate surfaces to chamber gas during cooldown. Governs how quickly the base plate returns to ambient conditions. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        return None

    @DEDCooldownGasConvectionCoefficientBase.setter
    def DEDCooldownGasConvectionCoefficientBase(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the convection coefficient from base plate surfaces to chamber gas during cooldown. Governs how quickly the base plate returns to ambient conditions. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition or if the supplied value is less than 0.
            
        """
        pass

    @property
    def DEDBuildRadiationEmissivityPart(self) -> typing.Optional[float]:
        """
        
            Gets or sets the emissivity of build surfaces during build. Higher values increase radiative heat loss from the printed part. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        return None

    @DEDBuildRadiationEmissivityPart.setter
    def DEDBuildRadiationEmissivityPart(self, value: typing.Optional[float]) -> None:
        """
        
            Gets or sets the emissivity of build surfaces during build. Higher values increase radiative heat loss from the printed part. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        pass

    @property
    def DEDBuildRadiationEmissivityBase(self) -> typing.Optional[float]:
        """
        
            Gets or sets the emissivity of base plate surfaces during build. Changes how strongly the base plate exchanges heat radiatively with the environment. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        return None

    @DEDBuildRadiationEmissivityBase.setter
    def DEDBuildRadiationEmissivityBase(self, value: typing.Optional[float]) -> None:
        """
        
            Gets or sets the emissivity of base plate surfaces during build. Changes how strongly the base plate exchanges heat radiatively with the environment. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        pass

    @property
    def DEDCooldownRadiationEmissivityPart(self) -> typing.Optional[float]:
        """
        
            Gets or sets the emissivity of build surfaces during cooldown. Higher values increase radiative heat loss from the printed part. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        return None

    @DEDCooldownRadiationEmissivityPart.setter
    def DEDCooldownRadiationEmissivityPart(self, value: typing.Optional[float]) -> None:
        """
        
            Gets or sets the emissivity of build surfaces during cooldown. Higher values increase radiative heat loss from the printed part. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        pass

    @property
    def DEDCooldownRadiationEmissivityBase(self) -> typing.Optional[float]:
        """
        
            Gets or sets the emissivity of base plate surfaces during cooldown. Changes how strongly the base plate exchanges heat radiatively with the environment. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        return None

    @DEDCooldownRadiationEmissivityBase.setter
    def DEDCooldownRadiationEmissivityBase(self, value: typing.Optional[float]) -> None:
        """
        
            Gets or sets the emissivity of base plate surfaces during cooldown. Changes how strongly the base plate exchanges heat radiatively with the environment. An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than 0, or greater than 1.
            
        """
        pass

    @property
    def DEDMaterialDepositionRate(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the material feed rate in volume per time unit determined by layer thickness × weld width × deposition speed. Along with Cluster Volume, it defines cluster time (volume ÷ deposition rate). An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than or equal to 0.
            
        """
        return None

    @DEDMaterialDepositionRate.setter
    def DEDMaterialDepositionRate(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the material feed rate in volume per time unit determined by layer thickness × weld width × deposition speed. Along with Cluster Volume, it defines cluster time (volume ÷ deposition rate). An exception is thrown if the AMProcessType property is not DirectedEnergyDeposition. An exception is also thrown if the supplied value is less than or equal to 0.
            
        """
        pass

    @property
    def InterpassCoolingTargetTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the temperature that a layer must cool to before the next layer begins. Available when the interpass cooling method is set to TemperatureBased. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        return None

    @InterpassCoolingTargetTemperature.setter
    def InterpassCoolingTargetTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the temperature that a layer must cool to before the next layer begins. Available when the interpass cooling method is set to TemperatureBased. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        pass

    @property
    def InterpassCoolingTimeStepSize(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the time increment between repeated thermal solves while cooling a layer in TemperatureBased interpass cooling method. Smaller values give finer control but require more solves. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0.
            
        """
        return None

    @InterpassCoolingTimeStepSize.setter
    def InterpassCoolingTimeStepSize(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the time increment between repeated thermal solves while cooling a layer in TemperatureBased interpass cooling method. Smaller values give finer control but require more solves. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0.
            
        """
        pass

    @property
    def InterpassCoolingMaxIterationNumLayer(self) -> typing.Optional[int]:
        """
        
            Gets or sets the upper limit on the number of cooling iterations per layer when using TemperatureBased interpass cooling method. Default is 5. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than 1.
            
        """
        return None

    @InterpassCoolingMaxIterationNumLayer.setter
    def InterpassCoolingMaxIterationNumLayer(self, value: typing.Optional[int]) -> None:
        """
        
            Gets or sets the upper limit on the number of cooling iterations per layer when using TemperatureBased interpass cooling method. Default is 5. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than 1.
            
        """
        pass

    @property
    def InterpassCoolingConvergenceThreshold(self) -> typing.Optional[float]:
        """
        
            Gets or sets the maximum allowed percent change in the layer’s maximum temperature between iterations. Cooling is considered converged when the change is less than or equal to this value. Default is 0.1 (10%). Available when the interpass cooling method is set to TemperatureBased. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than 0, or greater than 1.
            
        """
        return None

    @InterpassCoolingConvergenceThreshold.setter
    def InterpassCoolingConvergenceThreshold(self, value: typing.Optional[float]) -> None:
        """
        
            Gets or sets the maximum allowed percent change in the layer’s maximum temperature between iterations. Cooling is considered converged when the change is less than or equal to this value. Default is 0.1 (10%). Available when the interpass cooling method is set to TemperatureBased. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than 0, or greater than 1.
            
        """
        pass

    @property
    def BuildRoomTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the ambient gas temperature in the chamber during printing. Used as the ambient reference for convection and radiation on all active clusters and base surfaces during the build. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        return None

    @BuildRoomTemperature.setter
    def BuildRoomTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the ambient gas temperature in the chamber during printing. Used as the ambient reference for convection and radiation on all active clusters and base surfaces during the build. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        pass

    @property
    def RoomTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the RoomTemperature.
        """
        return None

    @RoomTemperature.setter
    def RoomTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the RoomTemperature.
        """
        pass

    @property
    def CooldownRoomTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the ambient gas temperature in the chamber during cooldown. Used as the ambient reference for convection and radiation on all active clusters and base surfaces during the build. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        return None

    @CooldownRoomTemperature.setter
    def CooldownRoomTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the ambient gas temperature in the chamber during cooldown. Used as the ambient reference for convection and radiation on all active clusters and base surfaces during the build. An exception is thrown if the supplied value is less than or equal to 0 °C.
            
        """
        pass

    @property
    def CooldownTime(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the duration of the cooldown process. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than 0.
            
        """
        return None

    @CooldownTime.setter
    def CooldownTime(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the duration of the cooldown process. Applicable only when AMProcessType property is DirectedEnergyDeposition. An exception is thrown if the supplied value is less than 0.
            
        """
        pass

    @property
    def PreheatTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets or sets the preheat temperature on the build plate. An exception is thrown if the supplied value is less than or equal to 0 °C. 
            
            When AdditiveProcess is PowderBedFusion, it sets the value of the starting temperature of the build plate. 
            
            When AdditiveProcess is DirectedEnergyDeposition and PreheatDuringPrinting is On, this temperature is prescribed on the scoped geometry as a boundary condition. 
            
        """
        return None

    @PreheatTemperature.setter
    def PreheatTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Gets or sets the preheat temperature on the build plate. An exception is thrown if the supplied value is less than or equal to 0 °C. 
            
            When AdditiveProcess is PowderBedFusion, it sets the value of the starting temperature of the build plate. 
            
            When AdditiveProcess is DirectedEnergyDeposition and PreheatDuringPrinting is On, this temperature is prescribed on the scoped geometry as a boundary condition. 
            
        """
        pass

    @property
    def PreheatGeometry(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        
            Gets or sets the preheat geometry scoping. Applicable only when AdditiveProcess is DirectedEnergyDeposition and PreheatDuringPrinting is On. Otherwise, an exception is thrown.
            
        """
        return None

    @PreheatGeometry.setter
    def PreheatGeometry(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        
            Gets or sets the preheat geometry scoping. Applicable only when AdditiveProcess is DirectedEnergyDeposition and PreheatDuringPrinting is On. Otherwise, an exception is thrown.
            
        """
        pass

    @property
    def RemovalStep(self) -> typing.Optional[bool]:
        """
        
            Gets or sets whether to perform base removal after cooldown. Default: False. Applicable only when the AMProcessType property is set to DirectedEnergyDeposition.
            
        """
        return None

    @RemovalStep.setter
    def RemovalStep(self, value: typing.Optional[bool]) -> None:
        """
        
            Gets or sets whether to perform base removal after cooldown. Default: False. Applicable only when the AMProcessType property is set to DirectedEnergyDeposition.
            
        """
        pass

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSettingsAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def Absorptivity(self) -> typing.Optional[float]:
        """
        Gets or sets the Absorptivity.
        """
        return None

    @Absorptivity.setter
    def Absorptivity(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the Absorptivity.
        """
        pass

    @property
    def ASCParallel(self) -> typing.Optional[float]:
        """
        Gets or sets the ASCParallel.
        """
        return None

    @ASCParallel.setter
    def ASCParallel(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ASCParallel.
        """
        pass

    @property
    def ASCPerpendicular(self) -> typing.Optional[float]:
        """
        Gets or sets the ASCPerpendicular.
        """
        return None

    @ASCPerpendicular.setter
    def ASCPerpendicular(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ASCPerpendicular.
        """
        pass

    @property
    def ASCVertical(self) -> typing.Optional[float]:
        """
        Gets or sets the ASCVertical.
        """
        return None

    @ASCVertical.setter
    def ASCVertical(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ASCVertical.
        """
        pass

    @property
    def PowderPropertyFactor(self) -> typing.Optional[float]:
        """
        Gets or sets the PowderPropertyFactor.
        """
        return None

    @PowderPropertyFactor.setter
    def PowderPropertyFactor(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the PowderPropertyFactor.
        """
        pass

    @property
    def DwellTimeMultiple(self) -> typing.Optional[float]:
        """
        Gets or sets the DwellTimeMultiple.
        """
        return None

    @DwellTimeMultiple.setter
    def DwellTimeMultiple(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the DwellTimeMultiple.
        """
        pass

    @property
    def NumberOfHeatSources(self) -> typing.Optional[int]:
        """
        Gets or sets the NumberOfHeatSources.
        """
        return None

    @NumberOfHeatSources.setter
    def NumberOfHeatSources(self, value: typing.Optional[int]) -> None:
        """
        Gets or sets the NumberOfHeatSources.
        """
        pass

    @property
    def ScanPatternBuildFilePath(self) -> typing.Optional[str]:
        """
        Gets or sets the ScanPatternBuildFilePath.
        """
        return None

    @ScanPatternBuildFilePath.setter
    def ScanPatternBuildFilePath(self, value: typing.Optional[str]) -> None:
        """
        Gets or sets the ScanPatternBuildFilePath.
        """
        pass

    @property
    def ThermalStrainScalingFactor(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalStrainScalingFactor.
        """
        return None

    @ThermalStrainScalingFactor.setter
    def ThermalStrainScalingFactor(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalStrainScalingFactor.
        """
        pass

    @property
    def BuildGasConvectionCoefficient(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the BuildGasConvectionCoefficient.
        """
        return None

    @BuildGasConvectionCoefficient.setter
    def BuildGasConvectionCoefficient(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the BuildGasConvectionCoefficient.
        """
        pass

    @property
    def BuildGasTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the BuildGasTemperature.
        """
        return None

    @BuildGasTemperature.setter
    def BuildGasTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the BuildGasTemperature.
        """
        pass

    @property
    def BuildPowderConvectionCoefficient(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the BuildPowderConvectionCoefficient.
        """
        return None

    @BuildPowderConvectionCoefficient.setter
    def BuildPowderConvectionCoefficient(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the BuildPowderConvectionCoefficient.
        """
        pass

    @property
    def BuildPowderTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the BuildPowderTemperature.
        """
        return None

    @BuildPowderTemperature.setter
    def BuildPowderTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the BuildPowderTemperature.
        """
        pass

    @property
    def CooldownGasConvectionCoefficient(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the CooldownGasConvectionCoefficient.
        """
        return None

    @CooldownGasConvectionCoefficient.setter
    def CooldownGasConvectionCoefficient(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the CooldownGasConvectionCoefficient.
        """
        pass

    @property
    def CooldownGasTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the CooldownGasTemperature.
        """
        return None

    @CooldownGasTemperature.setter
    def CooldownGasTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the CooldownGasTemperature.
        """
        pass

    @property
    def CooldownPowderConvectionCoefficient(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the CooldownPowderConvectionCoefficient.
        """
        return None

    @CooldownPowderConvectionCoefficient.setter
    def CooldownPowderConvectionCoefficient(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the CooldownPowderConvectionCoefficient.
        """
        pass

    @property
    def CooldownPowderTemperature(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the CooldownPowderTemperature.
        """
        return None

    @CooldownPowderTemperature.setter
    def CooldownPowderTemperature(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the CooldownPowderTemperature.
        """
        pass

    @property
    def DepositionThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the DepositionThickness.
        """
        return None

    @DepositionThickness.setter
    def DepositionThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the DepositionThickness.
        """
        pass

    @property
    def DwellTime(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the DwellTime.
        """
        return None

    @DwellTime.setter
    def DwellTime(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the DwellTime.
        """
        pass

    @property
    def HatchSpacing(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the HatchSpacing.
        """
        return None

    @HatchSpacing.setter
    def HatchSpacing(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the HatchSpacing.
        """
        pass

    @property
    def LayerHeightValue(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the LayerHeightValue.
        """
        return None

    @LayerHeightValue.setter
    def LayerHeightValue(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the LayerHeightValue.
        """
        pass

    @property
    def ScanSpeed(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the ScanSpeed.
        """
        return None

    @ScanSpeed.setter
    def ScanSpeed(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the ScanSpeed.
        """
        pass

    @property
    def BuildGasOrPowderTemperatureType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessSettingsType]:
        """
        Gets or sets the BuildGasOrPowderTemperatureType.
        """
        return None

    @BuildGasOrPowderTemperatureType.setter
    def BuildGasOrPowderTemperatureType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessSettingsType]) -> None:
        """
        Gets or sets the BuildGasOrPowderTemperatureType.
        """
        pass

    @property
    def BuildMachineType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildMachineType]:
        """
        Gets or sets the BuildMachineType.
        """
        return None

    @BuildMachineType.setter
    def BuildMachineType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMBuildMachineType]) -> None:
        """
        Gets or sets the BuildMachineType.
        """
        pass

    @property
    def CooldownGasOrPowderTemperatureType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessSettingsType]:
        """
        Gets or sets the CooldownGasOrPowderTemperatureType.
        """
        return None

    @CooldownGasOrPowderTemperatureType.setter
    def CooldownGasOrPowderTemperatureType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessSettingsType]) -> None:
        """
        Gets or sets the CooldownGasOrPowderTemperatureType.
        """
        pass

    @property
    def HeatingDuration(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingDurationType]:
        """
        Gets or sets the HeatingDuration.
        """
        return None

    @HeatingDuration.setter
    def HeatingDuration(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMHeatingDurationType]) -> None:
        """
        Gets or sets the HeatingDuration.
        """
        pass

    @property
    def InherentStrainDefinition(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMInherentStrainDefinition]:
        """
        Gets or sets the InherentStrainDefinition.
        """
        return None

    @InherentStrainDefinition.setter
    def InherentStrainDefinition(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMInherentStrainDefinition]) -> None:
        """
        Gets or sets the InherentStrainDefinition.
        """
        pass

    @property
    def InterpassCoolingMethod(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMInterpassCoolingMethod]:
        """
        Gets or sets the method used to control dwell time between layers. Applicable only when AMProcessType property is DirectedEnergyDeposition.
        """
        return None

    @InterpassCoolingMethod.setter
    def InterpassCoolingMethod(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMInterpassCoolingMethod]) -> None:
        """
        Gets or sets the method used to control dwell time between layers. Applicable only when AMProcessType property is DirectedEnergyDeposition.
        """
        pass

    @property
    def MachineLearningModel(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMachineLearningModel]:
        """
        Gets or sets the MachineLearningModel.
        """
        return None

    @MachineLearningModel.setter
    def MachineLearningModel(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMachineLearningModel]) -> None:
        """
        Gets or sets the MachineLearningModel.
        """
        pass

    @property
    def AdditiveProcess(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessType]:
        """
        Gets or sets the AdditiveProcess.
        """
        return None

    @AdditiveProcess.setter
    def AdditiveProcess(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessType]) -> None:
        """
        Gets or sets the AdditiveProcess.
        """
        pass

    @property
    def ScanPatternDefinition(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMScanPatternDefinition]:
        """
        Gets or sets the ScanPatternDefinition.
        """
        return None

    @ScanPatternDefinition.setter
    def ScanPatternDefinition(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMScanPatternDefinition]) -> None:
        """
        Gets or sets the ScanPatternDefinition.
        """
        pass

    @property
    def StrainScalingFactorDefinition(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMStrainScalingFactorDefinition]:
        """
        Gets the StrainScalingFactorDefinition.
        """
        return None

    @property
    def StrainScalingFactorXDefinition(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMStrainScalingFactorDefinition]:
        """
        Gets the StrainScalingFactorXDefinition.
        """
        return None

    @property
    def StrainScalingFactorYDefinition(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMStrainScalingFactorDefinition]:
        """
        Gets the StrainScalingFactorYDefinition.
        """
        return None

    @property
    def StrainScalingFactorZDefinition(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMStrainScalingFactorDefinition]:
        """
        Gets the StrainScalingFactorZDefinition.
        """
        return None

    @property
    def ThermalStrainMethod(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMThermalStrainMethod]:
        """
        Gets or sets the ThermalStrainMethod.
        """
        return None

    @ThermalStrainMethod.setter
    def ThermalStrainMethod(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMThermalStrainMethod]) -> None:
        """
        Gets or sets the ThermalStrainMethod.
        """
        pass

    @property
    def EnableBuildSequence(self) -> typing.Optional[bool]:
        """
        Gets or sets the EnableBuildSequence flag. This flag must be set to enable the Build Sequence Definition properties. [Default = False]
        """
        return None

    @EnableBuildSequence.setter
    def EnableBuildSequence(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the EnableBuildSequence flag. This flag must be set to enable the Build Sequence Definition properties. [Default = False]
        """
        pass

    @property
    def InherentStrain(self) -> typing.Optional[bool]:
        """
        Gets or sets the InherentStrain.
        """
        return None

    @InherentStrain.setter
    def InherentStrain(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the InherentStrain.
        """
        pass

    @property
    def PreheatDuringPrinting(self) -> typing.Optional[bool]:
        """
        Gets or set whether to apply a temperature boundary condition throughout the entire build. When set to False, the boundary condition is applied only in the first load step; When set to True, the boundary condition is maintained during all cluster activations. Default: False. Applicable only when AMProcessType property is DirectedEnergyDeposition.
        """
        return None

    @PreheatDuringPrinting.setter
    def PreheatDuringPrinting(self, value: typing.Optional[bool]) -> None:
        """
        Gets or set whether to apply a temperature boundary condition throughout the entire build. When set to False, the boundary condition is applied only in the first load step; When set to True, the boundary condition is maintained during all cluster activations. Default: False. Applicable only when AMProcessType property is DirectedEnergyDeposition.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def SaveBuildSettings(self, fName: str) -> None:
        """
        Run the SaveBuildSettings action.
        """
        pass

    def LoadBuildSettings(self, fName: str) -> None:
        """
        Run the LoadBuildSettings action.
        """
        pass

    def ResetToDefault(self) -> None:
        """
        ResetToDefault - Restores default values of all properties.
        """
        pass

    def CreateStrainScalingFactorTable(self) -> Ansys.ACT.Automation.Mechanical.Table:
        """
        Creates a new AM strain scaling factor table.
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class AMPowder(object):
    """
    
            This class represents a powder object.
            
    """

    @property
    def KnockdownFactor(self) -> typing.Optional[float]:
        """
        
            Specifies the knockdown factor to use for all material properties.
            An exception is thrown if the value equals 0.
            An exception is thrown if  is not Automatic.
            
        """
        return None

    @KnockdownFactor.setter
    def KnockdownFactor(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the knockdown factor to use for all material properties.
            An exception is thrown if the value equals 0.
            An exception is thrown if  is not Automatic.
            
        """
        pass

    @property
    def RelativeDensity(self) -> typing.Optional[float]:
        """
        
            Specifies the density material multiplier.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @RelativeDensity.setter
    def RelativeDensity(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the density material multiplier.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleX(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the X direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleX.setter
    def ConductivityMultipleX(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the X direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleY(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the Y direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleY.setter
    def ConductivityMultipleY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the Y direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleZ(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the Z direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleZ.setter
    def ConductivityMultipleZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the Z direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the X direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the X direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the Y direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the Y direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the Z direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the Z direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the XY direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the XY direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the YZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the YZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the XZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the XZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMPowderAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def KnockdownType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]:
        """
        Gets or sets the material knockdown entry type. If Automatic, the knockdown factor is applied to all properties. If Manual, knockdown factors for each material property must be specified individually.
        """
        return None

    @KnockdownType.setter
    def KnockdownType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]) -> None:
        """
        Gets or sets the material knockdown entry type. If Automatic, the knockdown factor is applied to all properties. If Manual, knockdown factors for each material property must be specified individually.
        """
        pass

    @property
    def IncludeForStructuralSolve(self) -> typing.Optional[bool]:
        """
        Specifies whether powder should be included in the static structural solve.
        """
        return None

    @IncludeForStructuralSolve.setter
    def IncludeForStructuralSolve(self, value: typing.Optional[bool]) -> None:
        """
        Specifies whether powder should be included in the static structural solve.
        """
        pass

    @property
    def NonlinearMaterialEffects(self) -> typing.Optional[bool]:
        """
        Specifies whether non-linear material effects are applied.
        """
        return None

    @NonlinearMaterialEffects.setter
    def NonlinearMaterialEffects(self, value: typing.Optional[bool]) -> None:
        """
        Specifies whether non-linear material effects are applied.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class AMPowderGroup(object):
    """
    
            A class representing a group of PredefinedAMPowder and
            GeneratedAMPowder objects.
            
    """

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMPowderGroupAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def GenerateOnRemesh(self) -> typing.Optional[bool]:
        """
        Gets or sets the flag that controls whether GeneratedAMPowder bodies are automatically generated when the mesh is generated.
        """
        return None

    @GenerateOnRemesh.setter
    def GenerateOnRemesh(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the flag that controls whether GeneratedAMPowder bodies are automatically generated when the mesh is generated.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def AddGeneratedAMPowder(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.GeneratedAMPowder:
        """
        
            Create a GeneratedAMPowder object.
            
        """
        pass

    def AddPredefinedAMPowder(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.PredefinedAMPowder:
        """
        Create a PredefinedAMPowder
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class IAMProcessStep(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass


class SupportRemoval(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def Support(self) -> typing.Optional[Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMSupport]:
        """
        Support property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    def __init__(self, obj: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMSupport) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class BaseRemoval(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, internalObject: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class BaseUnboltStep(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, internalObject: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class UserStep(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, internalObject: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class BuildStep(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, internalObject: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class HeatTreatmentStep(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, internalObject: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class CooldownStep(object):

    @property
    def ProcessStepType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMProcessStepType]:
        """
        ProcessStepType property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep]:
        """
        InternalObject property.
        """
        return None

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, internalObject: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequenceStep) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, other: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        Equals method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


class AMSupportRemovalSequence(object):

    @property
    def Item(self) -> typing.Optional[Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep]:
        """
        Item property.
        """
        return None

    @Item.setter
    def Item(self, value: typing.Optional[Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep]) -> None:
        """
        Item property.
        """
        pass

    @property
    def Count(self) -> typing.Optional[int]:
        """
        Count property.
        """
        return None

    @property
    def IsReadOnly(self) -> typing.Optional[bool]:
        """
        IsReadOnly property.
        """
        return None

    def __init__(self, sequenceObj: Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSequence) -> None:
        """
        __init__ method.
        """
        pass

    def GetEnumerator(self) -> typing.Iterator[Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep]:
        """
        GetEnumerator method.
        """
        pass

    def Add(self, item: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> None:
        """
        
            Adds a support or base removal step.
            Throws a notSupportedException if the same step was already added.
            Usage:
             removalSequence.Add(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval())
             removalSequence.Add(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj))
            
        """
        pass

    @typing.overload
    def Remove(self, item: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        ...

    @typing.overload
    def Remove(self, index: int) -> bool:
        ...

    def Remove(self, *args: typing.Any) -> bool:
        """
        
            Remove a support or base removal step.
            Returns true if the step was removed
            Returns false if the step could not be removed because it did not exist
            Usage:
            C#:
                removalSequence.Remove(new Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval());
                removalSequence.Remove(new Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj));
                removalSequence.Remove(removalSequence[2]));
            Python:
                removalSequence.Remove(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval());
                removalSequence.Remove(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj));
                removalSequence.Remove(removalSequence[2]))
            
        """
        pass

    def RemoveAt(self, index: int) -> None:
        """
        
            Remove AM step at index.
            Throws IndexOutOfRangeException if index is out of range
            Usage:
             removalSequence.RemoveAt(0)
            
        """
        pass

    @typing.overload
    def Swap(self, item1: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep, item2: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        ...

    @typing.overload
    def Swap(self, index1: int, index2: int) -> bool:
        ...

    def Swap(self, *args: typing.Any) -> bool:
        """
        
            Swaps two steps in the Removal sequence.
            Returns true if successful and false if unsuccessful
            Usage:
            C#
             removalSequence.Swap(
                new Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval(),
                new Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj));
            Python
             removalSequence.Swap(
                Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval(),
                Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj))
            
        """
        pass

    def Find(self, item: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> int:
        """
        Find method.
        """
        pass

    def IndexOf(self, item: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> int:
        """
        
            Returns index of removal object
            Returns -1 if removal object not found
            Usage:
            C#
                index1 = removalSequence.IndexOf(new Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval());
                index2 = removalSequence.IndexOf(new Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj));
            Python
                index1 = removalSequence.IndexOf(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval());
                index2 = removalSequence.IndexOf(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj));
            
        """
        pass

    def Insert(self, index: int, item: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> None:
        """
        
            Inserts a given step at particular index(zero based)
            Throws an IndexOutOfRangeException if the step is being inserted out of range.
            Throws a NotSupportedException if the insertion is invalid
            Usage:
             Sequence.Insert(0,Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.UserStep())
            
        """
        pass

    def Clear(self) -> None:
        """
        Clear method.
        """
        pass

    def Contains(self, item: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep) -> bool:
        """
        
            Returns true if the step exists in the sequencer. If not, returns false
            Usage:
                index1 = removalSequence.Contains(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.BaseRemoval());
                index2 = removalSequence.Contains(Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.SupportRemoval(supportObj));
            
        """
        pass

    def CopyTo(self, array: Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.IAMProcessStep, index: int) -> None:
        """
        CopyTo method.
        """
        pass


class AMProcess(object):
    """
    Defines a AMProcess.
    """

    @property
    def BuildGeometry(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the PartGeometry using the deprecated BuildGeometry method.
        """
        return None

    @BuildGeometry.setter
    def BuildGeometry(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the PartGeometry using the deprecated BuildGeometry method.
        """
        pass

    @property
    def ThermalStrainMaterialModel(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMThermalStrainMaterialModel]:
        """
        ThermalStrainMaterialModel property.
        """
        return None

    @ThermalStrainMaterialModel.setter
    def ThermalStrainMaterialModel(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMThermalStrainMaterialModel]) -> None:
        """
        ThermalStrainMaterialModel property.
        """
        pass

    @property
    def RepresentativeMaterial(self) -> typing.Optional[typing.Any]:
        """
        
            Get/sets the Representative Material which will be used for calculating heating and cooling time steps in case of multi-material builds only.
            This does not change the bodies' material assignment. If unsure, choose the material with the lowest thermal diffusivity.
            Throws an exception if the Part Geometry is not set, if all bodies in the Part Geometry share a single material, if the input is not a valid material, or if the material is not assigned to the Part Geometry.
            
        """
        return None

    @RepresentativeMaterial.setter
    def RepresentativeMaterial(self, value: typing.Optional[typing.Any]) -> None:
        """
        
            Get/sets the Representative Material which will be used for calculating heating and cooling time steps in case of multi-material builds only.
            This does not change the bodies' material assignment. If unsure, choose the material with the lowest thermal diffusivity.
            Throws an exception if the Part Geometry is not set, if all bodies in the Part Geometry share a single material, if the input is not a valid material, or if the material is not assigned to the Part Geometry.
            
        """
        pass

    @property
    def DisplayType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMDisplayType]:
        """
        
            Gets or sets the AM Process display type. This controls the associated display when the AM Process object is active in the Mechanical application. 
            This can be set to display the Geometry, the Mesh, or any available contour plot of elemental values such as Knockdown Factors or Strain Scaling Factors.
            Throws an exception if the display type is set to  or  when there are no voxelized mesh methods present in the model.
            
        """
        return None

    @DisplayType.setter
    def DisplayType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMDisplayType]) -> None:
        """
        
            Gets or sets the AM Process display type. This controls the associated display when the AM Process object is active in the Mechanical application. 
            This can be set to display the Geometry, the Mesh, or any available contour plot of elemental values such as Knockdown Factors or Strain Scaling Factors.
            Throws an exception if the display type is set to  or  when there are no voxelized mesh methods present in the model.
            
        """
        pass

    @property
    def DisplayTypeSSFDirection(self) -> typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.Common.CartesianDirection]:
        """
        
            Gets or sets the strain scaling factors display type direction when the InherentStrainDefinition is set to Anisotropic.
            The anisotropic strain scaling factors can be specified either as a constant or a table in the cartesian directions X, Y, and Z.
            Throws an exception if the  is invalid or if the  
            is not specified as .
            
        """
        return None

    @DisplayTypeSSFDirection.setter
    def DisplayTypeSSFDirection(self, value: typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.Common.CartesianDirection]) -> None:
        """
        
            Gets or sets the strain scaling factors display type direction when the InherentStrainDefinition is set to Anisotropic.
            The anisotropic strain scaling factors can be specified either as a constant or a table in the cartesian directions X, Y, and Z.
            Throws an exception if the  is invalid or if the  
            is not specified as .
            
        """
        pass

    @property
    def BuildSettings(self) -> typing.Optional[Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMBuildSettings]:
        """
        
            Gets the build settings object which contains properties related to the build process as applicable such as simulation settings, machine settings, build and cooldown conditions, etc.
            Throws an exception if the build settings object is invalid or inaccessible.
            
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMProcessSimulationAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def SubsampleRate(self) -> typing.Optional[int]:
        """
        Gets or sets the SubsampleRate.
        """
        return None

    @SubsampleRate.setter
    def SubsampleRate(self, value: typing.Optional[int]) -> None:
        """
        Gets or sets the SubsampleRate.
        """
        pass

    @property
    def ZLocationAtTopOfBase(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets the ZLocationAtTopOfBase.
        """
        return None

    @property
    def LayerHeight(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets the element layer height used for the AM build step.
        """
        return None

    @property
    def ElementSize(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the ElementSize.
        """
        return None

    @ElementSize.setter
    def ElementSize(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the ElementSize.
        """
        pass

    @property
    def WallThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallThickness.
        """
        return None

    @WallThickness.setter
    def WallThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallThickness.
        """
        pass

    @property
    def LengthUnits(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.WBUnitSystemType]:
        """
        Gets or sets the LengthUnits.
        """
        return None

    @LengthUnits.setter
    def LengthUnits(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.WBUnitSystemType]) -> None:
        """
        Gets or sets the LengthUnits.
        """
        pass

    @property
    def NonlinearEffects(self) -> typing.Optional[bool]:
        """
        Gets or sets the NonlinearEffects.
        """
        return None

    @NonlinearEffects.setter
    def NonlinearEffects(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the NonlinearEffects.
        """
        pass

    @property
    def MeshUsingVoxelization(self) -> typing.Optional[bool]:
        """
        Gets or sets the MeshUsingVoxelization.
        """
        return None

    @MeshUsingVoxelization.setter
    def MeshUsingVoxelization(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the MeshUsingVoxelization.
        """
        pass

    @property
    def BaseGeometry(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the BaseGeometry.
        """
        return None

    @BaseGeometry.setter
    def BaseGeometry(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the BaseGeometry.
        """
        pass

    @property
    def PartGeometry(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the PartGeometry.
        """
        return None

    @PartGeometry.setter
    def PartGeometry(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the PartGeometry.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def GetSequence(self, analysis: Ansys.ACT.Automation.Mechanical.Analysis) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMSupportRemovalSequence:
        """
        
            Gets the support removal sequence for a given environment.
            
        """
        pass

    def ResetAllSequences(self) -> None:
        """
        
            Resets the sequence for all analyses
            
        """
        pass

    @classmethod
    def IsStaticAnalysisDownstreamOfThermalAnalysis(cls, staticAnalysis: Ansys.ACT.Automation.Mechanical.Analysis, thermalAnalysis: Ansys.ACT.Automation.Mechanical.Analysis) -> bool:
        """
        IsStaticAnalysisDownstreamOfThermalAnalysis method.
        """
        pass

    def AddCartesianMesh(self) -> Ansys.ACT.Automation.Mechanical.MeshControls.AutomaticMethod:
        """
        AddCartesianMesh method.
        """
        pass

    def CreateBuildToBaseContact(self) -> Ansys.ACT.Automation.Mechanical.Connections.ContactRegion:
        """
        Run the CreateBuildToBaseContact action.
        """
        pass

    def CreateAMBondConnections(self) -> None:
        """
        Run the CreateAMBondConnections action.
        """
        pass

    def GenerateAMStrains(self) -> None:
        """
        Run the GenerateAMStrains action.
        """
        pass

    def CleanAMStrains(self) -> None:
        """
        Run the CleanAMStrains action.
        """
        pass

    def HasAMStrains(self) -> bool:
        """
        Get the HasAMStrains property.
        """
        pass

    def AddPowderGroup(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMPowderGroup:
        """
        Create a group that contains PredefindAMPowder and GeneratedAMPowder objects.
        """
        pass

    def AddSupportGroup(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.AMSupportGroup:
        """
        Creates a new AMSupportGroup
        """
        pass

    def AddGeneratedAMPowder(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.GeneratedAMPowder:
        """
        Creates a new GeneratedAMPowder
        """
        pass

    def AddGeneratedAMSupport(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.GeneratedAMSupport:
        """
        Creates a new GeneratedAMSupport
        """
        pass

    def AddPredefinedAMPowder(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.PredefinedAMPowder:
        """
        Creates a new PredefinedAMPowder
        """
        pass

    def AddPredefinedAMSupport(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.PredefinedAMSupport:
        """
        Creates a new PredefinedAMSupport
        """
        pass

    def AddSTLAMSupport(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.STLAMSupport:
        """
        Creates a new STLAMSupport
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class AMSupportGroup(object):
    """
    Defines a AMSupportGroup.
    """

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMSupportGroupAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def HangAngle(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the HangAngle.
        """
        return None

    @HangAngle.setter
    def HangAngle(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the HangAngle.
        """
        pass

    @property
    def DetectAboveZLocation(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the DetectAboveZLocation.
        """
        return None

    @DetectAboveZLocation.setter
    def DetectAboveZLocation(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the DetectAboveZLocation.
        """
        pass

    @property
    def OutputType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportGroupOutputType]:
        """
        Gets or sets the OutputType.
        """
        return None

    @OutputType.setter
    def OutputType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportGroupOutputType]) -> None:
        """
        Gets or sets the OutputType.
        """
        pass

    @property
    def GenerateOnRemesh(self) -> typing.Optional[bool]:
        """
        Gets or sets the GenerateOnRemesh.
        """
        return None

    @GenerateOnRemesh.setter
    def GenerateOnRemesh(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the GenerateOnRemesh.
        """
        pass

    @property
    def Location(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the Location.
        """
        return None

    @Location.setter
    def Location(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the Location.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def DetectSupportFaces(self) -> typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Runs the Detect Support Faces action.
        """
        pass

    def AddGeneratedAMSupport(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.GeneratedAMSupport:
        """
        Creates a new GeneratedAMSupport
        """
        pass

    def AddPredefinedAMSupport(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.PredefinedAMSupport:
        """
        Creates a new PredefinedAMSupport
        """
        pass

    def AddSTLAMSupport(self) -> Ansys.ACT.Automation.Mechanical.AdditiveManufacturing.STLAMSupport:
        """
        Creates a new GeneratedAMSupport
        """
        pass

    def PromoteToNamedSelection(self) -> typing.Iterable[Ansys.ACT.Automation.Mechanical.NamedSelection]:
        """
        Run the PromoteToNamedSelection action.
        """
        pass

    def Clean(self) -> None:
        """
        Clean method.
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class GeneratedAMPowder(object):
    """
    This class represents a generated powder object.
    """

    @property
    def Thickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Specifies the absolute thickness for generated powder padding.
            An exception is thrown if  is not Thickness.
            An exception is thrown if the value is less than or equal to 0.
            
        """
        return None

    @Thickness.setter
    def Thickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        
            Specifies the absolute thickness for generated powder padding.
            An exception is thrown if  is not Thickness.
            An exception is thrown if the value is less than or equal to 0.
            
        """
        pass

    @property
    def Elements(self) -> typing.Optional[int]:
        """
        
            Specifies the number of elements to use for determining the thickness for generated powder.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if  is not Elements.
            
        """
        return None

    @Elements.setter
    def Elements(self, value: typing.Optional[int]) -> None:
        """
        
            Specifies the number of elements to use for determining the thickness for generated powder.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if  is not Elements.
            
        """
        pass

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMPowderAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def PaddingType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMPaddingType]:
        """
        Specifies whether the padding is generated using an absolute thickness or by an element count.
        """
        return None

    @PaddingType.setter
    def PaddingType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMPaddingType]) -> None:
        """
        Specifies whether the padding is generated using an absolute thickness or by an element count.
        """
        pass

    @property
    def Suppressed(self) -> typing.Optional[bool]:
        """
        Gets or sets the Suppressed.
        """
        return None

    @Suppressed.setter
    def Suppressed(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the Suppressed.
        """
        pass

    @property
    def Location(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the powder object’s geometry.
        """
        return None

    @Location.setter
    def Location(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the powder object’s geometry.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def KnockdownFactor(self) -> typing.Optional[float]:
        """
        
            Specifies the knockdown factor to use for all material properties.
            An exception is thrown if the value equals 0.
            An exception is thrown if  is not Automatic.
            
        """
        return None

    @KnockdownFactor.setter
    def KnockdownFactor(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the knockdown factor to use for all material properties.
            An exception is thrown if the value equals 0.
            An exception is thrown if  is not Automatic.
            
        """
        pass

    @property
    def RelativeDensity(self) -> typing.Optional[float]:
        """
        
            Specifies the density material multiplier.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @RelativeDensity.setter
    def RelativeDensity(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the density material multiplier.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleX(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the X direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleX.setter
    def ConductivityMultipleX(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the X direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleY(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the Y direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleY.setter
    def ConductivityMultipleY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the Y direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleZ(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the Z direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleZ.setter
    def ConductivityMultipleZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the Z direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the X direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the X direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the Y direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the Y direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the Z direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the Z direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the XY direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the XY direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the YZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the YZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the XZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the XZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def KnockdownType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]:
        """
        Gets or sets the material knockdown entry type. If Automatic, the knockdown factor is applied to all properties. If Manual, knockdown factors for each material property must be specified individually.
        """
        return None

    @KnockdownType.setter
    def KnockdownType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]) -> None:
        """
        Gets or sets the material knockdown entry type. If Automatic, the knockdown factor is applied to all properties. If Manual, knockdown factors for each material property must be specified individually.
        """
        pass

    @property
    def IncludeForStructuralSolve(self) -> typing.Optional[bool]:
        """
        Specifies whether powder should be included in the static structural solve.
        """
        return None

    @IncludeForStructuralSolve.setter
    def IncludeForStructuralSolve(self, value: typing.Optional[bool]) -> None:
        """
        Specifies whether powder should be included in the static structural solve.
        """
        pass

    @property
    def NonlinearMaterialEffects(self) -> typing.Optional[bool]:
        """
        Specifies whether non-linear material effects are applied.
        """
        return None

    @NonlinearMaterialEffects.setter
    def NonlinearMaterialEffects(self, value: typing.Optional[bool]) -> None:
        """
        Specifies whether non-linear material effects are applied.
        """
        pass

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def ClearGeneratedData(self) -> None:
        """
        Clear the generated powder padding surrounding the scoped geometry.
        """
        pass

    def GeneratePowderPadding(self) -> None:
        """
        Generate the powder padding surrounding the scoped geometry based on the specified PaddingType.
        """
        pass

    def CreateNamedSelectionOfGeneratedElements(self) -> typing.Iterable[Ansys.ACT.Automation.Mechanical.NamedSelection]:
        """
        Run the PromoteToNamedSelection action.
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class GeneratedAMSupport(object):
    """
    Defines a GeneratedAMSupport.
    """

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMSupportAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def Mode(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]:
        """
        Gets or sets the Mode.
        """
        return None

    @Mode.setter
    def Mode(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]) -> None:
        """
        Gets or sets the Mode.
        """
        pass

    @property
    def Suppressed(self) -> typing.Optional[bool]:
        """
        Gets or sets the Suppressed state.
        """
        return None

    @Suppressed.setter
    def Suppressed(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the Suppressed state.
        """
        pass

    @property
    def Location(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the Location.
        """
        return None

    @Location.setter
    def Location(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the Location.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def ThermalConductivityMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        return None

    @ThermalConductivityMultipleInX.setter
    def ThermalConductivityMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        pass

    @property
    def ThermalConductivityMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        return None

    @ThermalConductivityMultipleInY.setter
    def ThermalConductivityMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        pass

    @property
    def ThermalConductivityMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        return None

    @ThermalConductivityMultipleInZ.setter
    def ThermalConductivityMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        pass

    @property
    def DensityMultiple(self) -> typing.Optional[float]:
        """
        Gets or sets the DensityMultiple.
        """
        return None

    @DensityMultiple.setter
    def DensityMultiple(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the DensityMultiple.
        """
        pass

    @property
    def MaterialMultiplier(self) -> typing.Optional[float]:
        """
        Gets or sets the MaterialMultiplier.
        """
        return None

    @MaterialMultiplier.setter
    def MaterialMultiplier(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the MaterialMultiplier.
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        pass

    @property
    def WallSpacing(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallSpacing.
        """
        return None

    @WallSpacing.setter
    def WallSpacing(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallSpacing.
        """
        pass

    @property
    def WallThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallThickness.
        """
        return None

    @WallThickness.setter
    def WallThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallThickness.
        """
        pass

    @property
    def Volume(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the Volume.
        """
        return None

    @Volume.setter
    def Volume(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the Volume.
        """
        pass

    @property
    def MultiplierEntry(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]:
        """
        Gets or sets the MultiplierEntry.
        """
        return None

    @MultiplierEntry.setter
    def MultiplierEntry(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]) -> None:
        """
        Gets or sets the MultiplierEntry.
        """
        pass

    @property
    def SupportType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]:
        """
        Gets or sets the SupportType.
        """
        return None

    @SupportType.setter
    def SupportType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]) -> None:
        """
        Gets or sets the SupportType.
        """
        pass

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def ClearGeneratedData(self) -> None:
        """
        Run the ClearGeneratedData action.
        """
        pass

    def GenerateSupportBodies(self, progress: Ansys.Mechanical.Application.Progress) -> None:
        """
        Generate Support Bodies.
        """
        pass

    def CreateNamedSelectionOfGeneratedElements(self) -> typing.Iterable[Ansys.ACT.Automation.Mechanical.NamedSelection]:
        """
        Run the PromoteToNamedSelection action.
        """
        pass

    def GetGeneratedBody(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        Returns the generated body object
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class STLAMSupport(object):
    """
    Defines a STLAMSupport.
    """

    @property
    def VoxelSize(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets the VoxelSize.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMSupportAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def Filename(self) -> typing.Optional[str]:
        """
        Gets or sets the Filename.
        """
        return None

    @Filename.setter
    def Filename(self, value: typing.Optional[str]) -> None:
        """
        Gets or sets the Filename.
        """
        pass

    @property
    def SubsampleRate(self) -> typing.Optional[int]:
        """
        Gets or sets the SubsampleRate.
        """
        return None

    @SubsampleRate.setter
    def SubsampleRate(self, value: typing.Optional[int]) -> None:
        """
        Gets or sets the SubsampleRate.
        """
        pass

    @property
    def ElementSize(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets the ElementSize.
        """
        return None

    @property
    def StlWallThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the StlWallThickness.
        """
        return None

    @StlWallThickness.setter
    def StlWallThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the StlWallThickness.
        """
        pass

    @property
    def LengthUnits(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.WBUnitSystemType]:
        """
        Gets or sets the LengthUnits.
        """
        return None

    @LengthUnits.setter
    def LengthUnits(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.WBUnitSystemType]) -> None:
        """
        Gets or sets the LengthUnits.
        """
        pass

    @property
    def STLSupportView(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.STLSupportViewType]:
        """
        Gets or sets the STLSupportView.
        """
        return None

    @STLSupportView.setter
    def STLSupportView(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.STLSupportViewType]) -> None:
        """
        Gets or sets the STLSupportView.
        """
        pass

    @property
    def Source(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMStlSource]:
        """
        Gets or sets the Source.
        """
        return None

    @Source.setter
    def Source(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMStlSource]) -> None:
        """
        Gets or sets the Source.
        """
        pass

    @property
    def STLSupportType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportSTLType]:
        """
        Gets or sets the STLSupportType.
        """
        return None

    @STLSupportType.setter
    def STLSupportType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportSTLType]) -> None:
        """
        Gets or sets the STLSupportType.
        """
        pass

    @property
    def Suppressed(self) -> typing.Optional[bool]:
        """
        Gets or sets the Suppressed state.
        """
        return None

    @Suppressed.setter
    def Suppressed(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the Suppressed state.
        """
        pass

    @property
    def STL(self) -> typing.Optional[Ansys.ACT.Automation.Mechanical.STL]:
        """
        Gets or sets the STL.
        """
        return None

    @STL.setter
    def STL(self, value: typing.Optional[Ansys.ACT.Automation.Mechanical.STL]) -> None:
        """
        Gets or sets the STL.
        """
        pass

    @property
    def GeometrySelection(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the GeometrySelection.
        """
        return None

    @GeometrySelection.setter
    def GeometrySelection(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the GeometrySelection.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def ThermalConductivityMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        return None

    @ThermalConductivityMultipleInX.setter
    def ThermalConductivityMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        pass

    @property
    def ThermalConductivityMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        return None

    @ThermalConductivityMultipleInY.setter
    def ThermalConductivityMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        pass

    @property
    def ThermalConductivityMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        return None

    @ThermalConductivityMultipleInZ.setter
    def ThermalConductivityMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        pass

    @property
    def DensityMultiple(self) -> typing.Optional[float]:
        """
        Gets or sets the DensityMultiple.
        """
        return None

    @DensityMultiple.setter
    def DensityMultiple(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the DensityMultiple.
        """
        pass

    @property
    def MaterialMultiplier(self) -> typing.Optional[float]:
        """
        Gets or sets the MaterialMultiplier.
        """
        return None

    @MaterialMultiplier.setter
    def MaterialMultiplier(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the MaterialMultiplier.
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        pass

    @property
    def WallSpacing(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallSpacing.
        """
        return None

    @WallSpacing.setter
    def WallSpacing(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallSpacing.
        """
        pass

    @property
    def WallThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallThickness.
        """
        return None

    @WallThickness.setter
    def WallThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallThickness.
        """
        pass

    @property
    def Volume(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the Volume.
        """
        return None

    @Volume.setter
    def Volume(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the Volume.
        """
        pass

    @property
    def MultiplierEntry(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]:
        """
        Gets or sets the MultiplierEntry.
        """
        return None

    @MultiplierEntry.setter
    def MultiplierEntry(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]) -> None:
        """
        Gets or sets the MultiplierEntry.
        """
        pass

    @property
    def SupportType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]:
        """
        Gets or sets the SupportType.
        """
        return None

    @SupportType.setter
    def SupportType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]) -> None:
        """
        Gets or sets the SupportType.
        """
        pass

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def ClearGeneratedData(self) -> None:
        """
        Run the ClearGeneratedData action.
        """
        pass

    def GenerateSupportBodies(self, progress: Ansys.Mechanical.Application.Progress) -> None:
        """
        Generate Support Bodies.
        """
        pass

    def CreateNamedSelectionOfGeneratedElements(self) -> typing.Iterable[Ansys.ACT.Automation.Mechanical.NamedSelection]:
        """
        Create a named selection of the generated elements.
        """
        pass

    def CreateNamedSelectionOfExternalElementFaces(self) -> typing.Iterable[Ansys.ACT.Automation.Mechanical.NamedSelection]:
        """
        Create a named selection of the generated exterior element faces.
        """
        pass

    def ExportStl(self, filename: str, progress: Ansys.Mechanical.Application.Progress) -> None:
        """
        Export STL data.
        """
        pass

    def GetGeneratedBody(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        Returns the generated body object
        """
        pass

    def ImportSTL(self) -> None:
        """
        Run the ImportSTL action.
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class AMSupport(object):
    """
    Defines a AMSupport.
    """

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMSupportAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ThermalConductivityMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        return None

    @ThermalConductivityMultipleInX.setter
    def ThermalConductivityMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        pass

    @property
    def ThermalConductivityMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        return None

    @ThermalConductivityMultipleInY.setter
    def ThermalConductivityMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        pass

    @property
    def ThermalConductivityMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        return None

    @ThermalConductivityMultipleInZ.setter
    def ThermalConductivityMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        pass

    @property
    def DensityMultiple(self) -> typing.Optional[float]:
        """
        Gets or sets the DensityMultiple.
        """
        return None

    @DensityMultiple.setter
    def DensityMultiple(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the DensityMultiple.
        """
        pass

    @property
    def MaterialMultiplier(self) -> typing.Optional[float]:
        """
        Gets or sets the MaterialMultiplier.
        """
        return None

    @MaterialMultiplier.setter
    def MaterialMultiplier(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the MaterialMultiplier.
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        pass

    @property
    def WallSpacing(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallSpacing.
        """
        return None

    @WallSpacing.setter
    def WallSpacing(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallSpacing.
        """
        pass

    @property
    def WallThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallThickness.
        """
        return None

    @WallThickness.setter
    def WallThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallThickness.
        """
        pass

    @property
    def Volume(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the Volume.
        """
        return None

    @Volume.setter
    def Volume(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the Volume.
        """
        pass

    @property
    def MultiplierEntry(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]:
        """
        Gets or sets the MultiplierEntry.
        """
        return None

    @MultiplierEntry.setter
    def MultiplierEntry(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]) -> None:
        """
        Gets or sets the MultiplierEntry.
        """
        pass

    @property
    def SupportType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]:
        """
        Gets or sets the SupportType.
        """
        return None

    @SupportType.setter
    def SupportType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]) -> None:
        """
        Gets or sets the SupportType.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class PredefinedAMPowder(object):
    """
    This class represents a predefined powder object.
    """

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMPowderAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def Suppressed(self) -> typing.Optional[bool]:
        """
        Gets or sets the Suppressed.
        """
        return None

    @Suppressed.setter
    def Suppressed(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the Suppressed.
        """
        pass

    @property
    def Location(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the powder object’s geometry.
        """
        return None

    @Location.setter
    def Location(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the powder object’s geometry.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def KnockdownFactor(self) -> typing.Optional[float]:
        """
        
            Specifies the knockdown factor to use for all material properties.
            An exception is thrown if the value equals 0.
            An exception is thrown if  is not Automatic.
            
        """
        return None

    @KnockdownFactor.setter
    def KnockdownFactor(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the knockdown factor to use for all material properties.
            An exception is thrown if the value equals 0.
            An exception is thrown if  is not Automatic.
            
        """
        pass

    @property
    def RelativeDensity(self) -> typing.Optional[float]:
        """
        
            Specifies the density material multiplier.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @RelativeDensity.setter
    def RelativeDensity(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the density material multiplier.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleX(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the X direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleX.setter
    def ConductivityMultipleX(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the X direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleY(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the Y direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleY.setter
    def ConductivityMultipleY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the Y direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ConductivityMultipleZ(self) -> typing.Optional[float]:
        """
        
            Specifies the material conductivity multiplier value in the Z direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ConductivityMultipleZ.setter
    def ConductivityMultipleZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the material conductivity multiplier value in the Z direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the X direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the X direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the Y direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the Y direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        
            Specifies the elastic modulus material multiplier in the Z direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the elastic modulus material multiplier in the Z direction
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the XY direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the XY direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the YZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the YZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        
            Specifies the shear modulus material multiplier in the XZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        
            Specifies the shear modulus material multiplier in the XZ direction.
            An exception is thrown if the value is less than or equal to 0.
            An exception is thrown if the  is not Manual.
            
        """
        pass

    @property
    def KnockdownType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]:
        """
        Gets or sets the material knockdown entry type. If Automatic, the knockdown factor is applied to all properties. If Manual, knockdown factors for each material property must be specified individually.
        """
        return None

    @KnockdownType.setter
    def KnockdownType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AutomaticOrManual]) -> None:
        """
        Gets or sets the material knockdown entry type. If Automatic, the knockdown factor is applied to all properties. If Manual, knockdown factors for each material property must be specified individually.
        """
        pass

    @property
    def IncludeForStructuralSolve(self) -> typing.Optional[bool]:
        """
        Specifies whether powder should be included in the static structural solve.
        """
        return None

    @IncludeForStructuralSolve.setter
    def IncludeForStructuralSolve(self, value: typing.Optional[bool]) -> None:
        """
        Specifies whether powder should be included in the static structural solve.
        """
        pass

    @property
    def NonlinearMaterialEffects(self) -> typing.Optional[bool]:
        """
        Specifies whether non-linear material effects are applied.
        """
        return None

    @NonlinearMaterialEffects.setter
    def NonlinearMaterialEffects(self, value: typing.Optional[bool]) -> None:
        """
        Specifies whether non-linear material effects are applied.
        """
        pass

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


class PredefinedAMSupport(object):
    """
    Defines a PredefinedAMSupport.
    """

    @property
    def InternalObject(self) -> typing.Optional[Ansys.Common.Interop.DSObjectsAuto.IDSAMSupportAuto]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def Suppressed(self) -> typing.Optional[bool]:
        """
        Gets or sets the Suppressed.
        """
        return None

    @Suppressed.setter
    def Suppressed(self, value: typing.Optional[bool]) -> None:
        """
        Gets or sets the Suppressed.
        """
        pass

    @property
    def Location(self) -> typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]:
        """
        Gets or sets the Location.
        """
        return None

    @Location.setter
    def Location(self, value: typing.Optional[Ansys.ACT.Interfaces.Common.ISelectionInfo]) -> None:
        """
        Gets or sets the Location.
        """
        pass

    @property
    def DataModelObjectCategory(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory]:
        """
        Gets the current DataModelObject's category.
        """
        return None

    @property
    def ThermalConductivityMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        return None

    @ThermalConductivityMultipleInX.setter
    def ThermalConductivityMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInX.
        """
        pass

    @property
    def ThermalConductivityMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        return None

    @ThermalConductivityMultipleInY.setter
    def ThermalConductivityMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInY.
        """
        pass

    @property
    def ThermalConductivityMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        return None

    @ThermalConductivityMultipleInZ.setter
    def ThermalConductivityMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ThermalConductivityMultipleInZ.
        """
        pass

    @property
    def DensityMultiple(self) -> typing.Optional[float]:
        """
        Gets or sets the DensityMultiple.
        """
        return None

    @DensityMultiple.setter
    def DensityMultiple(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the DensityMultiple.
        """
        pass

    @property
    def MaterialMultiplier(self) -> typing.Optional[float]:
        """
        Gets or sets the MaterialMultiplier.
        """
        return None

    @MaterialMultiplier.setter
    def MaterialMultiplier(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the MaterialMultiplier.
        """
        pass

    @property
    def ElasticModulusMultipleInX(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        return None

    @ElasticModulusMultipleInX.setter
    def ElasticModulusMultipleInX(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInX.
        """
        pass

    @property
    def ElasticModulusMultipleInY(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        return None

    @ElasticModulusMultipleInY.setter
    def ElasticModulusMultipleInY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInY.
        """
        pass

    @property
    def ElasticModulusMultipleInZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        return None

    @ElasticModulusMultipleInZ.setter
    def ElasticModulusMultipleInZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ElasticModulusMultipleInZ.
        """
        pass

    @property
    def ShearModulusMultipleInXY(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        return None

    @ShearModulusMultipleInXY.setter
    def ShearModulusMultipleInXY(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXY.
        """
        pass

    @property
    def ShearModulusMultipleInXZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        return None

    @ShearModulusMultipleInXZ.setter
    def ShearModulusMultipleInXZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInXZ.
        """
        pass

    @property
    def ShearModulusMultipleInYZ(self) -> typing.Optional[float]:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        return None

    @ShearModulusMultipleInYZ.setter
    def ShearModulusMultipleInYZ(self, value: typing.Optional[float]) -> None:
        """
        Gets or sets the ShearModulusMultipleInYZ.
        """
        pass

    @property
    def WallSpacing(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallSpacing.
        """
        return None

    @WallSpacing.setter
    def WallSpacing(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallSpacing.
        """
        pass

    @property
    def WallThickness(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the WallThickness.
        """
        return None

    @WallThickness.setter
    def WallThickness(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the WallThickness.
        """
        pass

    @property
    def Volume(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        Gets or sets the Volume.
        """
        return None

    @Volume.setter
    def Volume(self, value: typing.Optional[Ansys.Core.Units.Quantity]) -> None:
        """
        Gets or sets the Volume.
        """
        pass

    @property
    def MultiplierEntry(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]:
        """
        Gets or sets the MultiplierEntry.
        """
        return None

    @MultiplierEntry.setter
    def MultiplierEntry(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMMultiplierEntryType]) -> None:
        """
        Gets or sets the MultiplierEntry.
        """
        pass

    @property
    def SupportType(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]:
        """
        Gets or sets the SupportType.
        """
        return None

    @SupportType.setter
    def SupportType(self, value: typing.Optional[Ansys.Mechanical.DataModel.Enums.AMSupportType]) -> None:
        """
        Gets or sets the SupportType.
        """
        pass

    @property
    def Children(self) -> typing.Optional[typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]]:
        """
        Gets the list of children.
        """
        return None

    @property
    def Comments(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Comment]]:
        """
        Gets the list of associated comments.
        """
        return None

    @property
    def Figures(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Figure]]:
        """
        Gets the list of associated figures.
        """
        return None

    @property
    def Images(self) -> typing.Optional[typing.Iterable[Ansys.ACT.Automation.Mechanical.Image]]:
        """
        Gets the list of associated images.
        """
        return None

    @property
    def ObjectId(self) -> typing.Optional[int]:
        """
        ObjectId property.
        """
        return None

    @property
    def Name(self) -> typing.Optional[str]:
        """
        Name property.
        """
        return None

    @Name.setter
    def Name(self, value: typing.Optional[str]) -> None:
        """
        Name property.
        """
        pass

    @property
    def Parent(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Parent property.
        """
        return None

    @property
    def GroupingFolder(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        GroupingFolder property.
        """
        return None

    @property
    def ObjectTags(self) -> typing.Optional[typing.Iterable[Ansys.Mechanical.DataModel.Interfaces.IObjectTag]]:
        """
        ObjectTags property.
        """
        return None

    @property
    def IconName(self) -> typing.Optional[str]:
        """
        IconName property.
        """
        return None

    @property
    def InternalObject(self) -> typing.Optional[typing.Any]:
        """
        Gets the internal object. For advanced usage only.
        """
        return None

    @property
    def ClsId(self) -> typing.Optional[int]:
        """
        ClsId property.
        """
        return None

    @property
    def AttachedRefs(self) -> typing.Optional[typing.List[int]]:
        """
        AttachedRefs property.
        """
        return None

    @property
    def Properties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties for this object.
            
        """
        return None

    @property
    def VisibleProperties(self) -> typing.Optional[tuple[Ansys.ACT.Automation.Mechanical.Property]]:
        """
        
            Gets the list of properties that are visible for this object.
            
        """
        return None

    @property
    def State(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.Legacy.State]:
        """
        State property.
        """
        return None

    @property
    def ObjectState(self) -> typing.Optional[Ansys.Mechanical.DataModel.Enums.ObjectState]:
        """
        ObjectState property.
        """
        return None

    @typing.overload
    def __init__(self, internalObject: typing.Any) -> None:
        ...

    @typing.overload
    def __init__(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        __init__ method.
        """
        pass

    def AddCommandSnippet(self) -> Ansys.ACT.Automation.Mechanical.CommandSnippet:
        """
        Creates a new CommandSnippet
        """
        pass

    def Delete(self) -> None:
        """
        Run the Delete action.
        """
        pass

    @typing.overload
    def GetChildren(self, recurses: bool, children: typing.List[ChildrenType]) -> typing.List[ChildrenType]:
        ...

    @typing.overload
    def GetChildren(self, category: Ansys.Mechanical.DataModel.Enums.DataModelObjectCategory, recurses: bool, children: typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]) -> typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        ...

    def GetChildren(self, *args: typing.Any) -> typing.List[ChildrenType] | typing.List[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        Gets the list of children, filtered by type.
        """
        pass

    def AddComment(self) -> Ansys.ACT.Automation.Mechanical.Comment:
        """
        Creates a new child Comment.
        """
        pass

    def AddFigure(self) -> Ansys.ACT.Automation.Mechanical.Figure:
        """
        Creates a new child Figure.
        """
        pass

    def AddImage(self, filePath: str) -> Ansys.ACT.Automation.Mechanical.Image:
        """
        
            Creates a new child Image.
            If a filePath is provided, the image will be loaded from that file,
            if not, the image will be a screen capture of the Geometry window.
            
        """
        pass

    def Equals(self, other: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def GetObjectData(self, info: System.Runtime.Serialization.SerializationInfo, context: System.Runtime.Serialization.StreamingContext) -> None:
        """
        GetObjectData method.
        """
        pass

    def GetPath(self) -> str:
        """
        GetPath method.
        """
        pass

    def GetIconFile(self) -> System.Byte:
        """
        GetIconFile method.
        """
        pass

    def Activate(self) -> None:
        """
        Activate the current object.
        """
        pass

    def CopyTo(self, other: Ansys.ACT.Automation.Mechanical.DataModelObject) -> None:
        """
        
            Copies all visible properties from this object to another.
            
        """
        pass

    def GetDetailsView(self) -> Ansys.ACT.Automation.Mechanical.DetailsViewData:
        """
        GetDetailsView method.
        """
        pass

    def Copy(self) -> None:
        """
        
            Copies the current DataModelObject.
            
        """
        pass

    def Cut(self) -> None:
        """
        
            Cuts the current DataModelObject.
            
        """
        pass

    def Paste(self) -> None:
        """
        
            Pastes to the current DataModelObject context.
            
        """
        pass

    def Duplicate(self) -> Ansys.Mechanical.DataModel.Interfaces.IDataModelObject:
        """
        
            Creates a copy of the current DataModelObject.
            
        """
        pass

    def GroupAllSimilarChildren(self) -> None:
        """
        Run the GroupAllSimilarChildren action.
        """
        pass

    def GroupSimilarObjects(self) -> Ansys.ACT.Automation.Mechanical.TreeGroupingFolder:
        """
        Run the GroupSimilarObjects action.
        """
        pass

    def RemoveFromGroup(self) -> None:
        """
        Run the RemoveFromGroup action. Throws exception if the object is not in a grouping folder.
        """
        pass

    def GetPropertyName(self, dispId: int) -> str:
        """
        GetPropertyName method.
        """
        pass

    def GetPropertyValue(self, name: str) -> typing.Any:
        """
        GetPropertyValue method.
        """
        pass

    @typing.overload
    def IsPropertyVisible(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyVisible(self, propName: str) -> bool:
        ...

    def IsPropertyVisible(self, *args: typing.Any) -> bool:
        """
        IsPropertyVisible method.
        """
        pass

    @typing.overload
    def IsPropertyEditable(self, dispId: int) -> bool:
        ...

    @typing.overload
    def IsPropertyEditable(self, propName: str) -> bool:
        ...

    def IsPropertyEditable(self, *args: typing.Any) -> bool:
        """
        IsPropertyEditable method.
        """
        pass

    def GetVisiblePropertyNames(self) -> typing.List[str]:
        """
        GetVisiblePropertyNames method.
        """
        pass

    def GetVisibleProperties(self) -> typing.List[System.Reflection.PropertyInfo]:
        """
        GetVisibleProperties method.
        """
        pass

    def GetAllProperties(self) -> typing.List[Ansys.ACT.Automation.Mechanical.AutomationPropertyWrapper]:
        """
        GetAllProperties method.
        """
        pass

    def PropertyByName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its unique name.
            
        """
        pass

    def PropertyByAPIName(self, name: str) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        
            Get a property by its API name.
            If multiple properties have the same API Name, only the first property with that name will be returned.
            
        """
        pass

    def PropertyById(self, dispId: int) -> Ansys.ACT.Automation.Mechanical.Property:
        """
        PropertyById method.
        """
        pass

    def CreateParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Creates a new parameter for a Property.
            
        """
        pass

    def GetParameter(self, propName: str) -> Ansys.ACT.Interfaces.Mechanical.IParameter:
        """
        
            Gets the parameter corresponding to the given property.
            
        """
        pass

    def RemoveParameter(self, propName: str) -> None:
        """
        
            Removes the parameter from the parameter set corresponding to the given property.
            
        """
        pass

    def GetAPIName(self, dispId: int) -> str:
        """
        
            Property name bound to dispId.
            
        """
        pass

    def GetEnumName(self, enumType: type, value: int, dispId: int) -> str:
        """
        
            Enum name bound to value
            
        """
        pass

    def InitializeLifetimeService(self) -> typing.Any:
        """
        InitializeLifetimeService method.
        """
        pass

    def CreateObjRef(self, requestedType: type) -> System.Runtime.Remoting.ObjRef:
        """
        CreateObjRef method.
        """
        pass

    def GetLifetimeService(self) -> typing.Any:
        """
        GetLifetimeService method.
        """
        pass


