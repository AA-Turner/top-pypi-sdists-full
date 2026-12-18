"""Labels module."""
from __future__ import annotations
import typing
if typing.TYPE_CHECKING:
    import Ansys


class AnnotationLabel(object):
    """
    
            A class of labels that allows you to place a generic note at a specific location.
            
    """

    @property
    def Position(self) -> typing.Optional[Ansys.Mechanical.Graphics.Point]:
        """
        
            Gets or sets the 3D position of the label.
            
        """
        return None

    @Position.setter
    def Position(self, value: typing.Optional[Ansys.Mechanical.Graphics.Point]) -> None:
        """
        
            Gets or sets the 3D position of the label.
            
        """
        pass

    @property
    def ShowAlways(self) -> typing.Optional[bool]:
        """
        
            Gets or sets whether the label will always be shown in the graphics window, independent of the active object. The default value is False.
            
        """
        return None

    @ShowAlways.setter
    def ShowAlways(self, value: typing.Optional[bool]) -> None:
        """
        
            Gets or sets whether the label will always be shown in the graphics window, independent of the active object. The default value is False.
            
        """
        pass

    @property
    def AssociatedObject(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        AssociatedObject property.
        """
        return None

    @property
    def Color(self) -> typing.Optional[Ansys.ACT.Common.Graphics.Color]:
        """
        Color property.
        """
        return None

    @Color.setter
    def Color(self, value: typing.Optional[Ansys.ACT.Common.Graphics.Color]) -> None:
        """
        Color property.
        """
        pass

    @property
    def Note(self) -> typing.Optional[str]:
        """
        Note property.
        """
        return None

    @Note.setter
    def Note(self, value: typing.Optional[str]) -> None:
        """
        Note property.
        """
        pass

    @property
    def UserLabelPosition(self) -> typing.Optional[float]:
        """
        UserLabelPosition property.
        """
        return None

    @UserLabelPosition.setter
    def UserLabelPosition(self, value: typing.Optional[float]) -> None:
        """
        UserLabelPosition property.
        """
        pass


class ElementNodeProbeScoping(object):
    """
    
            This class defines an element-node probe label scoping.
            
    """

    @property
    def ElementId(self) -> typing.Optional[int]:
        """
        
            Gets the element ID of the probe scoping.
            
        """
        return None

    @property
    def NodeId(self) -> typing.Optional[int]:
        """
        
            Gets the node ID of the probe scoping.
            
        """
        return None


class ElementProbeScoping(object):
    """
    
            This class defines an element-based probe label scoping.
            
    """

    @property
    def ElementId(self) -> typing.Optional[int]:
        """
        
            Gets the element ID of the probe scoping.
            
        """
        return None


class ILabel(object):
    """
    
            This interface contains methods and properties common to all labels.
            
    """

    @property
    def AssociatedObject(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        
            Gets the associated object.
            
        """
        return None

    @property
    def Color(self) -> typing.Optional[Ansys.ACT.Common.Graphics.Color]:
        """
        
            Gets or sets the label's color.
            
        """
        return None

    @Color.setter
    def Color(self, value: typing.Optional[Ansys.ACT.Common.Graphics.Color]) -> None:
        """
        
            Gets or sets the label's color.
            
        """
        pass

    @property
    def Note(self) -> typing.Optional[str]:
        """
        
            Gets or sets the note on the label. The note refers to user-provided text, 
            which is separate from the program-provided information (such as mesh 
            entity IDs and result values). Multi-line notes are supported through the 
            newline character '\n'. If the note consists of more than 10 lines then only 
            the first 10 will be rendered and "..." will be appended to the 10th line. 
            Setting this to None is treated the same way as setting it to an empty string.
            
        """
        return None

    @Note.setter
    def Note(self, value: typing.Optional[str]) -> None:
        """
        
            Gets or sets the note on the label. The note refers to user-provided text, 
            which is separate from the program-provided information (such as mesh 
            entity IDs and result values). Multi-line notes are supported through the 
            newline character '\n'. If the note consists of more than 10 lines then only 
            the first 10 will be rendered and "..." will be appended to the 10th line. 
            Setting this to None is treated the same way as setting it to an empty string.
            
        """
        pass

    @property
    def UserLabelPosition(self) -> typing.Optional[float]:
        """
        
            Get or sets the label's position on the screen
            The position is the tip of the label arrow.
            The position is represented as a double array of size 2,
            Where the first element is the percentage of the x-axis measured from bottom-left.
            Where the second element is the percentage of the y-axis measured from bottom-left.
            Note: This property is not intended for long term use
            
        """
        return None

    @UserLabelPosition.setter
    def UserLabelPosition(self, value: typing.Optional[float]) -> None:
        """
        
            Get or sets the label's position on the screen
            The position is the tip of the label arrow.
            The position is represented as a double array of size 2,
            Where the first element is the percentage of the x-axis measured from bottom-left.
            Where the second element is the percentage of the y-axis measured from bottom-left.
            Note: This property is not intended for long term use
            
        """
        pass


class NodeProbeScoping(object):
    """
    
            This class defines a node-based probe label scoping.
            
    """

    @property
    def NodeId(self) -> typing.Optional[int]:
        """
        
            Gets the node ID of the probe scoping.
            
        """
        return None


class PointProbeScoping(object):
    """
    
            This class defines a 3D-point based probe label scoping. 
            The scoping performs a hit detect on the pre-solve mesh and if it intersects, 
            will track that hitpoint's position and result value.
            
    """

    @property
    def Point(self) -> typing.Optional[Ansys.Mechanical.Graphics.Point]:
        """
        
            Gets the point location of the probe scoping.
            
        """
        return None


class IProbeScoping(object):
    """
    
            This interface defines the scoping of a probe label.
            
    """

    pass

class LabelManager(object):
    """
    
            Manages labels and the creation and deletion of them.
            
    """

    @property
    def Labels(self) -> typing.Optional[tuple[Ansys.Mechanical.Graphics.Labels.ILabel]]:
        """
        
            Gets a list of all defined labels.
            
        """
        return None

    @property
    def LabelObscureStyle(self) -> typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.Graphics.Labels.ObscuredLabelStyle]:
        """
        LabelObscureStyle property.
        """
        return None

    @LabelObscureStyle.setter
    def LabelObscureStyle(self, value: typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.Graphics.Labels.ObscuredLabelStyle]) -> None:
        """
        LabelObscureStyle property.
        """
        pass

    @typing.overload
    def CreateLabel(self, associatedObject: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> Ansys.Mechanical.Graphics.Labels.AnnotationLabel:
        ...

    @typing.overload
    def CreateLabel(self, associatedObject: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject, point: Ansys.Mechanical.Graphics.Point) -> Ansys.Mechanical.Graphics.Labels.AnnotationLabel:
        ...

    def CreateLabel(self, *args: typing.Any) -> Ansys.Mechanical.Graphics.Labels.AnnotationLabel:
        """
        
            Creates an  associated with an object.
            
        """
        pass

    @typing.overload
    def CreateProbeLabel(self, associatedObject: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> Ansys.Mechanical.Graphics.Labels.ProbeLabel:
        ...

    @typing.overload
    def CreateProbeLabel(self, associatedObject: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject, scoping: Ansys.Mechanical.Graphics.Labels.IProbeScoping) -> Ansys.Mechanical.Graphics.Labels.ProbeLabel:
        ...

    def CreateProbeLabel(self, *args: typing.Any) -> Ansys.Mechanical.Graphics.Labels.ProbeLabel:
        """
        
            Creates a  associated with an object that supports probe labels (Currently limited to results and figures parented to results)
            
        """
        pass

    def CreateElementScoping(self, elementId: int) -> Ansys.Mechanical.Graphics.Labels.ElementProbeScoping:
        """
        
            Creates an element label scoping.
            
        """
        pass

    def CreateElementNodeScoping(self, elementId: int, nodeId: int) -> Ansys.Mechanical.Graphics.Labels.ElementNodeProbeScoping:
        """
        
            Creates an element node label scoping. The node must be a part of the element.
            
        """
        pass

    def CreateNodeScoping(self, nodeId: int) -> Ansys.Mechanical.Graphics.Labels.NodeProbeScoping:
        """
        
            Creates a node label scoping.
            
        """
        pass

    def CreatePointScoping(self, point: Ansys.Mechanical.Graphics.Point) -> Ansys.Mechanical.Graphics.Labels.PointProbeScoping:
        """
        
            Creates a point label scoping.
            
        """
        pass

    def GetObjectLabels(self, obj: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject, labelType: type) -> tuple[Ansys.Mechanical.Graphics.Labels.ILabel]:
        """
        
            Returns the labels of the specified type from the provided object.
            
        """
        pass

    @typing.overload
    def Copy(self, labelsToCopy: typing.Iterable[Ansys.Mechanical.Graphics.Labels.ILabel], labelType: type) -> None:
        ...

    @typing.overload
    def Copy(self, sourceObj: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject, labelType: type) -> None:
        ...

    def Copy(self, *args: typing.Any) -> None:
        """
        Copy method.
        """
        pass

    def Paste(self, destinationObj: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject) -> tuple[Ansys.Mechanical.Graphics.Labels.ILabel]:
        """
        
            Pastes the labels from the label clipboard to the object.
            Labels can be copied using the Copy method.
            
        """
        pass

    @typing.overload
    def Delete(self, labelsToDelete: typing.Iterable[Ansys.Mechanical.Graphics.Labels.ILabel], labelType: type) -> None:
        ...

    @typing.overload
    def Delete(self, obj: Ansys.Mechanical.DataModel.Interfaces.IDataModelObject, labelType: type) -> None:
        ...

    @typing.overload
    def Delete(self, labelToDelete: Ansys.Mechanical.Graphics.Labels.ILabel) -> None:
        ...

    def Delete(self, *args: typing.Any) -> None:
        """
        Delete method.
        """
        pass

    def ClearClipboard(self) -> None:
        """
        
            Clears the label clipboard.
            
        """
        pass

    def IsClipboardEmpty(self) -> bool:
        """
        IsClipboardEmpty method.
        """
        pass


class ProbeLabel(object):
    """
    
            A class of labels that allows you to probe a value at a specific location.
            
    """

    @property
    def CreatedFromHotspot(self) -> typing.Optional[bool]:
        """
        
            Assigns whether this probe label was created from a hotspot result
            
        """
        return None

    @CreatedFromHotspot.setter
    def CreatedFromHotspot(self, value: typing.Optional[bool]) -> None:
        """
        
            Assigns whether this probe label was created from a hotspot result
            
        """
        pass

    @property
    def Value(self) -> typing.Optional[Ansys.Core.Units.Quantity]:
        """
        
            Gets the last evaluated value from AssociatedObject at Scoping. If AssociatedObject is not evaluated or has no value at Scoping, this property returns None.
            
        """
        return None

    @property
    def DeformedPosition(self) -> typing.Optional[Ansys.Mechanical.Graphics.Point]:
        """
        
            Gets the post-solution position of the probe, based on Scoping. 
            If AssociatedObject is not evaluated, this property returns None. 
            If AssociatedObject is evaluated but does not have deformation data, this property returns Position.
            
        """
        return None

    @property
    def Position(self) -> typing.Optional[Ansys.Mechanical.Graphics.Point]:
        """
        
            Gets the pre-solution position of the probe, based on Scoping.
            
        """
        return None

    @property
    def Scoping(self) -> typing.Optional[Ansys.Mechanical.Graphics.Labels.IProbeScoping]:
        """
        
            Gets or sets the scoping of the label.
            
        """
        return None

    @Scoping.setter
    def Scoping(self, value: typing.Optional[Ansys.Mechanical.Graphics.Labels.IProbeScoping]) -> None:
        """
        
            Gets or sets the scoping of the label.
            
        """
        pass

    @property
    def ShellSide(self) -> typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.Graphics.Labels.ShellSide]:
        """
        
            Gets or sets the side of the shell the probe is attached to. Default is Top.
            An exception is thrown if the label shell side is not Top or Bottom.
            An exception is thrown if the label does not exist or it failed to get or set the shell side.
            
        """
        return None

    @ShellSide.setter
    def ShellSide(self, value: typing.Optional[Ansys.Mechanical.DataModel.MechanicalEnums.Graphics.Labels.ShellSide]) -> None:
        """
        
            Gets or sets the side of the shell the probe is attached to. Default is Top.
            An exception is thrown if the label shell side is not Top or Bottom.
            An exception is thrown if the label does not exist or it failed to get or set the shell side.
            
        """
        pass

    @property
    def AssociatedObject(self) -> typing.Optional[Ansys.Mechanical.DataModel.Interfaces.IDataModelObject]:
        """
        AssociatedObject property.
        """
        return None

    @property
    def Color(self) -> typing.Optional[Ansys.ACT.Common.Graphics.Color]:
        """
        Color property.
        """
        return None

    @Color.setter
    def Color(self, value: typing.Optional[Ansys.ACT.Common.Graphics.Color]) -> None:
        """
        Color property.
        """
        pass

    @property
    def Note(self) -> typing.Optional[str]:
        """
        Note property.
        """
        return None

    @Note.setter
    def Note(self, value: typing.Optional[str]) -> None:
        """
        Note property.
        """
        pass

    @property
    def UserLabelPosition(self) -> typing.Optional[float]:
        """
        UserLabelPosition property.
        """
        return None

    @UserLabelPosition.setter
    def UserLabelPosition(self, value: typing.Optional[float]) -> None:
        """
        UserLabelPosition property.
        """
        pass


