import os

from dotenv import load_dotenv
from groq import Groq

from app.prompts.rag_prompt import SYSTEM_PROMPT, build_rag_prompt


load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


MAX_CONTEXT_CHARS = 7000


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
