import logging
from pathlib import Path
# Set base project directory
BASE_DIR=Path(__file__).resolve().parents[2]
# Create logs directory
LOG_DIR=BASE_DIR/"logs"
LOG_DIR.mkdir(parents=True,exist_ok=True)
# Set log file path
LOG_FILE=LOG_DIR/"app.log"
# Configure application logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(),
    ],
)
# Reduce HTTP client log noise
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
# Return a logger for the given module
def get_logger(name):
    return logging.getLogger(name)