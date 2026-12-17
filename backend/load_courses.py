import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Dataset path
DATASET_PATH = os.path.join(
    "..",
    "data",
    "processed",
    "courses_cleaned.csv"
)

print("Loading dataset...")

df = pd.read_csv(DATASET_PATH)

print(f"Total courses found: {len(df)}")
print("Columns:")
print(df.columns.tolist())

# Replace NaN values with empty strings
df = df.fillna("")

# Connect to PostgreSQL
connection = psycopg2.connect(DATABASE_URL)
cursor = connection.cursor()

print("Connected to PostgreSQL.")

# Insert courses
for _, row in df.iterrows():

    cursor.execute(
        """
        INSERT INTO courses (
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
            course_text
        )
        VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        )
        ON CONFLICT (id)
        DO UPDATE SET
            title = EXCLUDED.title,
            provider = EXCLUDED.provider,
            domain = EXCLUDED.domain,
            level = EXCLUDED.level,
            duration = EXCLUDED.duration,
            skills = EXCLUDED.skills,
            career_paths = EXCLUDED.career_paths,
            prerequisites = EXCLUDED.prerequisites,
            description = EXCLUDED.description,
            url = EXCLUDED.url,
            course_text = EXCLUDED.course_text;
        """,
        (
            str(row["id"]),
            str(row["title"]),
            str(row["provider"]),
            str(row["domain"]),
            str(row["level"]),
            str(row["duration"]),
            str(row["skills"]),
            str(row["career_paths"]),
            str(row["prerequisites"]),
            str(row["description"]),
            str(row["url"]),
            str(row["course_text"])
        )
    )

connection.commit()

cursor.close()
connection.close()

print("Courses inserted successfully!")
