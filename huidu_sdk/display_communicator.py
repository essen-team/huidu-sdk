import asyncio
import struct
import time
from typing import Dict, Any, Optional, List, Callable
from xml.etree import ElementTree as ET
import xml.etree.ElementTree as etree

from .sdk_constants import CmdType, SdkErrorCode
from .helpers import TcpQueue
from .return_codes import ErrorCode, SuccessCode
from .types import ConnectionState
from .utils import logger


class CandidateDevice:
    """Represents a discovered device."""

    def __init__(self, model: str, address: str, port: int):
        self.model = model
        self.address = address
        self.port = port


class UdpPacket:
    """Represents a UDP packet."""

    def __init__(self, version: int, header: int, payload: str, serial_number: str):
        self.version = version
        self.header = header
        self.payload = payload
        self.serial_number = serial_number


class DisplayCommunicator:
    """Handles TCP/UDP communication with Huidu display devices."""

    TCP_VERSION = 0x1000007
    UDP_VERSION = 0x1000007
    HEARTBEAT_INTERVAL_THRESHOLD = 2  # in minutes

    def __init__(self, address: str, port: int):
        """
        Initialize the communicator.

        Args:
            address: Device IP address
            port: Device port number
        """
        self.address = address
        self.port = port

        self.tcp_version: Optional[int] = None
        self.guid: Optional[str] = None
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.connection_state = ConnectionState.DISCONNECTED
        self.queue = TcpQueue()

        # Health check
        self.last_heartbeat = time.time()
        self.heartbeat_task: Optional[asyncio.Task] = None
        self.consecutive_errors = 0

        self.max_packet_size = 8000  # bytes

        # Receiving buffer for chunked packets
        self.receiving_buffer: Optional[bytes] = None
        self.receiving_packet_length = 0
        self.received_bytes = 0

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

    def change_connection_state(self, state: ConnectionState) -> None:
        """Change the connection state and emit event."""
        if state != self.connection_state:
            self.connection_state = state
            self.emit("connectionStateChange", state)

    async def connect(self) -> None:
        """Connect to the device."""
        if self.connection_state in [ConnectionState.CONNECTED, ConnectionState.SETTING_UP]:
            raise Exception(ErrorCode.ALREADY_CONNECTING.value)

        self.change_connection_state(ConnectionState.SETTING_UP)

        try:
            self.reader, self.writer = await asyncio.open_connection(self.address, self.port)
            await self._init()
            # Start listening for responses
            asyncio.create_task(self._response_listener())
        except Exception as e:
            self.change_connection_state(ConnectionState.DISCONNECTED)
            logger.error(f"Connection failed: {e}")
            raise

    async def disconnect(self) -> None:
        """Disconnect from the device."""
        if self.writer:
            self.writer.close()
            await self.writer.wait_closed()
        await self._deinit()
        self.change_connection_state(ConnectionState.DISCONNECTED)

    async def _init(self) -> bool:
        """Initialize connection with version negotiation and GUID request."""
        try:
            # Ask for service version
            tcp_version = await self._ask_service_version()
            logger.info(f"TCP ver: {tcp_version}")
            self.tcp_version = tcp_version

            # Ask for GUID
            guid = await self._ask_guid()
            logger.info(f"GUID: {guid}")
            self.guid = guid

            self.change_connection_state(ConnectionState.CONNECTED)
            self._reset_comm_watchdog(5)

            return True
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            raise Exception(ErrorCode.GENERIC.value)

    async def _deinit(self) -> None:
        """Clean up connection resources."""
        self.tcp_version = None
        self.guid = None
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass

    async def _response_listener(self) -> None:
        """Listen for responses from the device."""
        try:
            while True:
                # Read first 2 bytes to get length
                length_bytes = await self.reader.read(2)
                if not length_bytes:
                    break

                response_len = struct.unpack("<H", length_bytes)[0]

                # Read the rest of the packet
                remaining_data = await self.reader.read(response_len - 2)
                data = length_bytes + remaining_data

                await self._handle_response(data)
        except Exception as e:
            logger.error(f"Response listener error: {e}")
            self.change_connection_state(ConnectionState.DISCONNECTED)
            await self._deinit()

    async def _handle_response(self, data: bytes) -> None:
        """Handle a response packet."""
        self._reset_comm_watchdog()

        if len(data) < 4:
            logger.error("Received malformed packet")
            return

        response_len = struct.unpack("<H", data[0:2])[0]

        if len(data) != response_len:
            logger.error(f"Length mismatch: expected {response_len}, got {len(data)}")
            return

        cmd = struct.unpack("<H", data[2:4])[0]

        if cmd == CmdType.kSDKServiceAnswer:
            tcp_response_data = data[4:]
            obj = self.queue.read("kSDKServiceAnswer")
            if obj:
                version = struct.unpack("<I", tcp_response_data)[0]
                obj["resolve"](version)

        elif cmd == CmdType.kSDKCmdAnswer:
            tcp_response_data = data[12:]
            try:
                xml_str = tcp_response_data.decode("utf-8")
                guid_obj = self._parse_xml(xml_str)

                method = guid_obj.get("sdk", {}).get("out", {}).get("@_method")
                result = guid_obj.get("sdk", {}).get("out", {}).get("@_result")

                req = self.queue.read(method)

                if req:
                    if result != "kSuccess":
                        if result == "kDownloadingFile":
                            req["reject"]("required file not found")
                            return
                        req["reject"](guid_obj)
                    else:
                        req["resolve"](guid_obj)
            except Exception as e:
                logger.error(f"Failed to parse XML response: {e}")

        elif cmd == CmdType.kErrorAnswer:
            error_code = struct.unpack("<H", data[4:6])[0]
            logger.error(f"Got error answer: {SdkErrorCode(error_code).name if error_code < len(SdkErrorCode) else error_code}")

        elif cmd == CmdType.kFileStartAnswer:
            response_error = struct.unpack("<H", data[4:6])[0]
            response_size = struct.unpack("<Q", data[6:14])[0]

            req = self.queue.read("AddFiles")
            if req:
                if response_size or response_error:
                    req["reject"](ErrorCode.FILE_ALREADY_EXISTS.value)
                else:
                    req["resolve"](SuccessCode.OK.value)

        elif cmd == CmdType.kFileEndAnswer:
            req = self.queue.read("kFileEndAsk")
            if req:
                req["resolve"](None)
            else:
                req["reject"](None)

        elif cmd == CmdType.kTcpHeartbeatAnswer:
            self._reset_comm_watchdog()
            # Send heartbeat ask
            heartbeat_ask = struct.pack("<HH", 4, CmdType.kTcpHeartbeatAsk)
            self.writer.write(heartbeat_ask)
            await self.writer.drain()

        else:
            logger.error(f"Unknown command: 0x{cmd:04x}")

    def _reset_comm_watchdog(self, interval: float = None) -> None:
        """Reset the communication watchdog timer."""
        if interval is None:
            interval = self.HEARTBEAT_INTERVAL_THRESHOLD

        if self.heartbeat_task:
            self.heartbeat_task.cancel()

        self.last_heartbeat = time.time()

        async def watchdog():
            await asyncio.sleep(interval * 60)
            self.change_connection_state(ConnectionState.DISCONNECTED)

        self.heartbeat_task = asyncio.create_task(watchdog())

    def _construct_sdk_tcp_packet(self, data: Dict[str, Any], guid: Optional[str] = None) -> bytes:
        """Construct an SDK TCP packet."""
        used_guid = guid if guid else self.guid

        sdk_data = {
            "sdk": {
                "@_guid": used_guid,
                "in": data
            }
        }

        xml_str = self._build_xml(sdk_data)
        payload = '<?xml version="1.0" encoding="utf-8"?>' + xml_str

        # Count unicode characters for proper length calculation
        payload_bytes = payload.encode("utf-8")
        xml_str_len = len(payload_bytes)

        # Construct packet
        packet_len = 12 + xml_str_len
        packet = bytearray(packet_len)

        struct.pack_into("<H", packet, 0, packet_len)
        struct.pack_into("<H", packet, 2, CmdType.kSDKCmdAsk)
        struct.pack_into("<I", packet, 4, xml_str_len)
        struct.pack_into("<I", packet, 8, 0)  # index
        packet[12:] = payload_bytes

        return bytes(packet)

    async def sdk_cmd_get(self, cmd: str, timeout: float = 1.0) -> Dict[str, Any]:
        """
        Send an SDK command and wait for response.

        Args:
            cmd: Command name
            timeout: Timeout in seconds

        Returns:
            Response data

        Raises:
            Exception: If not connected or request fails
        """
        if self.connection_state != ConnectionState.CONNECTED:
            raise Exception(ErrorCode.NOT_CONNECTED.value)

        packet = self._construct_sdk_tcp_packet({"@_method": cmd})

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(data.get("sdk", {}).get("out"))

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.queue.push(cmd, rejecter, resolver, timeout)
            self.writer.write(packet)
            await self.writer.drain()
            return await future
        except Exception as e:
            self.change_connection_state(ConnectionState.DISCONNECTED)
            raise Exception(ErrorCode.REQUEST_PENDING.value)

    def _construct_file_transfer_packet(self, filename: str, filesize: int, filetype: int, md5: str) -> bytes:
        """Construct a file transfer start packet."""
        xml_str_len = 47 + len(filename) + 1
        packet = bytearray(xml_str_len)

        struct.pack_into("<H", packet, 0, xml_str_len)
        struct.pack_into("<H", packet, 2, CmdType.kFileStartAsk)

        # MD5 (32 bytes + null terminator)
        md5_bytes = md5.encode("ascii")
        packet[4:4 + len(md5_bytes)] = md5_bytes

        # File size (8 bytes, but only using first 4)
        struct.pack_into("<I", packet, 37, filesize)

        # File type
        struct.pack_into("<H", packet, 45, filetype)

        # Filename
        filename_bytes = filename.encode("ascii")
        packet[47:47 + len(filename_bytes)] = filename_bytes
        packet[47 + len(filename_bytes)] = 0

        return bytes(packet)

    async def transfer_file(self, file_data: bytes) -> None:
        """Transfer file data in chunks."""
        file_size = len(file_data)

        for offset in range(0, file_size, self.max_packet_size):
            packet_size = min(self.max_packet_size, file_size - offset)
            packet = bytearray(packet_size + 4)

            struct.pack_into("<H", packet, 0, len(packet))
            struct.pack_into("<H", packet, 2, CmdType.kFileContentAsk)
            packet[4:] = file_data[offset:offset + packet_size]

            progress = int(((offset + packet_size) / file_size) * 100)
            self.emit("uploadProgress", progress)

            self.writer.write(packet)
            await self.writer.drain()

    async def end_file_transfer(self) -> None:
        """End file transfer."""
        packet = struct.pack("<HH", 4, CmdType.kFileEndAsk)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(data)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        self.queue.push("kFileEndAsk", rejecter, resolver, 10.0)
        self.writer.write(packet)
        await self.writer.drain()

        await future

    async def _ask_service_version(self) -> int:
        """Request service version from device."""
        packet = struct.pack("<HHI", 8, CmdType.kSDKServiceAsk, self.TCP_VERSION)

        future = asyncio.Future()

        def resolver(data: Any) -> None:
            if not future.done():
                future.set_result(data)

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        self.queue.push("kSDKServiceAnswer", rejecter, resolver, 1.0)
        self.writer.write(packet)
        await self.writer.drain()

        return await future

    async def _ask_guid(self) -> str:
        """Request GUID from device."""
        packet = self._construct_sdk_tcp_packet({
            "@_method": "GetIFVersion",
            "version": {
                "@_value": hex(self.tcp_version)[2:]
            }
        }, "##GUID")

        future = asyncio.Future()

        def resolver(data: Dict[str, Any]) -> None:
            if not future.done():
                future.set_result(data.get("sdk", {}).get("@_guid"))

        def rejecter(error: Any) -> None:
            if not future.done():
                future.set_exception(Exception(str(error)))

        try:
            self.queue.push("GetIFVersion", rejecter, resolver, 1.0)
            self.writer.write(packet)
            await self.writer.drain()
            return await future
        except Exception:
            raise Exception(ErrorCode.REQUEST_PENDING.value)

    @staticmethod
    def _parse_xml(xml_str: str) -> Dict[str, Any]:
        """Parse XML string to dictionary."""
        root = ET.fromstring(xml_str)
        return DisplayCommunicator._element_to_dict(root)

    @staticmethod
    def _element_to_dict(element: ET.Element) -> Dict[str, Any]:
        """Convert XML element to dictionary."""
        result = {}

        # Add attributes
        for key, value in element.attrib.items():
            result[f"@_{key}"] = value

        # Add text content
        if element.text and element.text.strip():
            if len(element) == 0:  # No children
                return element.text.strip()

        # Add children
        for child in element:
            child_data = DisplayCommunicator._element_to_dict(child)
            if child.tag in result:
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data

        return {element.tag: result} if not result.get(element.tag) else result

    @staticmethod
    def _build_xml(data: Dict[str, Any], root_name: Optional[str] = None) -> str:
        """Build XML string from dictionary."""
        if root_name:
            element = DisplayCommunicator._dict_to_element(root_name, data)
        else:
            # Find root element
            for key, value in data.items():
                element = DisplayCommunicator._dict_to_element(key, value)
                break

        return ET.tostring(element, encoding="unicode")

    @staticmethod
    def _dict_to_element(tag: str, data: Any) -> ET.Element:
        """Convert dictionary to XML element."""
        element = ET.Element(tag)

        if isinstance(data, dict):
            for key, value in data.items():
                if key.startswith("@_"):
                    # Attribute
                    element.set(key[2:], str(value))
                elif isinstance(value, dict):
                    child = DisplayCommunicator._dict_to_element(key, value)
                    element.append(child)
                elif isinstance(value, list):
                    for item in value:
                        child = DisplayCommunicator._dict_to_element(key, item)
                        element.append(child)
                else:
                    child = ET.SubElement(element, key)
                    child.text = str(value)
        else:
            element.text = str(data)

        return element

    @staticmethod
    def decode_udp_response(data: bytes) -> UdpPacket:
        """Decode UDP response packet."""
        version = struct.unpack("<I", data[0:4])[0]
        header = struct.unpack("<H", data[4:6])[0]
        payload = data[6:15].decode("utf-8", errors="ignore").rstrip("\x00")
        serial_number = data[15:19].decode("utf-8", errors="ignore").rstrip("\x00")

        return UdpPacket(version, header, payload, serial_number)

    @staticmethod
    async def search_for_devices(network: str, port: int, timeout: float = 10.0) -> List[CandidateDevice]:
        """
        Search for devices on the network.

        Args:
            network: Broadcast address
            port: Port number
            timeout: Search timeout in seconds

        Returns:
            List of discovered devices
        """
        devices: List[CandidateDevice] = []

        message = struct.pack(
            "<IH",
            DisplayCommunicator.UDP_VERSION,
            CmdType.kSearchDeviceAsk
        )

        class DiscoveryProtocol(asyncio.DatagramProtocol):
            def __init__(self):
                self.transport = None

            def connection_made(self, transport):
                self.transport = transport
                sock = transport.get_extra_info("socket")
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                transport.sendto(message, (network, port))

            def datagram_received(self, data, addr):
                response = DisplayCommunicator.decode_udp_response(data)
                if response.header == CmdType.kSearchDeviceAnswer:
                    # Check for duplicates
                    if not any(d.model == response.payload + response.serial_number for d in devices):
                        devices.append(CandidateDevice(
                            response.payload + response.serial_number,
                            addr[0],
                            addr[1]
                        ))

        import socket
        loop = asyncio.get_event_loop()
        transport, protocol = await loop.create_datagram_endpoint(
            DiscoveryProtocol,
            local_addr=("0.0.0.0", 0)
        )

        await asyncio.sleep(timeout)
        transport.close()

        return devices
