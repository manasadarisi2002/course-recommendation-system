import os
import time
import psycopg2
from dotenv import load_dotenv
from google import genai

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)

EMBEDDING_MODEL = "models/gemini-embedding-2"


def generate_embedding(text):
    """
    Generate a vector embedding using Gemini.
    """

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text
    )

    return response.embeddings[0].values


def main():

    print("Connecting to PostgreSQL...")

    connection = psycopg2.connect(DATABASE_URL)
    cursor = connection.cursor()

    # Get courses that don't have embeddings yet
    cursor.execute("""
        SELECT id, title, course_text
        FROM courses
        WHERE embedding IS NULL
        ORDER BY id;
    """)

    courses = cursor.fetchall()

    print(f"Courses requiring embeddings: {len(courses)}")

    if not courses:
        print("All courses already have embeddings.")
        cursor.close()
        connection.close()
        return

    for index, (course_id, title, course_text) in enumerate(courses, start=1):

        print(f"\n[{index}/{len(courses)}] Processing: {title}")

        try:

            # Generate Gemini embedding
            embedding = generate_embedding(course_text)

            print(f"Embedding dimensions: {len(embedding)}")

            # Store embedding in PostgreSQL
            cursor.execute(
                """
                UPDATE courses
                SET embedding = %s
                WHERE id = %s;
                """,
                (embedding, course_id)
            )

            connection.commit()

            print("Embedding stored successfully.")

            # Small delay between API calls
            time.sleep(1)

        except Exception as e:

            print(f"Failed to process course: {title}")
            print("Error:", e)

            connection.rollback()

    cursor.close()
    connection.close()

    print("\n===================================")
    print("Embedding generation completed!")
    print("===================================")


if __name__ == "__main__":
    main()