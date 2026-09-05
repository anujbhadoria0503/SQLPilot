import re
from langchain_core.tools import tool
import os
from sqlalchemy import text, create_engine
from ..database.connection import get_database_path
from ..services.logger import get_logger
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
# Define allowed SQL commands
ALLOWED_COMMANDS = {
    "SELECT",
    "INSERT",
    "UPDATE",
    "DELETE",
}
# Define blocked SQL keywords
BLOCKED_KEYWORDS = {
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "VACUUM",
}
@tool
def validate_sql(sql: str) -> tuple[bool, str]:
    """
    SQL ko execute karne se pehle validate karta hai.
    """
    logger.info(
        "SQL validation started"
    )
    if not isinstance(sql, str):
        logger.warning(
            "SQL is not a string"
        )
        return (
            False,
            "SQL must be a string"
        )
    sql = sql.strip()
    if not sql:
        logger.warning(
            "Empty SQL query"
        )
        return (
            False,
            "SQL query is empty"
        )
    statements = [
        statement.strip()
        for statement in sql.split(";")
        if statement.strip()
    ]
    if len(statements) > 1:
        logger.warning(
            "Multiple SQL statements rejected"
        )
        return (
            False,
            "Multiple SQL statements are not allowed"
        )
    sql = sql.rstrip(";").strip()
    sql_without_comments = re.sub(
        r"--.*?$",
        "",
        sql,
        flags=re.MULTILINE,
    )
    sql_without_comments = re.sub(
        r"/\*.*?\*/",
        "",
        sql_without_comments,
        flags=re.DOTALL,
    ).strip()
    match = re.match(
        r"^\s*([A-Za-z]+)",
        sql_without_comments,
    )
    if not match:
        logger.warning(
            "Unable to identify SQL operation"
        )
        return (
            False,
            "Unable to identify SQL operation"
        )
    command = match.group(1).upper()
    if command not in ALLOWED_COMMANDS:
        logger.warning(
            "Blocked SQL operation: %s",
            command,
        )
        return (
            False,
            f"SQL operation '{command}' is not allowed"
        )
    words = {
        word.upper()
        for word in re.findall(
            r"\b[A-Za-z_]+\b",
            sql_without_comments,
        )
    }
    dangerous = words.intersection(
        BLOCKED_KEYWORDS
    )
    if dangerous:
        keyword = sorted(dangerous)[0]
        logger.warning(
            "Blocked dangerous SQL keyword: %s",
            keyword,
        )
        return (
            False,
            f"SQL keyword '{keyword}' is not allowed"
        )
    if command == "UPDATE":
        if not re.search(
            r"\bWHERE\b",
            sql_without_comments,
            flags=re.IGNORECASE,
        ):
            logger.warning(
                "UPDATE without WHERE rejected"
            )
            return (
                False,
                "UPDATE queries must contain a WHERE clause"
            )
    if command == "DELETE":
        if not re.search(
            r"\bWHERE\b",
            sql_without_comments,
            flags=re.IGNORECASE,
        ):
            logger.warning(
                "DELETE without WHERE rejected"
            )
            return (
                False,
                "DELETE queries must contain a WHERE clause"
            )
    try:
        with get_engine().connect() as connection:
            connection.execute(
                text(
                    "EXPLAIN " + sql_without_comments
                )
            )
        logger.info(
            "SQL validation successful: %s",
            command,
        )
        return (
            True,
            "SQL query is valid"
        )
    except Exception as e:
        logger.error(
            "SQL validation failed: %s",
            e,
        )
        return (
            False,
            f"Invalid SQL: {e}"
        )