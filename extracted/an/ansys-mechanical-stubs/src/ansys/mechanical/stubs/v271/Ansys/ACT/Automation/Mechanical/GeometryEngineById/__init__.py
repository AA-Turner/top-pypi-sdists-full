"""GeometryEngineById module."""
from __future__ import annotations
import typing
if typing.TYPE_CHECKING:
    import Ansys


class OrientedFace(object):

    @property
    def Face(self) -> typing.Optional[int]:
        """
        Face property.
        """
        return None

    @Face.setter
    def Face(self, value: typing.Optional[int]) -> None:
        """
        Face property.
        """
        pass

    @property
    def VolumePlacement(self) -> typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine.EulerOperator.OrientedFace.VolumePlacement]:
        """
        VolumePlacement property.
        """
        return None

    @VolumePlacement.setter
    def VolumePlacement(self, value: typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine.EulerOperator.OrientedFace.VolumePlacement]) -> None:
        """
        VolumePlacement property.
        """
        pass

    def __init__(self, face: int, sense: Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine.EulerOperator.OrientedFace.VolumePlacement) -> None:
        """
        Constructs an OrientedFace from a face and volume placement specification.
        """
        pass


class OrientedEdge(object):

    @property
    def Edge(self) -> typing.Optional[int]:
        """
        Edge property.
        """
        return None

    @Edge.setter
    def Edge(self, value: typing.Optional[int]) -> None:
        """
        Edge property.
        """
        pass

    @property
    def FacePlacement(self) -> typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine.EulerOperator.OrientedEdge.FacePlacement]:
        """
        FacePlacement property.
        """
        return None

    @FacePlacement.setter
    def FacePlacement(self, value: typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine.EulerOperator.OrientedEdge.FacePlacement]) -> None:
        """
        FacePlacement property.
        """
        pass

    def __init__(self, edge: int, sense: Ansys.Mechanical.DataModel.MechanicalEnums.GeometryEngine.EulerOperator.OrientedEdge.FacePlacement) -> None:
        """
        Constructs an OrientedEdge from an edge and face placement specification.
        """
        pass


