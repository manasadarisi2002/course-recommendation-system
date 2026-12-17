import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

connection = psycopg2.connect(DATABASE_URL)
cursor = connection.cursor()

cursor.execute("""
CREATE EXTENSION IF NOT EXISTS vector;
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS courses (
    id TEXT PRIMARY KEY,
    title TEXT,
    provider TEXT,
    domain TEXT,
    level TEXT,
    duration TEXT,
    skills TEXT,
    career_paths TEXT,
    prerequisites TEXT,
    description TEXT,
    url TEXT,
    course_text TEXT,
    embedding VECTOR(768)
);
""")

connection.commit()

cursor.close()
connection.close()

print("Courses table created successfully.")