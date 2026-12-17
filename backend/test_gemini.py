from google import genai
from dotenv import load_dotenv
import os

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

print("Gemini API key loaded:", bool(GEMINI_API_KEY))

client = genai.Client(
    api_key=GEMINI_API_KEY
)

response = client.models.generate_content(
    model="gemini-3.6-flash",
    contents="Explain RAG in one simple sentence."
)

print("\nGemini response:")
print(response.text)