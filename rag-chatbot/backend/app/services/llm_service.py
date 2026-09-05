import os
from dotenv import load_dotenv
from groq import Groq
from app.prompts.rag_prompt import SYSTEM_PROMPT, build_rag_prompt
# Load environment variables
load_dotenv()
# Create Groq client
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)
# Define maximum context length
MAX_CONTEXT_CHARS = 7000
# Generate answer using Groq
def ask_groq(question: str, context: str):
    if not context:
        context = "No relevant information was retrieved from the document."
    if len(context) > MAX_CONTEXT_CHARS:
        context = context[:MAX_CONTEXT_CHARS]
    prompt = build_rag_prompt(
        context=context,
        question=question,
    )
    completion = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.7,
        max_tokens=512,
    )
    return completion.choices[0].message.content