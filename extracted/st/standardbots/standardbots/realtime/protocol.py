"""Encode/decode helpers for the external-control-bot UDP wire protocol.

Wire format: raw protobuf bytes (no length prefix).
  Client → server: ClientMessage (Subscribe | Unsubscribe | TakeControl |
                    ReleaseControl | PoseCommand | Heartbeat)
  Server → client: ServerMessage (state broadcast, optionally with ControlResponse)
"""

from collections.abc import Sequence
from typing import NamedTuple

from ._proto.external_control_pb2 import (  # type: ignore[attr-defined]
    BarrierModeName,
    ClientMessage,
    Diagnostic,
    Fault,
    GripperCommand,
    Heartbeat,
    JointCommand,
    PoseCommand,
    ReleaseControl,
    ServerMessage,
    Subscribe,
    TakeControl,
    Unsubscribe,
    ZoneReadingState,
)
from .types import (
    CartesianPose,
    CartesianTwist,
    JointState,
    Point,
    Quaternion,
    Vector3,
    Wrench,
)


def _copy_vector3(dst, src) -> None:
    """Copy x/y/z onto a proto Vector3-shaped field.

    Serves ``Point`` and either half of a ``Twist``, which are the same three
    components on the wire.
    """
    dst.x = src.x
    dst.y = src.y
    dst.z = src.z


class ForceTorqueSample(NamedTuple):
    """One force/torque reading off the stream.

    The payload of a geometry_msgs/WrenchStamped. The robot publishes no
    connected or zeroed flags — a reading that is not live is absent from the
    frame instead.
    """

    #: N and N·m, any software zero already subtracted. With ``estimated``: the
    #: force and the torque the outside applies to the arm, so a push on the
    #: tool along the flange's +x reads a positive x force. The torque is taken
    #: about the sensor's contact point. That point is the origin of the
    #: robot's Active Tooltip, unless the sensor is set to the flange or to a
    #: custom offset from it. The sensor takes the tooltip when you zero it,
    #: and when the robot's equipment or the sensor's settings change. Changing
    #: the Active Tooltip does not move the point by itself, so zero the sensor
    #: after changing it. The torque reads 0 when the sensor is set to output
    #: force only. The axes are the flange's, whichever point it is: those of
    #: the frame whose pose ``get_pose()`` returns. The tooltip's own rotation
    #: is not applied.
    wrench: Wrench
    #: Unix epoch milliseconds. When the sensor took the sample, earlier than
    #: the frame carrying it; a slow sensor's sample repeats across frames
    #: keeping this time. With ``estimated``: when the estimate was computed,
    #: about 100 ms after the force it describes.
    timestamp_ms: int
    #: The robot sends the label ``"ee_link"`` whichever sensor the sample is
    #: from, for a ROS ``header.frame_id``. It is not a frame to look up: with
    #: ``estimated``, ``wrench`` says which axes and which point it means.
    frame_id: str = ""
    #: True when the reading is the robot's built-in force sensing: an estimate
    #: from the joints rather than a force/torque sensor's measurement. It reacts
    #: more slowly than a sensor and reads several newtons off after the arm moves.
    estimated: bool = False
    #: With ``estimated``: a rough 95th-percentile bound on the force error, N.
    #: The torque has no bound.
    uncertainty_n: "float | None" = None
    #: The sensor the reading is from: ``"builtin-force-torque"`` for built-in force
    #: sensing, otherwise the sensor's equipment id. Empty from a robot that
    #: predates it.
    sensor_id: str = ""


class ZoneReading(NamedTuple):
    """How one scene zone saved on the robot stands."""

    #: As named in Settings > Scene zones.
    name: str
    #: ``"not_evaluated"``, ``"clear"``, ``"approaching"``, ``"binding"``
    #: (this zone limits the motion now) or ``"violated"``.
    state: str
    #: Meters to the zone's boundary, with the margin not taken off: the arm
    #: holds at the margin, so a binding zone reads about the margin, and a
    #: negative value means past the boundary itself. ``None`` when nothing
    #: was measured.
    clearance_m: "float | None"
    #: The mode the zone ran under: ``"off"``, ``"report_only"``, ``"hold"``,
    #: ``"slide"`` or ``"fault"``. A slide zone runs as ``"hold"`` on a motion
    #: that cannot slide. ``"unknown"`` for a value newer than this SDK; so is
    #: ``state``.
    mode: str


