import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def load_all_courses():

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
            url
        FROM courses;
        """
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
            "url": row[10]
        })

    return courses