import asyncio
import hashlib
import re
from pathlib import Path
from typing import Dict, Any, Optional, List, Union, Callable

from .display_communicator import DisplayCommunicator
from .types import ConnectionState, DeviceFile, DeviceFont
from .return_codes import ErrorCode, SuccessCode
from .program_planner import Program
from .utils import logger


class DisplayDevice:
    """High-level interface for controlling Huidu display devices."""

    def __init__(self, address: str, port: int, model: Optional[str] = None):
        """
        Initialize a display device.

        Args:
            address: Device IP address
            port: Device port number
            model: Optional device model name
        """
        self.model = model
        self.name: Optional[str] = None
        self.address = address

        self.comm = DisplayCommunicator(address, port)

        # Forward events
        self.comm.on("uploadProgress", self._on_upload_progress)
        self.comm.on("connectionStateChange", self._on_connection_state_change)

        # Event callbacks
        self._event_callbacks: Dict[str, List[Callable]] = {}

    def on(self, event: str, callback: Callable) -> None:
        """Register an event callback."""
        if event not in self._event_callbacks:
            self._event_callbacks[event] = []
        self._event_callbacks[event].append(callback)

    def emit(self, event: str, *args, **kwargs) -> None:
        """Emit an event to all registered callbacks."""
        if event in self._event_callbacks:
            for callback in self._event_callbacks[event]:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(*args, **kwargs))
                else:
                    callback(*args, **kwargs)

    def _on_upload_progress(self, progress: int) -> None:
        """Forward upload progress event."""
        self.emit("uploadProgress", progress)

    def _on_connection_state_change(self, state: ConnectionState) -> None:
        """Handle connection state changes."""
        if state == ConnectionState.CONNECTED:
            asyncio.create_task(self._fetch_device_name())
        self.emit("connectionStateChange", state)

    async def _fetch_device_name(self) -> None:
        """Fetch and cache the device name."""
        try:
            self.name = await self.get_name()
        except Exception as e:
            logger.error(f"Failed to fetch device name: {e}")

    async def init(self) -> None:
        """Initialize connection to the device."""
        if self.comm.connection_state in [ConnectionState.SETTING_UP, ConnectionState.CONNECTED]:
            raise Exception(ErrorCode.ALREADY_CONNECTING.value)

        await self.comm.connect()

    async def deinit(self) -> None:
        """Disconnect from the device."""
        if self.comm.connection_state == ConnectionState.DISCONNECTED:
            raise Exception(ErrorCode.ALREADY_DISCONNECTED.value)

        await self.comm.disconnect()

    async def get_name(self) -> str:
        """
        Get the device name.

        Returns:
            Device name

        Raises:
            Exception: If device is busy or request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("GetDeviceName", 0.6)
            return obj.get("name", {}).get("@_value")
        except Exception as e:
            raise Exception(str(e))

    async def set_name(self, name: str) -> bool:
        """
        Set the device name.

        Args:
            name: New device name (1-15 characters)

        Returns:
            True if successful

        Raises:
            Exception: If name is invalid or request fails
        """
        if not name or len(name) > 15:
            raise ValueError(ErrorCode.ARGUMENT_INVALID.value)

        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "SetDeviceName",
            "name": {
                "@_value": name
            }
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("SetDeviceName", rejecter, resolver, 0.6)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def set_brightness(self, brightness: int) -> int:
        """
        Set display brightness.

        Args:
            brightness: Brightness level (1-100)

        Returns:
            The brightness value that was set

        Raises:
            Exception: If brightness is invalid or request fails
        """
        if brightness < 1 or brightness > 100:
            raise ValueError(ErrorCode.ARGUMENT_INVALID.value)

        if self.comm.connection_state == ConnectionState.BUSY:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "SetLuminancePloy",
            "mode": {
                "@_value": "default"
            },
            "default": {
                "@_value": brightness
            },
            "ploy": {
                "item": {
                    "@_enable": "false",
                    "@_start": "08:00:00",
                    "@_percent": 100
                }
            },
            "sensor": {
                "@_max": 100,
                "@_time": 5,
                "@_min": 1
            }
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(brightness)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("SetLuminancePloy", rejecter, resolver, 0.6)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def get_brightness(self) -> int:
        """
        Get current display brightness.

        Returns:
            Brightness level (1-100)

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("GetLuminancePloy", 0.6)
            return int(obj.get("default", {}).get("@_value", 0))
        except Exception as e:
            raise Exception(str(e))

    async def get_device_info(self) -> Dict[str, Any]:
        """
        Get device information.

        Returns:
            Device info dictionary

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("GetDeviceInfo", 0.6)
            return obj
        except Exception as e:
            raise Exception(str(e))

    async def get_network_info(self) -> Dict[str, Any]:
        """
        Get network information.

        Returns:
            Network info dictionary

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("GetNetworkInfo", 0.6)
            return obj
        except Exception as e:
            raise Exception(str(e))

    async def set_eth(self) -> bool:
        """
        Set ethernet configuration.

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "SetEth0Info",
            "eth": {
                "@_valid": True,
                "enable": {
                    "@_value": True,
                },
                "dhcp": {
                    "@_auto": True,
                },
                "address": {}
            }
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("SetEth0Info", rejecter, resolver, 10.0)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def get_program(self) -> str:
        """
        Get current program.

        Returns:
            JSON string of program data

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("GetProgram", 0.6)
            import json
            return json.dumps(obj)
        except Exception as e:
            raise Exception(str(e))

    async def switch_program(self, program_guid: str, program_index: int) -> bool:
        """
        Switch to a different program.

        Args:
            program_guid: GUID of the program to switch to
            program_index: Index of the program

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "SwitchProgram",
            "program": {
                "@_guid": program_guid,
                "@_index": program_index,
            }
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("SwitchProgram", rejecter, resolver, 10.0)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def add_program(self, program: Program) -> bool:
        """
        Add a new program to the device.

        Args:
            program: Program to add

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "AddProgram",
            "screen": program.generate()
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("AddProgram", rejecter, resolver, 0.5)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception:
            raise Exception(ErrorCode.GENERIC.value)

    async def update_program(self, program: Program) -> bool:
        """
        Update an existing program.

        Args:
            program: Program to update

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "UpdateProgram",
            "program": program.generate_update()
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("UpdateProgram", rejecter, resolver, 0.5)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception:
            raise Exception(ErrorCode.GENERIC.value)

    async def set_boot_logo(self, name: str) -> bool:
        """
        Set boot logo.

        Args:
            name: Logo filename

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        payload = {
            "@_method": "SetBootLogoName",
            "logo": {
                "@_name": name,
                "@_md5": ""
            }
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("SetBootLogoName", rejecter, resolver, 0.6)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def list_fonts(self) -> List[DeviceFont]:
        """
        List all fonts on the device.

        Returns:
            List of DeviceFont dictionaries

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("GetAllFontInfo", 0.6)
            fonts: List[DeviceFont] = []

            font_list = obj.get("fonts", {}).get("font", [])
            if not isinstance(font_list, list):
                font_list = [font_list]

            for font in font_list:
                fonts.append({
                    "name": font.get("@_name"),
                    "file": font.get("@_file"),
                    "bold": font.get("@_bold") == "true",
                    "underline": font.get("@_underline") == "true",
                    "italic": font.get("@_italic") == "true"
                })

            return fonts
        except Exception as e:
            raise Exception(str(e))

    async def reload_all_fonts(self) -> Dict[str, Any]:
        """
        Reload all fonts on the device.

        Returns:
            Response data

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("ReloadAllFonts", 0.6)
            return obj
        except Exception as e:
            raise Exception(str(e))

    async def list_files(self) -> List[DeviceFile]:
        """
        List all files on the device.

        Returns:
            List of DeviceFile dictionaries

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            result: List[DeviceFile] = []
            arr = await self.comm.sdk_cmd_get("GetFiles", 0.6)

            if arr:
                file_list = arr.get("files", {}).get("file", [])
                if not isinstance(file_list, list):
                    file_list = [file_list]

                for obj in file_list:
                    result.append({
                        "name": obj.get("@_name"),
                        "size": int(obj.get("@_size", 0)),
                        "type": obj.get("@_type"),
                        "md5": obj.get("@_md5")
                    })

            return result
        except Exception as e:
            raise Exception(str(e))

    async def upload_file(self, file_path: Union[str, Path, bytes], file_name: Optional[str] = None) -> str:
        """
        Upload a file to the device.

        Args:
            file_path: Path to file or file data as bytes
            file_name: Optional filename (required if file_path is bytes)

        Returns:
            Success code

        Raises:
            Exception: If upload fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED or self.comm.queue.exist("AddFiles"):
            raise Exception(ErrorCode.BUSY.value)

        file_data: bytes = None

        if isinstance(file_path, (str, Path)):
            try:
                with open(file_path, "rb") as f:
                    file_data = f.read()

                if not file_name:
                    logger.debug("Filename not predefined - creating")
                    file_name = Path(file_path).name
                    # Remove non-ASCII characters
                    file_name = re.sub(r"[^\x00-\x7F]", "", file_name)
                    logger.info(f"Created filename: {file_name}")
            except Exception as e:
                raise Exception(str(e))
        else:
            file_data = file_path
            if not file_name:
                raise ValueError(ErrorCode.INVALID_FILENAME.value)

        # Check for non-ASCII characters in filename
        if re.search(r"[^\x00-\x7F]", file_name):
            raise ValueError(ErrorCode.INVALID_FILENAME.value)

        # Allowed extensions by type
        allowed_extensions = {
            0: ["bmp", "jpg", "jpeg", "png", "ico", "gif", "tif", "tiff"],
            1: ["mp3", "swf", "f4v", "trp", "wmv", "asf", "mpeg", "webm", "asx", "rm", "rmvb", "mp4", "3gp", "mov", "m4v", "avi", "dat", "mkv", "flv", "vob", "ts"],
            2: ["ttc", "ttf", "bdf"],
            3: ["bin"],
            4: ["xml"]
        }

        file_ext = Path(file_name).suffix[1:].lower()

        file_type: Optional[int] = None
        for ftype, extensions in allowed_extensions.items():
            if file_ext in extensions:
                file_type = ftype
                break

        if file_type is None:
            raise ValueError(ErrorCode.INVALID_FILETYPE.value)

        # Calculate MD5
        file_md5 = hashlib.md5(file_data).hexdigest()
        packet = self.comm._construct_file_transfer_packet(file_name, len(file_data), file_type, file_md5)

        future = asyncio.Future()

        async def resolver(data: Any) -> None:
            try:
                await self.comm.transfer_file(file_data)
                await self.comm.end_file_transfer()
                if not future.done():
                    future.set_result(SuccessCode.FILE_TRANSFER_OK.value)
            except Exception as e:
                if not future.done():
                    future.set_exception(e)
            finally:
                self.comm.change_connection_state(ConnectionState.CONNECTED)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.change_connection_state(ConnectionState.BUSY)
            self.comm.queue.push("AddFiles", rejecter, resolver, 10.0)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def delete_files(self, files: Union[str, List[str]]) -> bool:
        """
        Delete files from the device.

        Args:
            files: Filename or list of filenames

        Returns:
            True if successful

        Raises:
            Exception: If deletion fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        def create_files_list(files_input: Union[str, List[str]]) -> List[Dict[str, str]]:
            if isinstance(files_input, str):
                return [{"@_name": files_input}]
            else:
                return [{"@_name": f} for f in files_input]

        payload = {
            "@_method": "DeleteFiles",
            "files": {
                "file": create_files_list(files)
            }
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if data.get("@_result") == "kFileNotFound":
                if not future.done():
                    future.set_exception(Exception(ErrorCode.FILE_NOT_FOUND.value))
            else:
                if not future.done():
                    future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("DeleteFiles", rejecter, resolver, 10.0)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def reboot(self, delay: int = 10) -> bool:
        """
        Reboot the device.

        Args:
            delay: Delay in seconds before rebooting

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        payload = {
            "@_method": "Reboot",
            "@_delay": delay,
        }

        packet = self.comm._construct_sdk_tcp_packet(payload)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(True)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.comm.queue.push("Reboot", rejecter, resolver, 10.0)
            self.comm.writer.write(packet)
            await self.comm.writer.drain()
            return await future
        except Exception as e:
            raise Exception(str(e))

    async def turn_off(self) -> bool:
        """
        Turn off the display.

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("CloseScreen", 0.6)
            return True
        except Exception as e:
            raise Exception(str(e))

    async def turn_on(self) -> bool:
        """
        Turn on the display.

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if self.comm.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.BUSY.value)

        try:
            obj = await self.comm.sdk_cmd_get("OpenScreen", 0.6)
            return True
        except Exception as e:
            raise Exception(str(e))