class SelfCollisionReading(NamedTuple):
    """How close the arm is to itself and the fixed bodies around it."""

    min_distance_m: float
    #: Self-collision limits the motion now.
    binding: bool


class MotionStatus(NamedTuple):
    """The motion controller's last measurement of the arm's barriers."""

    #: Every saved zone while a motion that checks zones runs. Empty otherwise,
    #: which means nothing is measuring, not that the arm is clear.
    zones: "tuple[ZoneReading, ...]" = ()
    #: ``None`` while self-collision is not checked.
    self_collision: "SelfCollisionReading | None" = None


def _enum_suffix(enum_type, value: int, prefix: str) -> str:
    # A newer robot may send a value this SDK does not know. Decoding runs on
    # the receive thread, so raising here would stop the stream.
    try:
        name = enum_type.Name(value)
    except ValueError:
        return "unknown"
    return (name[len(prefix) :] if name.startswith(prefix) else name).lower()


def _decode_motion_status(status) -> MotionStatus:
    return MotionStatus(
        zones=tuple(
            ZoneReading(
                name=zone.name,
                state=_enum_suffix(ZoneReadingState, zone.state, "ZONE_READING_STATE_"),
                clearance_m=(
                    zone.clearance_m if zone.HasField("clearance_m") else None
                ),
                mode=_enum_suffix(BarrierModeName, zone.mode, "BARRIER_MODE_NAME_"),
            )
            for zone in status.zones
        ),
        self_collision=(
            SelfCollisionReading(
                min_distance_m=status.self_collision.min_distance_m,
                binding=status.self_collision.binding,
            )
            if status.HasField("self_collision")
            else None
        ),
    )


class DecodedServerMessage(NamedTuple):
    """One decoded ``ServerMessage``.

    A NamedTuple rather than a bare tuple so a new field can be added without
    every call site having to count positions. Both existing callers already
    unpack the tuple correctly, so this is not a bug fix — it is fragility
    removed before three more fields make it real.
    """

    pose: CartesianPose
    joints: JointState
    timestamp_us: int
    has_pose: bool
    has_joints: bool
    control_response: "tuple[bool, str] | None"
    has_gripper: bool
    gripper_position: float
    #: The robot's current fault, or ``None`` for "no fault" — a real value.
    current_fault: "Fault | None" = None
    #: Diagnostics carried by this frame. Transient: never repeated on the next.
    #: A tuple, not a list: a NamedTuple default is shared across every instance,
    #: and a shared mutable one is a bug waiting for a caller to append to it.
    diagnostics: "tuple[Diagnostic, ...]" = ()
    #: Diagnostics the robot dropped because a frame was full. Cumulative.
    dropped_diagnostics: int = 0
    #: The latest force/torque reading, or ``None``. Absence is the only status
    #: signal: no sensor, disconnected and stale all read as ``None``.
    force_torque: "ForceTorqueSample | None" = None
    #: Self-collision and scene-zone status, or ``None`` when the robot sent
    #: none (no fresh measurement, or a robot too old to send it).
    motion_status: "MotionStatus | None" = None


def encode_subscribe(force_torque_sensor_id: "str | None" = None) -> bytes:
    """Serialize a Subscribe message inside a ClientMessage envelope.

    ``force_torque_sensor_id`` names the force/torque sensor to read. ``None``
    leaves the choice to the robot, which picks the external sensor if there is
    one, otherwise built-in force sensing.
    """
    subscribe = Subscribe()
    if force_torque_sensor_id is not None:
        subscribe.force_torque_sensor_id = force_torque_sensor_id
    msg = ClientMessage()
    msg.subscribe.CopyFrom(subscribe)
    return msg.SerializeToString()


