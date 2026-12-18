"""Table module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys


class ImportFormat(Enum):
    """
    
            Specifies how to interpret the variable data source.
            
    """

    Automatic = 0
    Delimited = 1
    FixedWidth = 2

class TableRefreshImportOn(Enum):
    """
    Allows control on when an import should be refreshed.
    """

    BeforeSolve = 1
    None_ = 0

class VariableClassification(Enum):
    """
    
             This enum represents the classification of variables that can be represented by Table
             variables/columns.
            
             A full variable definition requires both a  and an
             .
            
             The explicit enum values need to be kept in-sync with the Typescript enumeration of the
             same name in the frontend Angular project.
             
    """

    Unclassified = 0
    Independent = 1
    Real = 2
    Imaginary = 3
    RealComponentGroup = 200
    Real_i = 201
    Real_j = 202
    Real_k = 203
    ImaginaryComponentGroup = 300
    Imaginary_i = 301
    Imaginary_j = 302
    Imaginary_k = 303

class VariableType(Enum):
    """
    
            An enumeration of the different variable types supported by the tabular data
             implementation "Ansys.ACT.Automation.Mechanical.Table.Column".
            
    """

    Unknown = 0
    Acceleration = 1
    Angle = 2
    Dimensionless = 3
    Frequency = 4
    Force = 5
    ID = 6
    Pressure = 7
    HeatTransferCoefficient = 8
    Stress = 9
    Temperature = 10
    AverageFilmTemperature = 11
    BulkTemperature = 12
    SurfaceTemperature = 13
    DifferenceBetweenSurfaceAndBulkTemperature = 14
    Length = 15
    ThetaCoordinate = 16
    Time = 17
    XCoordinate = 18
    YCoordinate = 19
    ZCoordinate = 20
    Strain = 21
    StrainScalingFactor = 22
    HeatFlux = 23
    HeatGeneration = 24
    HeatTransferRate = 25
    RotationalVelocityVectorAmplitude = 26
    RotationalAccelerationVectorAmplitude = 27
    CyclicSectorNumber = 28
    ElementNumber = 29
    GeometricGap = 30
    HarmonicBasedLoad = 31
    MultistageHarmonicIndex = 32
    NodeNumber = 33
    PhaseShift = 34
    Velocity = 35
    Torque = 36
    TranslationalStiffness = 37
    TranslationalDamping = 38
    RotationalStiffness = 39
    RotationalDamping = 40
    Power = 41
    Stiffness = 42

