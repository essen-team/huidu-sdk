from typing import Dict, Any, List
import time
from ..helpers import create_guid
from ..return_codes import ErrorCode
from .base_component import BaseComponent


class Program:
    """Container for display components that represents a complete display program."""

    def __init__(self):
        """Initialize a new program."""
        self.components: Dict[str, BaseComponent] = {}
        self.timestamp = int(time.time())
        self.guid = create_guid()

    def generate(self) -> Dict[str, Any]:
        """
        Generate the complete XML representation for creating a new program.

        Returns:
            Dictionary representing the program XML structure
        """
        def create_list() -> List[Any]:
            result = []
            for component in self.components.values():
                generated = component.generate()
                if isinstance(generated, list):
                    result.extend(generated)
                else:
                    result.append(generated)
            return result

        return {
            "@_timeStamps": self.timestamp,
            "program": {
                "@_guid": self.guid,
                "@_type": "normal",
                "area": create_list()
            }
        }

    def generate_update(self) -> Dict[str, Any]:
        """
        Generate the XML representation for updating an existing program.

        Returns:
            Dictionary representing the update XML structure
        """
        def create_list() -> List[Any]:
            result = []
            for component in self.components.values():
                generated = component.generate()
                if isinstance(generated, list):
                    result.extend(generated)
                else:
                    result.append(generated)
            return result

        return {
            "@_guid": self.guid,
            "@_type": "normal",
            "area": create_list()
        }

    def add_component(self, key: str, component: BaseComponent) -> bool:
        """
        Add a component to the program.

        Args:
            key: Unique identifier for the component
            component: The component to add

        Returns:
            True if successful

        Raises:
            ValueError: If key is invalid or already exists
        """
        if not key:
            raise ValueError(ErrorCode.INVALID_COMPONENT_KEY.value)

        if key in self.components:
            raise ValueError(ErrorCode.COMPONENT_KEY_EXISTS.value)

        self.components[key] = component
        return True
