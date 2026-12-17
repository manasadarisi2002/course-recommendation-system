import pandas as pd
import os


# Path to the course dataset
DATASET_PATH = os.path.join(
    os.path.dirname(__file__),
    "courses.csv"
)


def prepare_dataset():
    print("Loading course dataset...")

    # Load CSV
    df = pd.read_csv(DATASET_PATH)

    print(f"Dataset loaded successfully.")
    print(f"Rows: {len(df)}")
    print(f"Columns: {list(df.columns)}")

    # Remove completely empty rows
    df = df.dropna(how="all")

    # Replace missing values with empty strings
    df = df.fillna("")

    # Create a combined text field for RAG
    df["course_text"] = (
        "Title: " + df["title"].astype(str) + "\n"
        + "Provider: " + df["provider"].astype(str) + "\n"
        + "Domain: " + df["domain"].astype(str) + "\n"
        + "Level: " + df["level"].astype(str) + "\n"
        + "Duration: " + df["duration"].astype(str) + "\n"
        + "Skills: " + df["skills"].astype(str) + "\n"
        + "Career Paths: " + df["career_paths"].astype(str) + "\n"
        + "Prerequisites: " + df["prerequisites"].astype(str) + "\n"
        + "Description: " + df["description"].astype(str)
    )

    print("\nDataset preparation completed.")

    print("\nFirst course:")
    print(df.iloc[0]["course_text"])

    return df


if __name__ == "__main__":
    prepare_dataset()