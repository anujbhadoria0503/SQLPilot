import pandas as pd
from sqlalchemy import (
    Table,
    Column,
    MetaData,
    Integer,
    Float,
    String,
    Boolean,
    inspect,
)
from .connection import engine
from ..services.file_loader import load_file
def pandas_to_sqlalchemy_type(dtype):
    if pd.api.types.is_integer_dtype(dtype):
        return Integer
    if pd.api.types.is_float_dtype(dtype):
        return Float
    if pd.api.types.is_bool_dtype(dtype):
        return Boolean
    return String
def table_exists(table_name):
    inspector = inspect(engine)
    return inspector.has_table(
        table_name
    )
def create_table_from_dataframe(
    df,
    table_name
):
    if table_exists(table_name):
        raise ValueError(
            f"Table '{table_name}' already exists. "
            "Data was not inserted."
        )
    metadata = MetaData()
    columns = []
    for column_name in df.columns:
        columns.append(
            Column(
                str(column_name),
                pandas_to_sqlalchemy_type(
                    df[column_name].dtype
                )
            )
        )
    table = Table(
        table_name,
        metadata,
        *columns
    )
    metadata.create_all(
        engine
    )
    return table
def insert_dataframe(
    df,
    table
):
    records = df.to_dict(
        orient="records"
    )
    with engine.begin() as connection:
        if records:
            connection.execute(
                table.insert(),
                records
            )

    return len(records)
def load_file_to_database(
    file_path,
    table_name
):
    df = load_file(
        file_path
    )
    table = create_table_from_dataframe(
        df,
        table_name
    )
    rows_inserted = insert_dataframe(
        df,
        table
    )
    return {
        "table": table_name,
        "rows_inserted": rows_inserted,
        "columns": list(df.columns),
    }
