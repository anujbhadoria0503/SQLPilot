from pathlib import Path
from .database_loader import (
    load_file_to_database
)
# Upload file into session database
def upload_file(
    file_path,
    table_name,
    session_id=None,
):
    source_path = Path(
        file_path
    )
    result = load_file_to_database(
        str(source_path),
        table_name,
        session_id,
    )
    return {
        "file_name": source_path.name,
        "table": result["table"],
        "rows_inserted": result["rows_inserted"],
        "columns": result["columns"],
    }