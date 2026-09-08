import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
# Load environment variables
load_dotenv(
    "/Users/anujsarita/Documents/SQLPilot/text-to-sql/.env",
    override=True
)
# Create and return Groq LLM client
def get_llm():
    """
    Groq LLM client return karta hai.
    """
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
        max_tokens=512,
        api_key=api_key,
    )
