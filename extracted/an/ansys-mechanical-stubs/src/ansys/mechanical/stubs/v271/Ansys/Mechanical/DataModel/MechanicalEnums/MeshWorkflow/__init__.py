"""MeshWorkflow module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys


class ControlDataDefinedByType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of the definition for the control data of the specific control.
    """

    BySettings = 1
    ByOutcome = 1
    ByValue = 0

class MaterialPointDefineByType(Enum):
    """
    This enum is referenced in Material Point controls. It specifies how the material point location is defined.
    """

    Location = 1
    CoordinateSystem = 2
    GeometrySelection = 3

class CheckpointDefinitionType(Enum):
    """
    To select the MeshWorkflow Process Entity Type.
    """

    Disabled = 1
    Enabled = 2
    Undefined = 0
    UserDefined = 3

class ControlType(Enum):
    """
    To select the mesh workflow control type.
    """

    SymmetryCyclicRegion = 56
    SymmetryCyclicRegionGenericBoundaries = 57
    AddPrescribedPoints = 103
    AddPrescribedPointsFromFile = 104
    AdvancedTessellationDiagnostics = 161
    AdvancedTopologyDiagnostics = 183
    UserNamesAdvancedTopologyDiagnostics = 184
    AspectRatioValidation = 207
    ZoneMaterialAssignment = 14
    ZoneThicknessAssignment = 15
    AutoBlock = 192
    AutoBlockAutoPlanarCut = 194
    AutoBlockExistingLoopsCut = 196
    AutoBlockManualPlanarCut = 195
    AutoBlockUserNames = 193
    AutoQuadConversion = 173
    AutoQuadHoleAndFeatureTreatment = 169
    AutoQuadMeshing = 172
    AutoQuadTopologyDefeature = 171
    AutoQuadTopologyRepair = 170
    AutoRepair = 145
    Checkpoint = 3
    HoleClosing = 143
    ShortEdgeCollapse = 140
    Connect = 128
    ConnectMultiTolerances = 129
    ConnectFacePairs = 130
    CuboidalEnclosure = 10
    PartEnclosure = 7
    HemiCuboidalEnclosure = 237
    HemisphereEnclosure = 9
    IrregularShapeConvexEnclosure = 11
    IrregularShapeHemiConvexEnclosure = 12
    SphericalEnclosure = 8
    CustomNamesEnclosure = 13
    TopologyCreation = 19
    SingleZoneCreation = 36
    Custom = 1
    CyclicRegionDiagnostics = 162
    Delete = 6
    InteriorVertexDeletion = 147
    TopologyDeletion = 20
    ZonePropertiesDeletion = 17
    DetectClusters = 215
    DetectContactPairs = 216
    FilletDetection = 214
    CylindricalScalingMorphing = 43
    FilletMorphing = 48
    FlexPCBMorphing = 49
    FlexPCBMorphingBendDefinition = 50
    FlexPCBMorphingBendDefinitionEdgeBased = 52
    FlexPCBMorphingBendDefinitionPointBased = 51
    OffsetMorphing = 47
    RotationMorphing = 46
    SlidingConstraintLine = 55
    SlidingConstraintPlane = 53
    SlidingConstraintSurface = 54
    SphericalScalingMorphing = 44
    TranslationMorphing = 45
    DomainStatistics = 239
    EdgeMerging = 229
    ConstantSizeEdgeMesher = 71
    EdgeBiasingEdgeMesher = 73
    SizeFieldEdgeMesher = 72
    EdgeSplittingLocation = 226
    EdgeSplittingNumberOfSegments = 227
    EdgeSplittingUserNames = 228
    ElementQualityValidation = 206
    Extrusion = 28
    ScalingExtrusion = 29
    CustomNamesExtrusion = 30
    FaceMergingControl = 235
    FaceSplittingMidEdge = 232
    FaceSplittingPlane = 231
    FaceSplittingTwoVertices = 233
    FaceSplittingUserNames = 234
    UserNamesFailedTopology = 186
    AnnularHoleFilling = 33
    HoleFilling = 32
    Fuse = 131
    FuseMultiTolerances = 132
    GrainsGeneration = 39
    GrainsGenerationCylinder = 42
    GrainsGenerationEllipsoid = 41
    GrainsGenerationHex = 168
    GrainsGenerationSphere = 40
    ImageGeneration = 218
    ImageGenerationOrbitCamera = 220
    ImageGenerationPointCamera = 219
    HoleDetection = 151
    IGASolverFileExport = 175
    IGASplineConversion = 174
    CADImport = 121
    CADOptionsDomainCreation = 127
    CADOptionsDiscovery = 126
    CADOptionsParasolid = 123
    CADOptionsSTL = 122
    CADOptionsStride = 124
    CADOptionsWorkbench = 125
    ImproveSurfaceMeshCleanUp = 99
    ImproveSurfaceMeshSecondOrderConversion = 95
    ImproveSurfaceMeshProjectionOnGeometry = 97
    ResolveIntersections = 98
    ImproveSurfaceMeshQuadsToTrianglesSplitting = 96
    ImproveVolumeMeshAutoNodeMove = 100
    ImproveVolumeMeshSecondOrderConversion = 101
    Interactive = 134
    JacobianRatioCornerNodesValidation = 209
    JacobianRatioGaussPointsValidation = 210
    JacobianRatioMAPDLValidation = 208
    LabelAdditionByExpression = 165
    LabelAdditionByProximity = 164
    LabelAdditionByScope = 163
    LabelRemovalByScope = 166
    LeakPrevention = 110
    HintMorphing = 63
    PlaneProjectionMorphing = 64
    SourceTargetMorphing = 62
    MaterialPoint = 111
    FaceMerging = 136
    MergeNodes = 152
    MergeOverlappingFaces = 133
    PartsMerging = 135
    VolumesMerging = 35
    MeshCheckValidation = 213
    MeshReplication = 102
    EditMeshMergeFaces = 191
    EditMeshSeparateFaces = 190
    MeshStatistics = 238
    MeshValidation = 203
    LoadRecording = 68
    AdvancedScopeMorphing = 65
    PlaybackMorphing = 70
    RecordingMorphing = 67
    SaveMorphing = 69
    AdvancedSolverMorphing = 66
    EdgeBiasingMultiZoneMesher = 91
    InflationMultiZoneMesher = 90
    MappedMeshingMultiZoneMesher = 92
    MatchControlMultiZoneMesher = 93
    TopologyProtectionMultiZoneMesher = 94
    ConstantSizeMultiZoneSurfaceMesher = 86
    SizeFieldMultiZoneSurfaceMesher = 87
    ConstantSizeMultiZoneVolumeMesher = 88
    SizeFieldMultiZoneVolumeMesher = 89
    UserNamesNewTopology = 185
    NumberOfDivisionsOnEdges = 118
    PartialDefeature = 138
    HolePatching = 34
    FacePinching = 142
    TopologyProtection = 144
    PyPrimeMeshScript = 113
    PythonScript = 112
    PythonVariable = 114
    MeshImport = 4
    SharpAngleFaceRemoval = 141
    ThinFaceRemoval = 139
    RenameZone = 37
    EdgesOfFacesRepair = 148
    ResolveSurfaceOverlaps = 149
    ResolveSurfaceOverlaps_MultiTolerances = 150
    RevertSurfaceOrientation = 38
    Revolve = 31
    SALEControlPoints = 156
    SALETrim = 182
    SetSOLSH190 = 18
    Setup = 2
    ZonePropertySetting = 16
    SkewnessValidation = 205
    CheckSlicedLayers = 200
    MeshLayerCreation = 187
    DeleteTrappedSlices = 199
    ImproveSlicedPart = 197
    PostSlicePart = 198
    SolderBallCreation = 188
    UserNamesSolderBall = 189
    SolidIGAGeometryImport = 176
    SolidIGAPhysicalSpaceMapping = 181
    SolidIGASolverFileImport = 178
    SolidIGASplineCreation = 177
    SolidIGATetMeshCreation = 179
    SolidIGATetMeshRefinement = 180
    SolidIGATriMeshCreation = 240
    StackableBodiesDetection = 153
    UserNamesStackableBodiesDetection = 154
    StackerVolumeFlattening = 115
    UserNamesStackerVolumeFlattening = 116
    StackerVolumeMeshing = 117
    StackerDiagnostics = 155
    EdgeSuppression = 137
    InteriorEdgeSuppression = 146
    SurfaceDiagnostics = 157
    UserNamesSurfaceDiagnostics = 158
    QuadMeshAdvancedOptions = 77
    ConstantSizeSurfaceMesh = 74
    QuadBoundaryLayer = 78
    SizeFieldSurfaceMesher = 75
    WrapSpecificSurfaceMesh = 76
    NumenSurfaceMesher = 236
    TetCollapseValidation = 211
    TopologyDiagnostics = 159
    UserNamesTopologyDiagnostics = 160
    TopologyMergeVolumes = 230
    TopologyValidation = 204
    TransformAligning = 61
    TransformRotation = 59
    TransformSphericalScaling = 60
    TransformTranslation = 58
    TubeSplitting = 167
    Undefined = 0
    Verticalize = 119
    VerticalizeAdvanced = 120
    VolumeExtraction = 79
    ConstantSizeVolumeMesh = 82
    GeometricVolumeMesher = 80
    HexDominant = 85
    PrismsAdvanced = 84
    PrismsGeneration = 83
    SizeFieldVolumeMesher = 81
    AutoNodeMove = 202
    ImproveTetrahedrons = 201
    VolumeSplittingAdvanced = 222
    VolumeSplittingBlend = 225
    VolumeSplittingLoop = 224
    VolumeSplittingPlane = 223
    VolumeSplittingUserNames = 221
    VolumetricSizeFieldBOI = 26
    VolumetricSizeFieldCurvature = 24
    VolumetricSizeFieldLoad = 22
    VolumetricSizeFieldMaxSize = 23
    VolumetricSizeFieldProximity = 25
    VolumetricSizeFieldSave = 27
    UserNamesVolumetricSizeField = 21
    WarpingAngleValidation = 212
    WeldCreation = 217
    ConstantFidelityWrapper = 107
    ConstantSizeWrap = 105
    GeometryFidelity = 106
    SizeFieldWrap = 108
    CustomNamesWrap = 109
    MeshExport = 5

