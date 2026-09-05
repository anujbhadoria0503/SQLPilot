import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq
# Set base project directory
BASE_DIR = Path(
    __file__
).resolve().parents[2]
# Set environment file path
ENV_FILE = BASE_DIR / ".env"
# Load environment variables
load_dotenv(
    ENV_FILE,
    override=True
)
# Create and return the Groq LLM
def get_llm():
    api_key = os.getenv(
        "GROQ_API_KEY"
    )
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is not configured."
        )
    return ChatGroq(
        model="qwen/qwen3.6-27b",
        temperature=0,
        api_key=api_key,
    )