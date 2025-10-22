from typing import TypedDict
from enum import Enum


class DeviceFile(TypedDict):
    """Represents a file on the display device."""
    type: str
    size: int
    md5: str
    name: str


class DeviceFont(TypedDict):
    """Represents a font on the display device."""
    name: str
    file: str
    bold: bool
    italic: bool
    underline: bool


class ConnectionState(str, Enum):
    """Connection state of the display device."""
    DISCONNECTED = "DISCONNECTED"
    SETTING_UP = "SETTING_UP"
    CONNECTED = "CONNECTED"
