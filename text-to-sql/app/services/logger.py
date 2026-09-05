import logging
from pathlib import Path
# Define log directory
LOG_DIR=Path("logs")
LOG_DIR.mkdir(parents=True,exist_ok=True)
# Define log file
LOG_FILE=LOG_DIR/"app.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(),
    ],
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
# Return logger instance
def get_logger(name):
    return logging.getLogger(name)