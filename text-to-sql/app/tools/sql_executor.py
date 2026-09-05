from langchain_core.tools import tool
import os
from sqlalchemy import text, create_engine
from ..database.connection import get_database_path
from ..services.logger import get_logger
from .sql_validator import validate_sql
logger = get_logger(__name__)
# Create database engine for current session
def get_engine():
    session_id = os.getenv("SQLPILOT_SESSION_ID")
    database_path = get_database_path(session_id)
    return create_engine(
        f"sqlite:///{database_path}",
        connect_args={
            "check_same_thread": False
        }
    )
# Execute validated SQL query on database
@tool
def execute_sql(sql: str) -> dict:
    """
    Valid SQL query ko database par execute karta hai.
    """
    logger.info(
        "SQL execution requested"
    )
    valid, message = validate_sql.invoke(
        {"sql": sql}
    )
    if not valid:
        logger.warning(
            "SQL execution stopped: validation failed"
        )
        return {
            "success": False,
            "error": message,
            "executed": False,
        }
    try:
        command = (
            sql.strip()
            .rstrip(";")
            .split()[0]
            .upper()
        )
        logger.info(
            "Executing SQL command: %s",
            command
        )
        with get_engine().begin() as connection:
            result = connection.execute(
                text(sql)
            )
            if command == "SELECT":
                rows = result.mappings().all()
                logger.info(
                    "SELECT executed successfully; rows=%s",
                    len(rows)
                )
                return {
                    "success": True,
                    "columns": list(
                        result.keys()
                    ),
                    "rows": [
                        dict(row)
                        for row in rows
                    ],
                    "executed": True,
                }
            rows_affected = result.rowcount
            logger.info(
                "%s executed successfully; rows_affected=%s",
                command,
                rows_affected
            )
            return {
                "success": True,
                "message": (
                    f"{command} executed successfully"
                ),
                "rows_affected": rows_affected,
                "executed": True,
            }
    except Exception as e:
        logger.exception(
            "SQL execution failed"
        )
        return {
            "success": False,
            "error": str(e),
            "executed": False,
        }