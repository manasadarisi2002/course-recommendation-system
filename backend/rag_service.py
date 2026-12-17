import os
import json
import logging
import re
import time

import httpx
import psycopg2

from dotenv import load_dotenv

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from app.retrieval.bm25_retriever import (
    BM25Retriever
)

from app.retrieval.hybrid_search import (
    hybrid_search
)

from app.retrieval.reranker import (
    rerank_courses
)

from app.retrieval.context_builder import (
    build_context
)


# --------------------------------------------------
# Load Environment Variables
# --------------------------------------------------

load_dotenv()


DATABASE_URL = os.getenv(
    "DATABASE_URL"
)

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY"
)

logger = logging.getLogger(__name__)


class GeminiServiceUnavailableError(Exception):
    """Raised when Gemini API is temporarily unavailable after retries."""

    def __init__(self, message, status_code=503):
        super().__init__(message)
        self.status_code = status_code


class GeminiAPIError(Exception):
    """Raised for non-retryable Gemini API configuration or request errors."""

    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code


# --------------------------------------------------
# Gemini Client & Retry Configuration
# --------------------------------------------------

MAX_RETRY_ATTEMPTS = 3
RETRY_DELAYS = (1.0, 2.0)
REQUEST_TIMEOUT_MS = 12000

TRANSIENT_HTTP_CODES = {408, 429, 500, 502, 503, 504}
TRANSIENT_STATUSES = {
    "UNAVAILABLE",
    "DEADLINE_EXCEEDED",
    "RESOURCE_EXHAUSTED",
    "INTERNAL",
}


def _create_gemini_client():
    if not GEMINI_API_KEY:
        return None

    # Disable the SDK's internal retry loop so our explicit retry policy
    # controls attempt count, delays, and fallback behavior.
    return genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=genai_types.HttpOptions(
            timeout=REQUEST_TIMEOUT_MS,
            retry_options=genai_types.HttpRetryOptions(attempts=1),
        ),
    )


client = _create_gemini_client()


EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "models/gemini-embedding-2"
)

LLM_MODEL = os.getenv(
    "GEMINI_LLM_MODEL",
    "models/gemini-3.6-flash"
)

FALLBACK_LLM_MODELS = [
    "models/gemini-3.7-flash",
    "models/gemini-flash-lite-latest",
]


def _get_client():
    if client is None:
        raise GeminiAPIError(
            "Gemini API key is not configured. Please check GEMINI_API_KEY in backend/.env.",
            status_code=500,
        )
    return client


def _is_transient_gemini_error(exc):
    if isinstance(exc, genai_errors.ServerError):
        return True

    if isinstance(exc, genai_errors.APIError):
        status = (exc.status or "").upper()
        return exc.code in TRANSIENT_HTTP_CODES or status in TRANSIENT_STATUSES

    return isinstance(
        exc,
        (
            httpx.TimeoutException,
            httpx.ConnectError,
            httpx.TransportError,
            TimeoutError,
            ConnectionError,
        ),
    )


def _call_with_retry(operation_name, func):
    """Execute a Gemini API call with limited retries and backoff for transient errors."""
    last_error = None

    for attempt in range(1, MAX_RETRY_ATTEMPTS + 1):
        try:
            return func()
        except Exception as exc:
            last_error = exc

            if not _is_transient_gemini_error(exc):
                if isinstance(exc, genai_errors.ClientError) and exc.code in (401, 403):
                    raise GeminiAPIError(
                        "Gemini API authentication failed. Please verify GEMINI_API_KEY in backend/.env.",
                        status_code=502,
                    ) from exc
                raise

            logger.warning(
                "%s failed on attempt %d/%d: %s",
                operation_name,
                attempt,
                MAX_RETRY_ATTEMPTS,
                exc,
            )

            if attempt < MAX_RETRY_ATTEMPTS:
                delay = RETRY_DELAYS[min(attempt - 1, len(RETRY_DELAYS) - 1)]
                time.sleep(delay)

    raise GeminiServiceUnavailableError(
        "The AI recommendation service is temporarily experiencing high demand. Please try again in a few moments.",
        status_code=503,
    ) from last_error


# --------------------------------------------------
# Gemini Embedding
# --------------------------------------------------

def generate_embedding(text):

    gemini_client = _get_client()

    response = _call_with_retry(
        f"Gemini embed_content ({EMBEDDING_MODEL})",
        lambda: gemini_client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text
        ),
    )

    return response.embeddings[0].values


# --------------------------------------------------
# Convert PostgreSQL Row to Dictionary
# --------------------------------------------------

def row_to_course(row):

    (
        course_id,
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
        similarity
    ) = row

    return {

        "id": course_id,

        "title": title,

        "provider": provider,

        "domain": domain,

        "level": level,

        "duration": duration,

        "skills": skills,

        "career_paths": career_paths,

        "prerequisites": prerequisites,

        "description": description,

        "url": url,

        "similarity": float(
            similarity
        )
    }


