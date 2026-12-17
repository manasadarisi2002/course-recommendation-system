from rag_service import retrieve_courses, generate_recommendation


query = input(
    "\nWhat course are you looking for?\n> "
)

print("\nRetrieving relevant courses...")

courses = retrieve_courses(
    query,
    limit=5
)

print(f"Retrieved {len(courses)} courses.")

print("\nGenerating recommendation using Gemini...")

recommendation = generate_recommendation(
    query,
    courses
)

print("\n======================================")
print("AI COURSE RECOMMENDATION")
print("======================================")

print(recommendation)