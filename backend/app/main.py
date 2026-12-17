import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from rag_service import (
    GeminiAPIError,
    GeminiServiceUnavailableError,
    retrieve_courses,
    generate_recommendation,
    format_courses
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title="Course Recommendation System",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RecommendationRequest(BaseModel):
    query: str


@app.get("/")
def root():
    return {
        "message": "Course Recommendation API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/recommend")
def recommend(request: RecommendationRequest):

    query = request.query.strip()
    if not query:
        return JSONResponse(
            status_code=400,
            content={
                "query": request.query,
                "recommendation": None,
                "courses": [],
                "error": "Please enter what you want to learn first."
            }
        )

    try:
        # 1. Retrieve relevant courses
        courses = retrieve_courses(
            query,
            limit=5
        )

        # 2. Generate Gemini recommendation using RAG context
        recommendation = generate_recommendation(
            query,
            courses
        )

        # 3. Format courses for frontend
        formatted_courses = format_courses(courses)

        return {
            "query": request.query,
            "recommendation": recommendation,
            "courses": formatted_courses
        }

    except GeminiServiceUnavailableError as e:
        logger.warning("Gemini service unavailable for /recommend: %s", e)
        return JSONResponse(
            status_code=e.status_code,
            content={
                "query": request.query,
                "recommendation": None,
                "courses": [],
                "error": str(e)
            }
        )

    except GeminiAPIError as e:
        logger.error("Gemini API configuration/request error: %s", e)
        return JSONResponse(
            status_code=e.status_code,
            content={
                "query": request.query,
                "recommendation": None,
                "courses": [],
                "error": str(e)
            }
        )

    except Exception as e:
        logger.exception("Unexpected error in /recommend: %s", e)
        return JSONResponse(
            status_code=500,
            content={
                "query": request.query,
                "recommendation": None,
                "courses": [],
                "error": "Something went wrong while generating course recommendations. Please try again."
            }
        )