# --------------------------------------------------
# Load All Courses for BM25
# --------------------------------------------------

def load_all_courses():

    connection = psycopg2.connect(
        DATABASE_URL
    )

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

        (
            course_id,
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
        ) = row

        courses.append({

            "id": course_id,

            "title": title,

            "provider": provider,

            "domain": domain,

            "level": level,

            "duration": duration,

            "skills": skills,

            "career_paths": career_paths,

            "prerequisites": prerequisites,

            "description": description,

            "url": url
        })

    return courses


# --------------------------------------------------
# Initialize BM25
# --------------------------------------------------

ALL_COURSES = load_all_courses()

bm25_retriever = BM25Retriever(
    ALL_COURSES
)


# --------------------------------------------------
# Semantic Search
# --------------------------------------------------

def semantic_search(
    query,
    limit=10
):

    # Generate query embedding
    query_embedding = generate_embedding(
        query
    )

    connection = psycopg2.connect(
        DATABASE_URL
    )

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

            1 - (
                embedding <=> %s::vector
            ) AS similarity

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

    rows = cursor.fetchall()

    cursor.close()

    connection.close()

    return [
        row_to_course(row)
        for row in rows
    ]


# --------------------------------------------------
# Complete Retrieval Pipeline
# --------------------------------------------------

def retrieve_courses(
    query,
    limit=5
):

    # --------------------------------------------------
    # Step 1: Semantic Search
    # --------------------------------------------------

    semantic_results = semantic_search(
        query,
        limit=10
    )


    # --------------------------------------------------
    # Step 2: BM25 Search
    # --------------------------------------------------

    bm25_results = bm25_retriever.search(
        query,
        top_k=10
    )


    # --------------------------------------------------
    # Step 3: Hybrid Search
    # --------------------------------------------------

    hybrid_results = hybrid_search(
        semantic_results,
        bm25_results,
        top_k=10
    )


    # --------------------------------------------------
    # Step 4: Reranking
    # --------------------------------------------------

    reranked_results = rerank_courses(
        query,
        hybrid_results,
        top_k=limit
    )


    return reranked_results


# --------------------------------------------------
# Gemini Recommendation
# --------------------------------------------------

def generate_recommendation(
    query,
    courses
):

    # --------------------------------------------------
    # Build RAG Context
    # --------------------------------------------------

    context = build_context(
        courses
    )


    # --------------------------------------------------
    # Gemini Prompt
    # --------------------------------------------------

    prompt = f"""
You are an AI course recommendation assistant.

USER QUERY:
{query}


RETRIEVED COURSE CONTEXT:
{context}


TASK:

Recommend the most suitable courses for the user based
ONLY on the retrieved course context.


IMPORTANT RULES:

1. Use ONLY courses present in the retrieved context.

2. Do NOT invent courses.

3. Do NOT invent course IDs.

4. Do NOT invent course details.

5. Consider the user's current skills.

6. Consider the user's career goal.

7. Consider course level and prerequisites.

8. Create a logical learning path.

9. The course_id MUST exactly match the course ID
   provided in the retrieved context.

10. Return valid JSON only.

11. Do not use Markdown.

12. Do not add text before or after the JSON.

13. If the user already knows a skill, do not unnecessarily
    prioritize beginner courses teaching that same skill.

14. Prefer a logical progression from foundational courses
    to advanced courses.

15. Recommend only the courses that are genuinely relevant
    to the user's goal.


RETURN EXACTLY THIS JSON STRUCTURE:

{{
    "summary": "Short explanation of the recommended learning path.",

    "learning_path": [
        {{
            "rank": 1,
            "course_id": "COURSE_ID",
            "course_name": "COURSE_NAME",
            "reason": "Why this course is suitable for the user."
        }}
    ]
}}


The learning_path should contain the most relevant courses
from the retrieved context, ordered from the best starting
point to later steps in the learning path.
"""


    # --------------------------------------------------
    # Gemini Generation (with retries and fallback)
    # --------------------------------------------------

    gemini_client = _get_client()
    generation_config = genai_types.GenerateContentConfig(
        response_mime_type="application/json"
    )

    response = None
    last_unavailable_error = None

    try:
        response = _call_with_retry(
            f"Gemini generate_content ({LLM_MODEL})",
            lambda: gemini_client.models.generate_content(
                model=LLM_MODEL,
                contents=prompt,
                config=generation_config,
            ),
        )
    except GeminiServiceUnavailableError as exc:
        last_unavailable_error = exc
        fallback_models = [
            model_name
            for model_name in FALLBACK_LLM_MODELS
            if model_name != LLM_MODEL
        ]
        for fallback_model in fallback_models:
            try:
                logger.info(
                    "Falling back to Gemini model %s after %s was unavailable.",
                    fallback_model,
                    LLM_MODEL,
                )
                response = gemini_client.models.generate_content(
                    model=fallback_model,
                    contents=prompt,
                    config=generation_config,
                )
                break
            except Exception as fallback_exc:
                logger.warning(
                    "Fallback model %s failed: %s",
                    fallback_model,
                    fallback_exc,
                )
                if _is_transient_gemini_error(fallback_exc):
                    last_unavailable_error = GeminiServiceUnavailableError(
                        "The AI recommendation service is temporarily experiencing high demand. Please try again in a few moments.",
                        status_code=503,
                    )

    if response is None:
        raise last_unavailable_error


    # --------------------------------------------------
    # Clean & Parse Gemini Response
    # --------------------------------------------------

    response_text = _extract_response_text(response)

    return _parse_recommendation_response(
        response_text,
        courses
    )


