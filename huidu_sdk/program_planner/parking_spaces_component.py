from typing import Dict, Any, Optional, List, Union
from .base_component import BaseComponent
from .text_component import TextComponent


class ParkingSpacesComponent(BaseComponent):
    """Component for displaying parking space availability."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        alpha: int,
        font: str,
        text: str,
        status: str,
        free_spaces: int,
        max_spaces: int,
        guid: Optional[str] = None
    ):
        """
        Initialize a parking spaces component.

        Args:
            x: X position
            y: Y position
            width: Component width
            height: Component height
            alpha: Opacity (0-255)
            font: Font name
            text: Message text
            status: Status ("open" or "closed")
            free_spaces: Number of free spaces
            max_spaces: Maximum number of spaces
            guid: Optional GUID
        """
        super().__init__(x, y, width, height, alpha, guid)

        self.font = font
        self.text = text
        self.status = status
        self.free_spaces = free_spaces
        self.max_spaces = max_spaces

        self.message_component = TextComponent(
            x, y, width, height, 255, font, text, guid + "Message"
        )
        self.spaces_component = TextComponent(
            x + (width - 10), y, 10, height, 0, font, str(free_spaces), guid + "Spaces"
        )

        self.set_status(text, status, free_spaces, max_spaces)

    @property
    def type(self) -> str:
        return "parking_status"

    def set_status(
        self,
        text: Optional[str] = None,
        status: Optional[str] = None,
        free_spaces: Optional[int] = None,
        max_spaces: Optional[int] = None
    ) -> None:
        """
        Update the parking status display.

        Args:
            text: Optional message text
            status: Optional status
            free_spaces: Optional number of free spaces
            max_spaces: Optional maximum spaces
        """
        font_width = 8
        free_spaces_str = ""
        free_spaces_width = 1

        current_status = status if status is not None else self.status

        if current_status != "closed":
            current_free = free_spaces if free_spaces is not None else self.free_spaces
            current_max = max_spaces if max_spaces is not None else self.max_spaces

            free_spaces_str = str(current_free)
            free_spaces_width = (len(free_spaces_str) * font_width) + len(free_spaces_str)

            self.spaces_component.set_sliding_text(False)
            self.spaces_component.set_justify("right")

            space_ratio = current_free / current_max if current_max > 0 else 0
            if space_ratio > 0.66:
                self.spaces_component.set_color("#1fff01")
            elif space_ratio > 0.33:
                self.spaces_component.set_color("#ffc801")
            else:
                self.spaces_component.set_color("#ff0e01")

            self.message_component.set_size(
                self.x, self.y, self.width - free_spaces_width - 1, self.height
            )

            self.spaces_component.set_size(
                self.x + (self.width - free_spaces_width), self.y,
                free_spaces_width, self.height
            )
            self.spaces_component.set_alpha(255)
            self.spaces_component.set_text(free_spaces_str)
            self.spaces_component.set_sliding_text(False)
        else:
            self.message_component.set_size(self.x, self.y, self.width, self.height)
            self.spaces_component.set_alpha(0)

        message_text = text if text is not None else self.text
        self.message_component.set_text(message_text)

    def set_color(self, color: str) -> None:
        """Set the message color."""
        self.message_component.set_color(color)

    def generate(self) -> Union[List[Dict[str, Any]], List[Optional[Dict[str, Any]]]]:
        """Generate the XML representation of this component."""
        result = [
            self.message_component.generate(),
            self.spaces_component.generate() if self.status != "closed" else None
        ]
        return result
