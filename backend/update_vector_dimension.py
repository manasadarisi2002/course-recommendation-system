import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

connection = psycopg2.connect(DATABASE_URL)
cursor = connection.cursor()

cursor.execute("""
ALTER TABLE courses
ADD COLUMN IF NOT EXISTS embedding VECTOR(3072);
""")

connection.commit()

cursor.close()
connection.close()

print("Embedding column VECTOR(3072) added successfully!")