def encode_unsubscribe() -> bytes:
    """Serialize an Unsubscribe message inside a ClientMessage envelope."""
    msg = ClientMessage()
    msg.unsubscribe.CopyFrom(Unsubscribe())
    return msg.SerializeToString()


def encode_take_control() -> bytes:
    """Serialize a TakeControl message inside a ClientMessage envelope."""
    msg = ClientMessage()
    msg.take_control.CopyFrom(TakeControl())
    return msg.SerializeToString()


def encode_release_control() -> bytes:
    """Serialize a ReleaseControl message inside a ClientMessage envelope."""
    msg = ClientMessage()
    msg.release_control.CopyFrom(ReleaseControl())
    return msg.SerializeToString()


def encode_heartbeat() -> bytes:
    """Serialize a Heartbeat message inside a ClientMessage envelope."""
    msg = ClientMessage()
    msg.heartbeat.CopyFrom(Heartbeat())
    return msg.SerializeToString()


def encode_pose_command(
    pose: CartesianPose,
    timestamp_us: int = 0,
    twist: "CartesianTwist | None" = None,
) -> bytes:
    """Serialize a CartesianPose as a PoseCommand inside a ClientMessage envelope.

    ``twist`` is optional. What the robot does with it depends on which path it
    is streaming through; see ``PoseCommand.twist`` in external_control.proto.
    """
    cmd = PoseCommand()
    _copy_vector3(cmd.pose.position, pose.position)
    cmd.pose.orientation.x = pose.orientation.x
    cmd.pose.orientation.y = pose.orientation.y
    cmd.pose.orientation.z = pose.orientation.z
    cmd.pose.orientation.w = pose.orientation.w
    cmd.timestamp_us = timestamp_us
    if twist is not None:
        _copy_vector3(cmd.twist.linear, twist.linear)
        _copy_vector3(cmd.twist.angular, twist.angular)
    msg = ClientMessage()
    msg.pose_command.CopyFrom(cmd)
    return msg.SerializeToString()


def encode_joint_command(
    positions: Sequence[float],
    timestamp_us: int = 0,
    velocities: "Sequence[float] | None" = None,
) -> bytes:
    """Serialize joint positions as a JointCommand inside a ClientMessage.

    ``velocities`` is optional and must be one per position when given. What the
    robot does with it depends on which path it is streaming through; see
    ``JointCommand.velocity`` in external_control.proto.
    """
    cmd = JointCommand()
    cmd.position.extend(positions)
    if velocities is not None:
        cmd.velocity.extend(velocities)
    cmd.timestamp_us = timestamp_us
    msg = ClientMessage()
    msg.joint_command.CopyFrom(cmd)
    return msg.SerializeToString()


def encode_gripper_command(
    position: float, velocity: float = 0.0, timestamp_us: int = 0
) -> bytes:
    """Serialize a normalized gripper setpoint as a GripperCommand envelope.

    `position` and `velocity` are normalized [0,1] (velocity 0 = gripper default).
    """
    cmd = GripperCommand()
    cmd.position = position
    cmd.velocity = velocity
    cmd.timestamp_us = timestamp_us
    msg = ClientMessage()
    msg.gripper_command.CopyFrom(cmd)
    return msg.SerializeToString()


# Field names the vendored descriptor knows about. Computed once: a robot may be
# older than this SDK, which is fine, but asking HasField about a field the
# descriptor lacks is a TypeError rather than a False.
_SERVER_MESSAGE_FIELDS = frozenset(
    field.name for field in ServerMessage.DESCRIPTOR.fields
)
_FORCE_TORQUE_FIELDS = frozenset(
    field.name
    for field in ServerMessage.DESCRIPTOR.fields_by_name[
        "force_torque"
    ].message_type.fields
)


