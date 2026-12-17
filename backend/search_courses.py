import os
import psycopg2
from dotenv import load_dotenv
from google import genai

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

EMBEDDING_MODEL = "models/gemini-embedding-2"


def generate_query_embedding(query):
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=query
    )

    return response.embeddings[0].values


def search_courses(query, limit=5):

    print(f"\nSearching for: {query}")

    # Generate embedding for user query
    query_embedding = generate_query_embedding(query)

    print("Query embedding generated.")
    print("Dimensions:", len(query_embedding))

    # Connect to PostgreSQL
    connection = psycopg2.connect(DATABASE_URL)
    cursor = connection.cursor()

    # Semantic similarity search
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
            limit
        )
    )

    results = cursor.fetchall()

    cursor.close()
    connection.close()

    return results


if __name__ == "__main__":

    user_query = input(
        "\nEnter what you want to learn: "
    )

    results = search_courses(user_query)

    print("\n====================================")
    print("TOP COURSE RECOMMENDATIONS")
    print("====================================")

    for index, course in enumerate(results, start=1):

        (
            course_id,
            title,
            provider,
            domain,
            level,
            duration,
            skills,
            career_paths,
            description,
            url,
            similarity
        ) = course

        print(f"\n{index}. {title}")
        print(f"Provider: {provider}")
        print(f"Domain: {domain}")
        print(f"Level: {level}")
        print(f"Duration: {duration}")
        print(f"Skills: {skills}")
        print(f"Career Paths: {career_paths}")
        print(f"Similarity: {similarity:.4f}")
        print(f"URL: {url}")