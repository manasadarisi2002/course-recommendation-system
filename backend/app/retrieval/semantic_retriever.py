import os
import psycopg2
from dotenv import load_dotenv
from google import genai

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(
    api_key=GEMINI_API_KEY
)

EMBEDDING_MODEL = "models/gemini-embedding-2"


def generate_embedding(text):

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text
    )

    return response.embeddings[0].values


def semantic_search(query, top_k=10):

    query_embedding = generate_embedding(query)

    connection = psycopg2.connect(DATABASE_URL)
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            title,
            provider,
            domain,
            level,
            duration,
            skills,
            career_paths,
            prerequisites,
            description,
            url,
            1 - (embedding <=> %s::vector) AS similarity
        FROM courses
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
        """,
        (
            query_embedding,
            query_embedding,
            top_k
        )
    )

    rows = cursor.fetchall()

    cursor.close()
    connection.close()

    courses = []

    for row in rows:

        courses.append({
            "id": row[0],
            "title": row[1],
            "provider": row[2],
            "domain": row[3],
            "level": row[4],
            "duration": row[5],
            "skills": row[6],
            "career_paths": row[7],
            "prerequisites": row[8],
            "description": row[9],
            "url": row[10],
            "similarity": float(row[11])
        })

    return courses