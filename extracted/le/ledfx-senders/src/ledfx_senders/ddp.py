"""DDP sender with an owned native UDP transport."""

from ipaddress import IPv4Address, IPv6Address

from ledfx_senders._sender import _PacketSender


class DDPSender(_PacketSender):
    """DDP uint8 wrapping, 1440-byte chunks, final PUSH and sequences 1..15.

    channel_count is the size of a frame: three channels, red, green and blue, for
    each LED. rgb_order and white_mode are those of ArtNetSender. With white LEDs
    four channels go out for each LED, and the packets say that they are RGBW.
    """

    _protocol = "ddp"

    def __init__(
        self,
        channel_count: int,
        *,
        destination: str | IPv4Address | IPv6Address,
        port: int = 4048,
        destination_id: int = 1,
        rgb_order: str = "RGB",
        white_mode: str = "None",
    ) -> None:
        self._initialize(
            channel_count,
            destination,
            port,
            destination_id,
            rgb_order=rgb_order,
            white_mode=white_mode,
        )