class CuboidCenterDefinitionType(Enum):
    """
    This enum specifies the type of cuboid center modality being configured. Based on the type of cuboid center modality, different rules are applied which define the applicable list of modality data to be used for creating a cuboidal enclosure.
    """

    Centered = 1
    Undefined = 0
    UserDefined = 2

class DataTransferType(Enum):
    """
    This enum is referenced in the "Output" tree node and defines how the generated Mesh Workflow data should be transferred back into Mechanical geometry part(s) together with the associated mesh.
    """

    ByTopology = 1
    ByZones = 2
    ProgramControlled = 0

class DecompositionType(Enum):
    """
    This enum is referenced in MultiZone mesher controls. It specifies the decomposition type used to generate the MultiZone mesh.
    """

    Aggressive = 3
    AllFree = 1
    AxisSweep = 6
    CartSweep = 5
    ProgramControlled = 7
    Standard = 2
    ThinSweep = 4
    Unspecified = 0

class DefeatureToleranceDefineBy(Enum):
    """
    This enum is referenced in MultiZone mesher controls. It specifies how the MultiZone Defeature Tolerance is defined.
    """

    ProgramControlled = 1
    UserDefined = 2

class EdgeBiasingDefineBy(Enum):
    """
    This enum specifies how the edge sizing is defined when applying Edge Biasing.
    """

    NumberOfDivisions = 2
    ElementSize = 1
    Unspecified = 0