def decode_server_message(data: bytes) -> "DecodedServerMessage | None":
    """Parse a ServerMessage protobuf, or return None on parse failure.

    ``control_response`` is ``(success, reason)`` when the message is a reply
    to TakeControl/ReleaseControl, or ``None`` for normal state broadcasts.

    Every field is read through ``HasField`` / ``getattr`` so an older robot that
    does not send the record fields still decodes: a missing field is absent, not
    an error.
    """
    if not data:
        return None
    try:
        msg = ServerMessage()
        msg.ParseFromString(data)
    except Exception:
        return None

    has_pose = msg.HasField("pose")
    has_joints = msg.HasField("joints")
    has_control_response = msg.HasField("control_response")
    has_gripper = msg.HasField("gripper")
    # HasField raises on a field the descriptor has never heard of, so guard the
    # newer ones by descriptor presence rather than by try/except: a robot older
    # than these fields is a supported configuration, a vendored proto older than
    # the robot is not (tests/test_vendored_proto.py enforces that).
    has_current_fault = "current_fault" in _SERVER_MESSAGE_FIELDS and msg.HasField(
        "current_fault"
    )
    # The inner wrench is checked too: a ForceTorqueState without one would
    # otherwise decode to an all-zero wrench presented as a live reading.
    has_force_torque = (
        "force_torque" in _SERVER_MESSAGE_FIELDS
        and msg.HasField("force_torque")
        and msg.force_torque.HasField("wrench")
    )

    pose = CartesianPose(
        position=Point(
            x=msg.pose.position.x,
            y=msg.pose.position.y,
            z=msg.pose.position.z,
        ),
        orientation=Quaternion(
            x=msg.pose.orientation.x,
            y=msg.pose.orientation.y,
            z=msg.pose.orientation.z,
            w=msg.pose.orientation.w,
        ),
    )

    joints = JointState(
        name=list(msg.joints.name),
        position=list(msg.joints.position),
        velocity=list(msg.joints.velocity),
        effort=list(msg.joints.effort),
    )

    control_response = None
    if has_control_response:
        control_response = (
            msg.control_response.success,
            msg.control_response.reason,
        )

    return DecodedServerMessage(
        pose=pose,
        joints=joints,
        timestamp_us=msg.timestamp_us,
        has_pose=has_pose,
        has_joints=has_joints,
        control_response=control_response,
        has_gripper=has_gripper,
        gripper_position=msg.gripper.position,
        current_fault=msg.current_fault if has_current_fault else None,
        diagnostics=tuple(msg.diagnostics)
        if "diagnostics" in _SERVER_MESSAGE_FIELDS
        else (),
        dropped_diagnostics=(
            msg.dropped_diagnostics
            if "dropped_diagnostics" in _SERVER_MESSAGE_FIELDS
            else 0
        ),
        force_torque=(
            ForceTorqueSample(
                wrench=Wrench(
                    force=Vector3(
                        x=msg.force_torque.wrench.force.x,
                        y=msg.force_torque.wrench.force.y,
                        z=msg.force_torque.wrench.force.z,
                    ),
                    torque=Vector3(
                        x=msg.force_torque.wrench.torque.x,
                        y=msg.force_torque.wrench.torque.y,
                        z=msg.force_torque.wrench.torque.z,
                    ),
                ),
                timestamp_ms=msg.force_torque.timestamp_ms,
                frame_id=msg.force_torque.frame_id,
                estimated=(
                    "estimated" in _FORCE_TORQUE_FIELDS and msg.force_torque.estimated
                ),
                uncertainty_n=(
                    msg.force_torque.uncertainty_n
                    if "uncertainty_n" in _FORCE_TORQUE_FIELDS
                    and msg.force_torque.HasField("uncertainty_n")
                    else None
                ),
                sensor_id=(
                    msg.force_torque.sensor_id
                    if "sensor_id" in _FORCE_TORQUE_FIELDS
                    else ""
                ),
            )
            if has_force_torque
            else None
        ),
        motion_status=(
            _decode_motion_status(msg.motion_status)
            if "motion_status" in _SERVER_MESSAGE_FIELDS
            and msg.HasField("motion_status")
            else None
        ),
    )
