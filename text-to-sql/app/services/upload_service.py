from pathlib import Path
from ..database.database_loader import load_file_to_database
def upload_file(file_path, table_name):
    """
    File ko directly database mein load karta hai.
    """
    source_path = Path(file_path)
    result = load_file_to_database(
        str(source_path),
        table_name
    )
    return {
        "file_name": source_path.name,
        "table": result["table"],
        "rows_inserted": result["rows_inserted"],
        "columns": result["columns"],
    }
