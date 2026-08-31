from langchain_core.tools import tool
from sqlalchemy import text
from ..database.connection import engine
from ..services.logger import get_logger
from .sql_validator import validate_sql
logger = get_logger(__name__)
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
        with engine.begin() as connection:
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
