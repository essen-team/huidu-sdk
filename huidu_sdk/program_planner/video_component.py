from typing import Dict, Any, Optional
from .base_component import BaseComponent


class VideoComponent(BaseComponent):
    """Component for playing videos on the display."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        alpha: int,
        video: str,
        guid: Optional[str] = None
    ):
        """
        Initialize a video component.

        Args:
            x: X position
            y: Y position
            width: Component width
            height: Component height
            alpha: Opacity (0-255)
            video: Video filename
            guid: Optional GUID
        """
        super().__init__(x, y, width, height, alpha, guid)
        self.video = video

    @property
    def type(self) -> str:
        return "video"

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
                "video": {
                    "@_guid": self.guid + "Video",
                    "file": {
                        "@_name": self.video
                    }
                }
            }
        }
