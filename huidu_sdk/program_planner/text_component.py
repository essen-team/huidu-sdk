from typing import Dict, Any, Optional
from .base_component import BaseComponent


class TextComponent(BaseComponent):
    """Component for displaying text on the display."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        alpha: int,
        font: str,
        text: str,
        guid: Optional[str] = None
    ):
        """
        Initialize a text component.

        Args:
            x: X position
            y: Y position
            width: Component width
            height: Component height
            alpha: Opacity (0-255)
            font: Font name
            text: Text to display
            guid: Optional GUID
        """
        super().__init__(x, y, width, height, alpha, guid)
        self.font = font
        self._text = ""
        self._single_line = False
        self._effect_in = 0
        self._justify = "left"
        self._color = "#FFFFFF"

        self.set_text(text)

    @property
    def type(self) -> str:
        return "text"

    def set_single_line(self, state: bool) -> None:
        """Set whether text is displayed as a single line."""
        self._single_line = state

    def set_sliding_text(self, state: bool) -> None:
        """Enable or disable sliding text effect."""
        if state:
            self._effect_in = 26
            self._text = self._text + "       "
        else:
            self._effect_in = 0
            self._text = self._text.rstrip()

    def set_justify(self, justify: str) -> None:
        """Set text justification (left, center, right)."""
        self._justify = justify

    def set_color(self, color: str) -> None:
        """Set text color (hex format, e.g., #FFFFFF)."""
        self._color = color

    def set_text(self, text: str) -> None:
        """Set the text content."""
        self._text = text

        font_width = 9
        if len(text) >= (self.width / font_width) - 1:
            self.set_sliding_text(True)
        else:
            self.set_sliding_text(False)

    def set_size(self, x: int, y: int, width: int, height: int) -> None:
        """Set the component position and size."""
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.set_text(self._text)

    def set_alpha(self, alpha: int) -> None:
        """Set the opacity."""
        self.alpha = alpha

    def generate(self) -> Dict[str, Any]:
        """Generate the XML representation of this component."""
        return {
            "@_alpha": self.alpha,
            "@_guid": self.guid,
            "rectangle": {
                "@_x": self.x,
                "@_height": self.height,
                "@_width": self.width,
                "@_y": self.y
            },
            "resources": {
                "text": {
                    "@_guid": self.guid + "Text",
                    "@_singleLine": self._single_line,
                    "style": {
                        "@_valign": "middle",
                        "@_align": self._justify,
                    },
                    "string": self._text,
                    "font": {
                        "@_name": self.font,
                        "@_italic": False,
                        "@_bold": False,
                        "@_underline": False,
                        "@_size": self.height,
                        "@_color": self._color,
                    },
                    "effect": {
                        "@_in": self._effect_in,
                        "@_out": 0,
                        "@_inSpeed": 4,
                        "@_outSpeed": 0,
                        "@_duration": 10,
                    }
                }
            }
        }
