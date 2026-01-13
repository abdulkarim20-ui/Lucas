"""
Logging configuration for Lucas application
Provides centralized logging with file and console output
"""

import logging
from pathlib import Path
import sys

# Create logs directory
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Configure root logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_DIR / "lucas.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# Create module-level logger
logger = logging.getLogger("lucas")

# Set third-party loggers to WARNING to reduce noise
logging.getLogger("PIL").setLevel(logging.WARNING)
logging.getLogger("werkzeug").setLevel(logging.WARNING)
logging.getLogger("waitress").setLevel(logging.INFO)
