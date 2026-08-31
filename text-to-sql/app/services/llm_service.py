import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
load_dotenv(
    "/Users/anujsarita/Documents/SQLPilot/text-to-sql/.env",
    override=True
)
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
        model="openai/gpt-oss-120b",
        temperature=0,
        api_key=api_key,
    )
