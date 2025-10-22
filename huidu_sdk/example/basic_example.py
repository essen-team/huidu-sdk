"""
Basic example of using the Huidu SDK in Python.

This example demonstrates:
- Device discovery
- Connecting to a device
- Creating and uploading a program
- File upload
- Display control
"""

import asyncio
from huidu_sdk import (
    DisplayDevice,
    DisplayCommunicator,
    Program,
    TextComponent,
    ImageComponent
)


async def discover_devices():
    """Discover devices on the network."""
    print("Searching for devices...")
    devices = await DisplayCommunicator.search_for_devices("255.255.255.255", 10001, timeout=5.0)

    print(f"\nFound {len(devices)} device(s):")
    for device in devices:
        print(f"  - {device.model} at {device.address}:{device.port}")

    return devices


async def basic_usage_example(device_ip: str):
    """Basic usage example."""
    # Create device instance
    device = DisplayDevice(device_ip, 10001)

    # Register event handlers
    device.on("connectionStateChange", lambda state: print(f"Connection state: {state}"))
    device.on("uploadProgress", lambda progress: print(f"Upload progress: {progress}%"))

    try:
        # Connect to device
        print(f"\nConnecting to {device_ip}...")
        await device.init()

        # Get device information
        print(f"Device name: {await device.get_name()}")
        print(f"Brightness: {await device.get_brightness()}")

        # Set brightness
        print("\nSetting brightness to 80%...")
        await device.set_brightness(80)

        # Create a program
        print("\nCreating program...")
        program = Program()

        # Add a text component
        text = TextComponent(
            x=0,
            y=0,
            width=128,
            height=32,
            alpha=255,
            font="simsun",
            text="Hello from Python!"
        )
        program.add_component("text1", text)

        # Upload program
        print("Uploading program...")
        await device.add_program(program)

        print("\nProgram uploaded successfully!")

        # Upload an image file (if you have one)
        # print("\nUploading image...")
        # await device.upload_file("path/to/image.png", "test.png")

        # List files on device
        print("\nFiles on device:")
        files = await device.list_files()
        for file in files:
            print(f"  - {file['name']} ({file['size']} bytes, type: {file['type']})")

    except Exception as e:
        print(f"Error: {e}")

    finally:
        # Disconnect
        print("\nDisconnecting...")
        await device.deinit()
        print("Done!")


async def main():
    """Main entry point."""
    # Option 1: Discover devices
    # devices = await discover_devices()
    # if devices:
    #     await basic_usage_example(devices[0].address)

    # Option 2: Connect directly to known IP
    device_ip = "192.168.1.100"  # Replace with your device IP
    await basic_usage_example(device_ip)


if __name__ == "__main__":
    asyncio.run(main())
