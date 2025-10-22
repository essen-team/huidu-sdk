from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from ..helpers import create_guid


class BaseComponent(ABC):
    """Abstract base class for display components."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        alpha: int,
        guid: Optional[str] = None
    ):
        """
        Initialize a base component.

        Args:
            x: X position
            y: Y position
            width: Component width
            height: Component height
            alpha: Opacity (0-255)
            guid: Optional GUID, will be generated if not provided
        """
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.alpha = alpha
        self.guid = guid if guid else create_guid()

    @property
    @abstractmethod
    def type(self) -> str:
        """Component type identifier."""
        pass

    @abstractmethod
    def generate(self) -> Dict[str, Any]:
        """Generate the XML representation of this component."""
        pass
