def hybrid_search(
    semantic_results,
    bm25_results,
    top_k=10
):

    combined = {}

    # Semantic search results
    for rank, course in enumerate(
        semantic_results,
        start=1
    ):

        course_id = course["id"]

        combined[course_id] = {
            **course,
            "semantic_rank": rank,
            "bm25_rank": None
        }

    # BM25 results
    for rank, course in enumerate(
        bm25_results,
        start=1
    ):

        course_id = course["id"]

        if course_id not in combined:

            combined[course_id] = {
                **course,
                "semantic_rank": None,
                "bm25_rank": rank
            }

        else:

            combined[course_id]["bm25_rank"] = rank

    # Reciprocal Rank Fusion
    for course in combined.values():

        score = 0.0

        if course["semantic_rank"] is not None:

            score += 1 / (
                60 + course["semantic_rank"]
            )

        if course["bm25_rank"] is not None:

            score += 1 / (
                60 + course["bm25_rank"]
            )

        course["hybrid_score"] = score

    results = sorted(
        combined.values(),
        key=lambda x: x["hybrid_score"],
        reverse=True
    )

    return results[:top_k]