class EdgeBiasingType(Enum):
    """
    This enum specifies the MultiZone Edge Biasing type to apply.
    """

    EndToStart = 5
    InwardGrowth = 2
    OutwardGrowth = 3
    StartToEnd = 4
    Unspecified = 0
    Uniform = 1

class FreeFaceMeshType(Enum):
    """
    This enum is referenced in MultiZone mesher controls. It specifies the element type for the MultiZone free face mesh.
    """

    AllQuads = 4
    AllTris = 3
    OneTri = 1
    SomeTris = 2

class FreeVolumeMeshType(Enum):
    """
    This enum is referenced in MultiZone mesher controls. It specifies how free blocks are treated by the MultiZone meshing algorithm.
    """

    NotAllowed = 1
    TetraPyramid = 2

class HemisphereCenterDefinitionType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of hemisphere center modality being configured. Based on the type of an hemisphere center modality different rules are applied which define the applicable list of modality data to be used for creating a hemispherical enclosure.
    """

    Centered = 1
    Undefined = 0
    UserDefined = 2

class HemisphereOrientationDefinitionType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of hemisphere orientation modality being configured.
    """

    NegativeX = 4
    NegativeY = 5
    NegativeZ = 6
    PositiveX = 1
    PositiveY = 2
    PositiveZ = 3
    Undefined = 0

