from typing import Dict, Any, Optional
from .base_component import BaseComponent


class ImageComponent(BaseComponent):
    """Component for displaying images on the display."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        alpha: int,
        name: str,
        md5: Optional[str] = None,
        guid: Optional[str] = None
    ):
        """
        Initialize an image component.

        Args:
            x: X position
            y: Y position
            width: Component width
            height: Component height
            alpha: Opacity (0-255)
            name: Image filename
            md5: Optional MD5 hash of image
            guid: Optional GUID

        Raises:
            ValueError: If name is not provided
        """
        super().__init__(x, y, width, height, alpha, guid)

        if not name:
            raise ValueError("Component needs image name!")

        self.name = name
        self.md5 = md5

    @property
    def type(self) -> str:
        return "image"

    def set_image(self, name: str, md5: Optional[str] = None) -> None:
        """
        Set the image.

        Args:
            name: Image filename
            md5: Optional MD5 hash

        Raises:
            ValueError: If name is not provided
        """
        if not name:
            raise ValueError("Component needs image name!")

        self.name = name
        self.md5 = md5

    def generate(self) -> Dict[str, Any]:
        """Generate the XML representation of this component."""
        result = {
            "@_alpha": self.alpha,
            "@_guid": self.guid,
            "rectangle": {
                "@_x": self.x,
                "@_height": self.height,
                "@_width": self.width,
                "@_y": self.y
            },
            "resources": {
                "image": {
                    "@_guid": self.guid + "Image",
                    "@_fit": "fill",
                    "file": {
                        "@_name": self.name,
                    }
                }
            }
        }

        # Add md5 if provided
        if self.md5:
            result["resources"]["image"]["file"]["@_md5"] = self.md5

        return result