class Loop(object):

    @property
    def Capacity(self) -> typing.Optional[int]:
        """
        Capacity property.
        """
        return None

    @Capacity.setter
    def Capacity(self, value: typing.Optional[int]) -> None:
        """
        Capacity property.
        """
        pass

    @property
    def Count(self) -> typing.Optional[int]:
        """
        Count property.
        """
        return None

    @property
    def Item(self) -> typing.Optional[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]:
        """
        Item property.
        """
        return None

    @Item.setter
    def Item(self, value: typing.Optional[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        """
        Item property.
        """
        pass

    @typing.overload
    def __init__(self) -> None:
        ...

    @typing.overload
    def __init__(self, orientedEdges: typing.Iterable[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        ...

    def __init__(self, *args: typing.Any) -> None:
        """
        Constructs an empty loop.
        """
        pass

    @classmethod
    def FromGeoLoop(cls, geoLoop: Ansys.ACT.Interfaces.Geometry.IGeoLoop) -> Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.Loop:
        """
        Constructs a loop from an IGeoLoop.
        """
        pass

    def Add(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> None:
        """
        Add method.
        """
        pass

    def AddRange(self, collection: typing.Iterable[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        """
        AddRange method.
        """
        pass

    def AsReadOnly(self) -> System.Collections.ObjectModel.ReadOnlyCollection[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]:
        """
        AsReadOnly method.
        """
        pass

    @typing.overload
    def BinarySearch(self, index: int, count: int, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, comparer: System.Collections.Generic.IComparer[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    @typing.overload
    def BinarySearch(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> int:
        ...

    @typing.overload
    def BinarySearch(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, comparer: System.Collections.Generic.IComparer[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    def BinarySearch(self, *args: typing.Any) -> int:
        """
        BinarySearch method.
        """
        pass

    def Clear(self) -> None:
        """
        Clear method.
        """
        pass

    def Contains(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> bool:
        """
        Contains method.
        """
        pass

    def ConvertAll(self, converter: System.Converter[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge,TOutput]) -> typing.List[TOutput]:
        """
        ConvertAll method.
        """
        pass

    @typing.overload
    def CopyTo(self, array: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> None:
        ...

    @typing.overload
    def CopyTo(self, index: int, array: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, arrayIndex: int, count: int) -> None:
        ...

    @typing.overload
    def CopyTo(self, array: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, arrayIndex: int) -> None:
        ...

    def CopyTo(self, *args: typing.Any) -> None:
        """
        CopyTo method.
        """
        pass

    def Exists(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> bool:
        """
        Exists method.
        """
        pass

    def Find(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge:
        """
        Find method.
        """
        pass

    def FindAll(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> typing.List[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]:
        """
        FindAll method.
        """
        pass

    @typing.overload
    def FindIndex(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    @typing.overload
    def FindIndex(self, startIndex: int, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    @typing.overload
    def FindIndex(self, startIndex: int, count: int, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    def FindIndex(self, *args: typing.Any) -> int:
        """
        FindIndex method.
        """
        pass

    def FindLast(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge:
        """
        FindLast method.
        """
        pass

    @typing.overload
    def FindLastIndex(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    @typing.overload
    def FindLastIndex(self, startIndex: int, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    @typing.overload
    def FindLastIndex(self, startIndex: int, count: int, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        ...

    def FindLastIndex(self, *args: typing.Any) -> int:
        """
        FindLastIndex method.
        """
        pass

    def ForEach(self, action: System.Action[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        """
        ForEach method.
        """
        pass

    def GetEnumerator(self) -> typing.List.Enumerator[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]:
        """
        GetEnumerator method.
        """
        pass

    def GetRange(self, index: int, count: int) -> typing.List[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]:
        """
        GetRange method.
        """
        pass

    @typing.overload
    def IndexOf(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> int:
        ...

    @typing.overload
    def IndexOf(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, index: int) -> int:
        ...

    @typing.overload
    def IndexOf(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, index: int, count: int) -> int:
        ...

    def IndexOf(self, *args: typing.Any) -> int:
        """
        IndexOf method.
        """
        pass

    def Insert(self, index: int, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> None:
        """
        Insert method.
        """
        pass

    def InsertRange(self, index: int, collection: typing.Iterable[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        """
        InsertRange method.
        """
        pass

    @typing.overload
    def LastIndexOf(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> int:
        ...

    @typing.overload
    def LastIndexOf(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, index: int) -> int:
        ...

    @typing.overload
    def LastIndexOf(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge, index: int, count: int) -> int:
        ...

    def LastIndexOf(self, *args: typing.Any) -> int:
        """
        LastIndexOf method.
        """
        pass

    def Remove(self, item: Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge) -> bool:
        """
        Remove method.
        """
        pass

    def RemoveAll(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> int:
        """
        RemoveAll method.
        """
        pass

    def RemoveAt(self, index: int) -> None:
        """
        RemoveAt method.
        """
        pass

    def RemoveRange(self, index: int, count: int) -> None:
        """
        RemoveRange method.
        """
        pass

    @typing.overload
    def Reverse(self) -> None:
        ...

    @typing.overload
    def Reverse(self, index: int, count: int) -> None:
        ...

    def Reverse(self, *args: typing.Any) -> None:
        """
        Reverse method.
        """
        pass

    @typing.overload
    def Sort(self) -> None:
        ...

    @typing.overload
    def Sort(self, comparer: System.Collections.Generic.IComparer[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        ...

    @typing.overload
    def Sort(self, index: int, count: int, comparer: System.Collections.Generic.IComparer[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        ...

    @typing.overload
    def Sort(self, comparison: System.Comparison[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> None:
        ...

    def Sort(self, *args: typing.Any) -> None:
        """
        Sort method.
        """
        pass

    def ToArray(self) -> Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge:
        """
        ToArray method.
        """
        pass

    def TrimExcess(self) -> None:
        """
        TrimExcess method.
        """
        pass

    def TrueForAll(self, match: System.Predicate[Ansys.ACT.Automation.Mechanical.GeometryEngineById.EulerOperator.OrientedEdge]) -> bool:
        """
        TrueForAll method.
        """
        pass


class ExtrudeResult(object):

    def StartEntity(self, newvalue: typing.Optional[int]) -> None:
        """
        StartEntity property.
        """
        return None

    StartEntity = property(None, StartEntity)

    def EndEntity(self, newvalue: typing.Optional[int]) -> None:
        """
        EndEntity property.
        """
        return None

    EndEntity = property(None, EndEntity)

    def ExtrudedEntity(self, newvalue: typing.Optional[int]) -> None:
        """
        ExtrudedEntity property.
        """
        return None

    ExtrudedEntity = property(None, ExtrudedEntity)

    def __init__(self, startEntity: int, endEntity: int, extrudedEntity: int) -> None:
        """
        __init__ method.
        """
        pass

    def Equals(self, obj: typing.Any) -> bool:
        """
        Equals method.
        """
        pass

    def GetHashCode(self) -> int:
        """
        GetHashCode method.
        """
        pass

    def ToString(self) -> str:
        """
        ToString method.
        """
        pass


