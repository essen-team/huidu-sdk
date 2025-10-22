"""Huidu SDK - Python implementation for Huidu LED display control cards."""

from .display_communicator import DisplayCommunicator, CandidateDevice
from .display_device import DisplayDevice
from .program_planner import (
    Program,
    BaseComponent,
    TextComponent,
    ImageComponent,
    VideoComponent,
    ParkingSpacesComponent
)
from .types import DeviceFile, DeviceFont, ConnectionState
from .return_codes import ErrorCode, SuccessCode
from .sdk_constants import EffectType, CmdType, SdkErrorCode

__version__ = "0.0.30"

__all__ = [
    "DisplayCommunicator",
    "CandidateDevice",
    "DisplayDevice",
    "Program",
    "BaseComponent",
    "TextComponent",
    "ImageComponent",
    "VideoComponent",
    "ParkingSpacesComponent",
    "DeviceFile",
    "DeviceFont",
    "ConnectionState",
    "ErrorCode",
    "SuccessCode",
    "EffectType",
    "CmdType",
    "SdkErrorCode",
]
