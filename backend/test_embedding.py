from google import genai
from dotenv import load_dotenv
import os

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=API_KEY)

text = """
Python for Everybody Specialization.
Provider: Coursera.
Domain: Programming Fundamentals.
Level: Beginner.
Skills: Python, Data Structures, Web Scraping, SQL Basics.
Career Paths: Backend Developer, Data Analyst, AI Engineer.
"""

print("Testing Gemini Embedding 2...")

response = client.models.embed_content(
    model="models/gemini-embedding-2",
    contents=text
)

embedding = response.embeddings[0].values

print("Embedding generated successfully!")
print("Embedding dimensions:", len(embedding))
print("First 10 values:")
print(embedding[:10])