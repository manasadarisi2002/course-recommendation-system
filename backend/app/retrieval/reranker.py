import re


def tokenize(text):
    return set(
        re.findall(
            r"[a-zA-Z0-9+#.-]+",
            str(text).lower()
        )
    )


def rerank_courses(query, courses, top_k=5):

    query_lower = query.lower()
    query_words = tokenize(query)

    scored_courses = []

    # --------------------------------------------------
    # Detect known skills
    # --------------------------------------------------

    known_python = (
        "know basic python" in query_lower
        or "basic python" in query_lower
        or "python knowledge" in query_lower
        or "know python" in query_lower
    )

    # --------------------------------------------------
    # Detect user level
    # --------------------------------------------------

    is_beginner = (
        "beginner" in query_lower
        or "new to" in query_lower
        or "starting" in query_lower
    )

    # --------------------------------------------------
    # Detect career goal
    # --------------------------------------------------

    wants_ai_engineer = (
        "ai engineer" in query_lower
    )

    wants_ml_engineer = (
        "machine learning engineer" in query_lower
    )

    for course in courses:

        # --------------------------------------------------
        # Course text
        # --------------------------------------------------

        course_text = " ".join([
            str(course.get("title", "")),
            str(course.get("domain", "")),
            str(course.get("level", "")),
            str(course.get("skills", "")),
            str(course.get("career_paths", "")),
            str(course.get("prerequisites", "")),
            str(course.get("description", ""))
        ]).lower()

        course_words = tokenize(course_text)

        # --------------------------------------------------
        # Keyword relevance
        # --------------------------------------------------

        overlap = query_words.intersection(
            course_words
        )

        keyword_score = min(
            len(overlap) / max(len(query_words), 1),
            1.0
        )

        # --------------------------------------------------
        # Existing retrieval scores
        # --------------------------------------------------

        semantic_score = float(
            course.get("similarity", 0)
        )

        hybrid_score = float(
            course.get("hybrid_score", 0)
        )

        bm25_score = float(
            course.get("bm25_score", 0)
        )

        bm25_normalized = min(
            bm25_score / 10.0,
            1.0
        )

        # --------------------------------------------------
        # Level score
        # --------------------------------------------------

        level = str(
            course.get("level", "")
        ).lower()

        level_score = 0.0

        if is_beginner:

            if "beginner" in level:
                level_score = 1.0

            elif "intermediate" in level:
                level_score = 0.6

        # --------------------------------------------------
        # Career score
        # --------------------------------------------------

        career_paths = str(
            course.get("career_paths", "")
        ).lower()

        career_score = 0.0

        if wants_ai_engineer:

            if "ai engineer" in career_paths:
                career_score = 1.0

        if wants_ml_engineer:

            if "machine learning engineer" in career_paths:
                career_score = 1.0

        # --------------------------------------------------
        # Known Python skill adjustment
        # --------------------------------------------------

        known_skill_penalty = 0.0

        title = str(
            course.get("title", "")
        ).lower()

        domain = str(
            course.get("domain", "")
        ).lower()

        if known_python:

            # Don't strongly recommend a course whose
            # primary purpose is learning basic Python.
            if "python for everybody" in title:
                known_skill_penalty = 0.20

            elif (
                "programming fundamentals" in domain
                and "python" in course_text
            ):
                known_skill_penalty = 0.10

        # --------------------------------------------------
        # AI/ML relevance
        # --------------------------------------------------

        ai_relevance_score = 0.0

        if (
            "ai / machine learning" in domain
            or "machine learning" in course_text
            or "artificial intelligence" in course_text
            or "deep learning" in course_text
        ):
            ai_relevance_score = 1.0

        # --------------------------------------------------
        # Final score
        # --------------------------------------------------

        final_score = (
            semantic_score * 0.30
            + hybrid_score * 0.15
            + keyword_score * 0.10
            + bm25_normalized * 0.05
            + level_score * 0.10
            + career_score * 0.15
            + ai_relevance_score * 0.15
            - known_skill_penalty
        )

        updated_course = course.copy()

        updated_course["rerank_score"] = round(
            final_score,
            4
        )

        scored_courses.append(
            updated_course
        )

    # --------------------------------------------------
    # Sort
    # --------------------------------------------------

    scored_courses.sort(
        key=lambda x: x["rerank_score"],
        reverse=True
    )

    return scored_courses[:top_k]