from google import genai
from dotenv import load_dotenv
import os

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(
    api_key=GEMINI_API_KEY
)

print("\nModels available for generateContent:\n")

for model in client.models.list():
    if "generateContent" in model.supported_actions:
        print(model.name)