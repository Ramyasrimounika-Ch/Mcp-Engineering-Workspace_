from groq import Groq
from app.config import GROQ_API_KEY
client = Groq(api_key=GROQ_API_KEY)
def ask_groq(message: str) -> str:
    """Send a message to Groq and return the model's response."""

    response = client.chat.completions.create(
        model="qwen/qwen3.8-27b",
        messages=[
            {
                "role": "user",
                "content": message,
            }
        ],
        temperature=0.2,
    )

    return response.choices[0].message.content or ""
