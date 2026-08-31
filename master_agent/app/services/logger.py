import logging
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parents[2]
LOG_DIR=BASE_DIR/"logs"
LOG_DIR.mkdir(parents=True,exist_ok=True)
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
def get_logger(name):
    return logging.getLogger(name)