class MaterialPointType(Enum):
    """
    To select the MeshWorkflow Surface Scope Modality Type.
    """

    Exclude = 2
    Include = 1
    Undefined = 0

class MergeNodesToleranceType(Enum):
    """
    This enum specifies the merge nodes tolerance type to be used when executing Merge Nodes operation.
    """

    Absolute = 1
    Relative = 2

class MeshEntityType(Enum):

    Edge = 2
    Face = 3
    Node = 1
    Unspecified = 0
    Volume = 4

class MeshFlowControl(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the mesh flow control being configured.
    """

    Global = 2
    None_ = 1
    Undefined = 0

class MorphingBiasingType(Enum):
    """
    This enum specifies the biasing type to apply for the morphing operation.
    """

    Disabled = 1
    PreserveFixed = 2
    PreserveFixedAndMovable = 4
    PreserveMovable = 3
    Unspecified = 0

class MorphingSolverType(Enum):
    """
    This enum specifies the interpolator to use for a morphing operation.
    """

    Fast = 1
    Linear = 2
    Smooth = 3
    Unspecified = 0

class OperationType(Enum):
    """
    This enum is referenced in the “Step” tree node and reflects the type of operation being configured. Based on the type of an operation different rules are applied which define the applicable list of controls and outcomes which can be added.
    """

    AddPrescribedPoints = 37
    AutoBlock = 77
    AutoQuadConvertToAllQuad = 65
    AutoQuadDefeature = 63
    AutoQuadMesher = 64
    AutoQuadRepair = 62
    AutoQuadTreatHolesAndFeatures = 61
    AutoRepairTopology = 53
    Checkpoint = 2
    Connect = 46
    CreateEnclosure = 7
    AddLabels = 58
    CreateSolderBall = 75
    CreateTopology = 9
    CreateVolumetricSizeField = 11
    CreateWelds = 87
    CreateZones = 18
    Custom = 1
    DecomposeTopology = 60
    Delete = 6
    DeleteTopology = 10
    DetectContactPairs = 47
    DetectFillets = 85
    DetectHoles = 54
    DetectModelComponents = 86
    DetectStackableBodies = 42
    CreateEdgeMesh = 28
    ExtractVolumes = 30
    Extrude = 13
    FillHoles = 15
    Fuse = 48
    GenerateGrains = 21
    GenerateImages = 88
    IGAConvertToSpline = 66
    IGAExportSolverFile = 67
    ImportCAD = 45
    ImproveSurfaceMesh = 34
    ImproveVolumeMesh = 35
    Interactive = 50
    LoadRecording = 25
    ManageZoneProperties = 8
    Match = 24
    MergeEdges = 91
    MergeFaces = 94
    MergeNodes = 55
    MergeOverlappingFaces = 49
    MergeParts = 51
    MergeVolumes = 17
    ReplicateMesh = 36
    EditMesh = 76
    ModelDiagnostics = 57
    ModifySurfaceOrientations = 20
    ModifyZones = 19
    Morph = 22
    MorphPlayback = 27
    MultiZoneSurfaceMesher = 32
    MultiZoneVolumeMesher = 33
    PatchHoles = 16
    Python = 39
    ImportMesh = 4
    RemoveLabels = 59
    RepairTopology = 52
    Revolve = 14
    SALEGenerateMesh = 56
    SaveRecording = 26
    SaveVolumetricSizeField = 12
    SetupEnvironment = 3
    SlicerCheckSlicedLayers = 81
    SlicerCreateMeshLayers = 74
    SlicerDeleteTrappedSlices = 80
    SlicerImproveSlicedPart = 78
    SlicerPostSlicePart = 79
    SolidIGACreateSplines = 69
    SolidIGACreateTetMesh = 71
    SolidIGACreateTriMesh = 95
    SolidIGAImportGeometry = 68
    SolidIGAImportSolverFile = 70
    SolidIGAMapToPhysicalSpace = 73
    SolidIGARefineTetMesh = 72
    SplitEdges = 90
    SplitFaces = 93
    SplitVolumes = 89
    StackerFlattenVolume = 40
    StackerDiagnostics = 43
    StackerMeshVolume = 41
    CreateSurfaceMesh = 29
    TopologyMergeVolumes = 92
    Transform = 23
    Undefined = 0
    ValidateMesh = 84
    Verticalize = 44
    CreateVolumeMesh = 31
    VolumeMeshToolAutoNodeMove = 83
    VolumeMeshToolImproveTetrahedrons = 82
    Wrap = 38
    ExportMesh = 5

class OutcomeType(Enum):
    """
    This enum is referenced in the “Outcome” tree node and reflects the type of outcome being configured. Based on the type of an outcome different rules are applied which define the applicable list of outcome data to be used.
    """

    PreviewCyclicRegion = 44
    AdvancedTessellationDiagnostics = 10
    AdvancedTopologyDiagnostics = 37
    Checkpoint = 3
    CSVProcessingInfo = 30
    Custom = 1
    CyclicRegionDiagnostics = 11
    DomainStatistics = 61
    EdgeZoneScope = 19
    EnclosureExternalScope = 15
    EnclosureInternalScope = 14
    EnclosureScope = 13
    EvaluatedInputScope = 62
    ExtrusionEndScope = 17
    ExtrusionStartScope = 16
    FaceZoneScope = 20
    FailedTopology = 39
    FailureInfo = 12
    InternalVolumeZoneScope = 22
    MergeNodes = 31
    MeshStatistics = 60
    MultiZoneSurfaceMesherDiagnostics = 48
    MultiZoneVolumeMesherDiagnostics = 47
    NewTopology = 38
    NonStackableBodies = 26
    NonStackableEdges = 28
    NonStackableFaces = 27
    Performance = 2
    PreviewMorph = 40
    PreviewResolveSurfaceOverlaps = 42
    PreviewSplitVolumes = 43
    PreviewSurfaceMesher = 41
    PythonTraceback = 18
    QualityMetrics = 7
    Recording = 6
    Scope = 4
    SizeFieldName = 5
    SolderBallBottomPad = 46
    SolderBallTopPad = 45
    StackerBaseEdge = 24
    StackerBaseFace = 23
    StackerDiagnostics = 32
    StackerSeedFace = 25
    SurfaceDiagnostics = 8
    TopologyCountChange = 36
    TopologyDiagnostics = 9
    TubeSplittingCaps = 35
    TubeSplittingFaces = 33
    TubeSplittingVolumes = 34
    Undefined = 0
    ValidateMeshAspectRatioWarning = 53
    ValidateMeshElementQualityWarning = 52
    ValidateMeshError = 49
    ValidateMeshJacobianRatioCornerNodesWarning = 55
    ValidateMeshJacobianRatioGaussPointsWarning = 56
    ValidateMeshJacobianRatioMAPDLWarning = 54
    ValidateMeshSkewnessWarning = 51
    ValidateMeshTetCollapseWarning = 57
    ValidateMeshWarning = 50
    ValidateMeshWarpingAngleWarning = 58
    VolumeZoneScope = 21
    WarningInfo = 29

class PrismOffsetType(Enum):
    """
    Specifies the offset method used to define the prism layer thickness.
    """

    AspectRatio = 2
    LastAspectRatio = 3
    Undefined = 0
    Uniform = 1

class ProximityType(Enum):

    Closest = 1
    Radius = 2
    Unspecified = 0

class ScopeDefinedByType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects how a scope is being defined. Based on the type of a scope definition different rules are applied which define the applicable list of scope definitions to be used.
    """

    Outcome = 1
    Value = 0

class ScopeType(Enum):
    """
    To select the MeshWorkflow Process Entity Type.
    """

    ElementSet = 5
    Label = 2
    MaterialPoint = 4
    MeshElementType = 6
    Part = 1
    Undefined = 0
    Zone = 3

class SemistructuredPatternType(Enum):
    """
    This enum is referenced in MultiZone mesher Mapped Meshing controls. It specifies the Semistructured Pattern Type used to generate the mapped mesh.
    """

    Circle = 2
    HalfCircle = 3
    QuarterCircle = 4
    Transition = 1
    Unspecified = 0

class SeparateFacesStrategyType(Enum):
    """
    Specifies the strategy to be used to separate the scoped mesh faces.
    """

    Angle = 1
    Region = 3
    SeedFace = 2

class SettingsType(Enum):
    """
    A SettingsType allows the user to add the additional specific Settings type entries to the Steps. The additional entries can be set by the user to automatically define the attributes of different operation Controls.
    """

    Acoustic = 2
    Attachment = 3
    Custom = 1
    Global = 5
    MeshValidation = 7
    Slicer = 6
    Stacker = 4
    Undefined = 0

class SolderBallShapeType(Enum):
    """
    This enum specifies the shape of the created solder ball.
    """

    Sphere = 1
    Torus = 2
    Unspecified = 0

class SphereCenterDefinitionType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of sphere center modality being configured. Based on the type of an sphere center modality different rules are applied which define the applicable list of modality data to be used for creating a spherical enclosure.
    """

    Centered = 2
    Minimal = 1
    Undefined = 0
    UserDefined = 3

class StackerEdgeBiasType(Enum):
    """
    Specifies a Stacker edge bias type to be used while edge meshing along the stacking direction.
    """

    BottomToTop = 4
    InwardGrowth = 2
    OutwardGrowth = 3
    TopToBottom = 5
    Unspecified = 0
    Uniform = 1

class SurfaceMeshType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of surface mesh being configured.
    """

    AllQuads = 3
    QuadDominant = 2
    Quadrilaterals = 4
    Triangles = 1
    Unspecified = 0

class SurfaceScopeModalityType(Enum):
    """
    This enum specifies how the morphable area is automatically computed for a morphing operation.
    """

    Distance = 2
    Rings = 1
    Undefined = 0

class TriangleCountReductionMode(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the mode of triangle count reduction during surface meshing.
    """

    Aggressive = 3
    Conservative = 2
    None_ = 1
    Undefined = 0

class ValidateMeshType(Enum):
    """
    Specifies the geometry type that is checked for quality metrics.
    """

    Solid = 2
    SolidSurface = 3
    Surface = 1
    Unspecified = 0

class VolumeMeshType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of volume mesh being configured.
    """

    HexCore = 3
    Polyhedral = 2
    Tetrahedral = 1
    Undefined = 0

class WorkflowType(Enum):
    """
    This enum is referenced in the “Steps” tree node and reflects the type of workflow being configured. Based on the type of workflow different rules are applied which define the applicable order and type of operations which can be added.
    """

    AllQuadSurfaceIGA = 13
    BEMAcoustics = 9
    Custom = 1
    DirectMorphing = 2
    FEMAcousticsExternal = 4
    FEMAcousticsFSI = 6
    FEMAcousticsFSISingleBody = 7
    FEMAcousticsFSISingleBodyCutPlane = 8
    FEMAcousticsInternal = 5
    MatchMorphing = 3
    MicrostructureMeshing = 10
    SALE = 12
    Slicer = 15
    SolidIGA = 14
    Stacker = 11
    TetMeshing_PatchConformal = 16
    TetMeshing_PatchIndependent = 17
    Undefined = 0

class WrapperRegionType(Enum):
    """
    This enum is referenced in the 'Control' tree node and reflects the type of wrapper region being configured.
    """

    External = 2
    LargestInternal = 3
    MaterialPoint = 1
    Undefined = 0

