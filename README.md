## DO NOT USE THIS MODULE IN PRODUCTION YET!

This repository now contains both TypeScript/Node.js and Python implementations.

It's an early attempt at creating simple communicator between applications and Huidu SDK enabled cards.

I'm working with D16 model and full RGB display modules.

## Python Version

A complete Python implementation is now available! See [README_PYTHON.md](README_PYTHON.md) for Python-specific documentation.

**Quick start with Python:**
```bash
pip install -e .
```

```python
import asyncio
from huidu_sdk import DisplayDevice, Program, TextComponent

async def main():
    device = DisplayDevice("192.168.1.100", 10001)
    await device.init()
    # ... use the device
    await device.deinit()

asyncio.run(main())
```

## TypeScript/Node.js Version

The original TypeScript implementation is still available in the `src/` directory.

If you have issues or feature requests please go to my git repo
