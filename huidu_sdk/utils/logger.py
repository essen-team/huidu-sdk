import logging
import os
from pathlib import Path

# Create logs directory if it doesn't exist
log_dir = Path("./logs")
log_dir.mkdir(exist_ok=True)

# Create logger
logger = logging.getLogger("huidu-sdk")
logger.setLevel(logging.DEBUG)

# Create formatters
file_formatter = logging.Formatter(
    '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "huidu-sdk", "message": "%(message)s"}',
    datefmt="%Y-%m-%d %H:%M:%S"
)
console_formatter = logging.Formatter(
    "%(levelname)s - %(message)s"
)

# File handler for errors
error_handler = logging.FileHandler(log_dir / "quick-start-error.log")
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(file_formatter)

# File handler for all logs
combined_handler = logging.FileHandler(log_dir / "quick-start-combined.log")
combined_handler.setLevel(logging.DEBUG)
combined_handler.setFormatter(file_formatter)

# Console handler (only in non-production)
if os.environ.get("NODE_ENV") != "production":
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

# Add handlers to logger
logger.addHandler(error_handler)
logger.addHandler(combined_handler)
