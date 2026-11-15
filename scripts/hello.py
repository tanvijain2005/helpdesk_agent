"""Stage 0 verification script.

Makes a single call to ChatGroq using the model configured in .env
and prints the model's reply.

Usage:
    uv run python -m scripts.hello
"""

from langchain_groq import ChatGroq
from src.config import GROQ_API_KEY, LLM_MODEL


def main():
    print(f"Connecting to Groq with model: '{LLM_MODEL}' (temperature=0)...")

    # Initialize ChatGroq using settings from src.config
    llm = ChatGroq(
        model=LLM_MODEL,
        api_key=GROQ_API_KEY,
        temperature=0,
    )

    # Send one test message
    prompt = "Hello! Please confirm in one short sentence that DeskPilot Stage 0 setup is working."
    print(f"Prompt: \"{prompt}\"\n")

    response = llm.invoke(prompt)

    print("Groq Response:")
    print("-" * 50)
    print(response.content)
    print("-" * 50)


if __name__ == "__main__":
    main()