def _extract_response_text(response):
    """Safely extract text content from a Gemini generate_content response."""
    text = getattr(response, "text", None)
    if text and text.strip():
        return text.strip()

    candidates = getattr(response, "candidates", None) or []
    parts_text = []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            part_text = getattr(part, "text", None)
            if part_text:
                parts_text.append(part_text)

    combined = "\n".join(parts_text).strip()
    if not combined:
        raise GeminiServiceUnavailableError(
            "The AI recommendation service returned an empty response. Please try again.",
            status_code=503,
        )
    return combined


def _strip_markdown_fences(text):
    """Remove surrounding markdown code fences if Gemini includes them."""
    cleaned = text.strip()
    fence_match = re.match(
        r"^```(?:json)?\s*\r?\n?(.*?)\r?\n?```$",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def _parse_recommendation_response(response_text, courses):
    """Parse and normalize Gemini JSON output for frontend consumption."""
    cleaned = _strip_markdown_fences(response_text)
    parsed = None

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start_idx = cleaned.find("{")
        end_idx = cleaned.rfind("}")
        if start_idx != -1 and end_idx > start_idx:
            try:
                parsed = json.loads(cleaned[start_idx : end_idx + 1])
            except json.JSONDecodeError:
                parsed = None

    if not isinstance(parsed, dict):
        return {
            "summary": cleaned,
            "learning_path": []
        }

    course_lookup = {
        str(course.get("id", "")).strip().lower(): course
        for course in courses
        if course.get("id") is not None
    }

    summary = parsed.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        summary = "Here is your recommended learning path based on the retrieved courses."

    raw_path = parsed.get("learning_path")
    normalized_path = []

    if isinstance(raw_path, list):
        for index, step in enumerate(raw_path, start=1):
            if not isinstance(step, dict):
                continue

            raw_id = str(step.get("course_id", "")).strip()
            matched_course = course_lookup.get(raw_id.lower())

            course_id = (
                str(matched_course.get("id"))
                if matched_course is not None
                else raw_id
            )
            course_name = step.get("course_name")
            if not isinstance(course_name, str) or not course_name.strip():
                course_name = (
                    str(matched_course.get("title", ""))
                    if matched_course is not None
                    else "Recommended Course"
                )

            reason = step.get("reason")
            if not isinstance(reason, str):
                reason = ""

            raw_rank = step.get("rank", index)
            try:
                rank = int(raw_rank)
            except (TypeError, ValueError):
                rank = index

            normalized_path.append({
                "rank": rank,
                "course_id": course_id,
                "course_name": course_name.strip(),
                "reason": reason.strip(),
            })

    return {
        "summary": summary.strip(),
        "learning_path": normalized_path,
    }


# --------------------------------------------------
# Format Courses for React
# --------------------------------------------------

def format_courses(courses):

    formatted_courses = []

    for course in courses:

        formatted_courses.append({

            "id": course.get(
                "id"
            ),

            "title": course.get(
                "title"
            ),

            "provider": course.get(
                "provider"
            ),

            "domain": course.get(
                "domain"
            ),

            "level": course.get(
                "level"
            ),

            "duration": course.get(
                "duration"
            ),

            "skills": course.get(
                "skills"
            ),

            "career_paths": course.get(
                "career_paths"
            ),

            "prerequisites": course.get(
                "prerequisites"
            ),

            "description": course.get(
                "description"
            ),

            "url": course.get(
                "url"
            ),

            "similarity": round(
                float(
                    course.get(
                        "similarity",
                        0
                    )
                ),
                4
            ),

            "bm25_score": round(
                float(
                    course.get(
                        "bm25_score",
                        0
                    )
                ),
                4
            ),

            "hybrid_score": round(
                float(
                    course.get(
                        "hybrid_score",
                        0
                    )
                ),
                6
            ),

            "rerank_score": round(
                float(
                    course.get(
                        "rerank_score",
                        0
                    )
                ),
                4
            )
        })

    return formatted_courses