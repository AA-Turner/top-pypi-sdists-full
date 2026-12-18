"""MechanicalEnums module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.MeshWorkflow as MeshWorkflow
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Substructure as Substructure
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.CondensedParts as CondensedParts
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.MorphControl as MorphControl
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.BoundaryConditions as BoundaryConditions
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Materials as Materials
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Common as Common
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.CompositeFailure as CompositeFailure
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine as GeometryEngine
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Charts as Charts
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.ExternalData as ExternalData
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.FluidPenetrationPressure as FluidPenetrationPressure
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Symmetry as Symmetry
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Table as Table
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Fracture as Fracture
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.CrackInitiation as CrackInitiation
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Scripting as Scripting
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.SMARTCrackGrowth as SMARTCrackGrowth
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.SolutionCombination as SolutionCombination
import ansys.mechanical.stubs.v271.Ansys.Mechanical.DataModel.MechanicalEnums.Graphics as Graphics


class GlobalObjectStatus(Enum):
    """
    Global objects have three forms of global association: ObjectActive, ObjectInactive, and ObjectNotApplicable.  
            ObjectActive and ObjectInactive are applied in situations where the use is relevant, like applying a Joint or Contact to a Static Structural Analysis.  
            ObjectNotApplicable is applied in situations where the use is not relevant, such as trying to use a Bolt Pretension in a Thermal Analysis.
    """

    Unspecified = 0
    ObjectActive = 1
    ObjectInactive = 2
    ObjectNotApplicable = 3

class MultizoneMappedMeshType(Enum):
    """
    To select Multizone Mesh Type.
    """

    AllQuad = 0
    QuadTri = 1
    AllTri = 2
    Unspecified = 3

