from pathlib import Path
import pandas as pd
# Load CSV or Excel file
def load_file(file_path):
    extension = Path(
        file_path
    ).suffix.lower()
    if extension == ".csv":
        try:
            return pd.read_csv(
                file_path,
                encoding="utf-8"
            )
        except UnicodeDecodeError:
            return pd.read_csv(
                file_path,
                encoding="cp1252"
            )
    if extension in [".xlsx", ".xls"]:
        return pd.read_excel(
            file_path
        )
    raise ValueError(
        "Only CSV, XLSX and XLS files are supported."
    )
# Get schema information from dataframe
def get_file_schema(df):
    return [
        {
            "column": column,
            "data_type": str(
                df[column].dtype
            ),
        }
        for column in df.columns
    ]