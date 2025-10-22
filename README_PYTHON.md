# Huidu SDK - Python Implementation

## ⚠️ DO NOT USE THIS MODULE IN PRODUCTION YET!

This is a Python port of the Node.js Huidu SDK - an early attempt at creating simple communication between Python and Huidu SDK enabled cards.

Tested with D16 model and full RGB display modules.

If you have issues or feature requests please go to the [GitHub repository](https://github.com/KryQ/node-huidu-sdk).

## Installation

### From source:
```bash
pip install -e .
```

### Using pip (when published):
```bash
pip install huidu-sdk
```

## Requirements

- Python 3.7 or higher
- No external dependencies (uses Python standard library only)

## Quick Start

```python
import asyncio
from huidu_sdk import DisplayDevice, Program, TextComponent

async def main():
    # Create device instance
    device = DisplayDevice("192.168.1.100", 10001)

    # Connect
    await device.init()

    # Get device info
    name = await device.get_name()
    print(f"Device: {name}")

    # Create a program with text
    program = Program()
    text = TextComponent(
        x=0, y=0, width=128, height=32,
        alpha=255, font="simsun", text="Hello World!"
    )
    program.add_component("text1", text)

    # Upload program
    await device.add_program(program)

    # Disconnect
    await device.deinit()

if __name__ == "__main__":
    asyncio.run(main())
```

## Features

### Device Discovery
```python
from huidu_sdk import DisplayCommunicator

devices = await DisplayCommunicator.search_for_devices(
    "255.255.255.255",
    10001,
    timeout=5.0
)

for device in devices:
    print(f"{device.model} at {device.address}")
```

### Display Control
```python
# Set brightness (1-100)
await device.set_brightness(80)

# Turn display on/off
await device.turn_on()
await device.turn_off()

# Reboot device
await device.reboot(delay=10)
```

### File Management
```python
# Upload file
await device.upload_file("image.png", "display_image.png")

# List files
files = await device.list_files()
for file in files:
    print(f"{file['name']}: {file['size']} bytes")

# Delete files
await device.delete_files("old_image.png")
await device.delete_files(["file1.png", "file2.png"])
```

### Program Management
```python
from huidu_sdk import Program, TextComponent, ImageComponent

# Create program
program = Program()

# Add text component
text = TextComponent(
    x=0, y=0, width=128, height=32,
    alpha=255, font="simsun", text="Hello!"
)
program.add_component("text", text)

# Add image component
image = ImageComponent(
    x=0, y=32, width=128, height=64,
    alpha=255, name="logo.png"
)
program.add_component("image", image)

# Upload program
await device.add_program(program)

# Update existing program
text.set_text("Updated text!")
await device.update_program(program)
```

### Event Handling
```python
device.on("connectionStateChange", lambda state: print(f"State: {state}"))
device.on("uploadProgress", lambda progress: print(f"Progress: {progress}%"))
```

## Components

### TextComponent
Display text with various styling options:
```python
text = TextComponent(x=0, y=0, width=128, height=32, alpha=255, font="simsun", text="Hello")
text.set_color("#FF0000")  # Red text
text.set_justify("center")  # Center alignment
text.set_sliding_text(True)  # Enable scrolling
```

### ImageComponent
Display images:
```python
image = ImageComponent(x=0, y=0, width=128, height=64, alpha=255, name="image.png")
# Optional: provide MD5 hash
image = ImageComponent(x=0, y=0, width=128, height=64, alpha=255, name="image.png", md5="...")
```

### VideoComponent
Display videos:
```python
from huidu_sdk import VideoComponent

video = VideoComponent(x=0, y=0, width=128, height=64, alpha=255, video="video.mp4")
```

### ParkingSpacesComponent
Display parking availability:
```python
from huidu_sdk import ParkingSpacesComponent

parking = ParkingSpacesComponent(
    x=0, y=0, width=128, height=32,
    alpha=255, font="simsun",
    text="Parking:", status="open",
    free_spaces=42, max_spaces=100
)
# Update status
parking.set_status(text="Parking:", free_spaces=38, max_spaces=100)
```

## API Reference

### DisplayDevice

#### Connection
- `await init()` - Connect to device
- `await deinit()` - Disconnect from device

#### Device Information
- `await get_name()` - Get device name
- `await set_name(name)` - Set device name
- `await get_device_info()` - Get device information
- `await get_network_info()` - Get network information

#### Display Control
- `await get_brightness()` - Get brightness (1-100)
- `await set_brightness(brightness)` - Set brightness (1-100)
- `await turn_on()` - Turn display on
- `await turn_off()` - Turn display off
- `await reboot(delay=10)` - Reboot device

#### File Management
- `await list_files()` - List all files
- `await upload_file(file_path, file_name=None)` - Upload file
- `await delete_files(files)` - Delete file(s)

#### Program Management
- `await add_program(program)` - Add new program
- `await update_program(program)` - Update existing program
- `await get_program()` - Get current program (JSON)
- `await switch_program(guid, index)` - Switch to program

#### Fonts
- `await list_fonts()` - List all fonts
- `await reload_all_fonts()` - Reload fonts

#### Other
- `await set_boot_logo(name)` - Set boot logo
- `await set_eth()` - Configure ethernet

## Differences from TypeScript Version

1. **Async/Await**: All I/O operations use Python's `async`/`await` syntax
2. **Type Hints**: Full type annotations for better IDE support
3. **Snake Case**: Python naming conventions (e.g., `set_brightness` instead of `setBrightness`)
4. **No External Dependencies**: Uses only Python standard library
5. **Event System**: Simplified event emitter using callbacks

## Migration from TypeScript

### TypeScript:
```typescript
const device = new DisplayDevice("192.168.1.100", 10001);
device.init();

device.on("connectionStateChange", (state) => {
    console.log("State:", state);
});

await device.setBrightness(80);
```

### Python:
```python
device = DisplayDevice("192.168.1.100", 10001)
await device.init()

device.on("connectionStateChange", lambda state: print(f"State: {state}"))

await device.set_brightness(80)
```

## Examples

See the `huidu_sdk/example/` directory for more examples:
- `basic_example.py` - Basic usage and device discovery

## License

BSD 3-Clause License

## Author

KryQ (b@rubble.com)
https://www.kryq.me

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
