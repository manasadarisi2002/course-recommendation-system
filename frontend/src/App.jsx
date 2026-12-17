import { useState } from "react";
import "./App.css";

function App() {
  const [query, setQuery] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const getRecommendations = async () => {
    if (!query.trim()) {
      setError("Tell us what you want to learn first.");
      return;
    }

    setLoading(true);
    setError("");
    setData(null);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/recommend",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            query: query,
          }),
        }
      );

      let result = null;
      try {
        result = await response.json();
      } catch {
        result = null;
      }

      if (!response.ok) {
        const message =
          result?.error ||
          result?.detail ||
          (response.status === 503
            ? "The AI recommendation service is temporarily experiencing high demand. Please try again in a few moments."
            : "Failed to get recommendations. Please try again.");
        setError(message);
        return;
      }

      if (!result || result.error) {
        setError(
          result?.error ||
            "Unable to generate course recommendations right now. Please try again."
        );
        return;
      }

      if (!Array.isArray(result.courses) || result.courses.length === 0) {
        setError(
          "No matching courses were found for your query. Please try rephrasing your skills and goal."
        );
        return;
      }

      setData(result);
    } catch (err) {
      console.error(err);

      setError(
        "Could not connect to the recommendation service. Make sure FastAPI is running."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleExample = (text) => {
    setQuery(text);
    setError("");
  };

  const recommendationSummary =
    typeof data?.recommendation === "string"
      ? data.recommendation
      : data?.recommendation?.summary || "";

  const learningPath = Array.isArray(data?.recommendation?.learning_path)
    ? data.recommendation.learning_path
    : [];

  return (
    <div className="app">

      {/* NAVBAR */}

      <nav className="navbar">

        <div className="brand">
          <div className="brand-icon">
            ✦
          </div>

          <div>
            <div className="brand-name">
              PathAI
            </div>

            <div className="brand-subtitle">
              AI Course Advisor
            </div>
          </div>
        </div>

        <div className="nav-status">
          <span className="status-dot"></span>
          AI Recommendation Engine
        </div>

      </nav>


      {/* HERO */}

      {!data && !loading && (

        <section className="hero">

          <div className="hero-badge">
            <span>✦</span>
            Personalized AI Learning
          </div>

          <h1>
            Build your path to
            <span> AI mastery.</span>
          </h1>

          <p className="hero-description">
            Tell us your current skills and career goal.
            Our AI analyzes your profile and creates a
            personalized learning path from the most
            relevant courses.
          </p>


          {/* SEARCH CARD */}

          <div className="search-card">

            <div className="input-label">
              What do you want to achieve?
            </div>

            <textarea
              value={query}
              onChange={(e) =>
                setQuery(e.target.value)
              }
              placeholder="Example: I'm a beginner with basic Python and want to become an AI Engineer..."
              rows={4}
            />

            <div className="search-bottom">

              <div className="hint">
                ✨ Be specific about your skills and goal
              </div>

              <button
                onClick={getRecommendations}
                disabled={loading}
              >
                {loading ? (
                  <>
                    <span className="spinner"></span>
                    Analyzing...
                  </>
                ) : (
                  <>
                    Get My Learning Path
                    <span className="arrow">→</span>
                  </>
                )}
              </button>

            </div>

          </div>


          {/* EXAMPLES */}

          <div className="examples">

            <span className="examples-label">
              Try an example
            </span>

            <button
              onClick={() =>
                handleExample(
                  "I am a beginner and want to become an AI engineer. I know basic Python."
                )
              }
            >
              AI Engineer
            </button>

            <button
              onClick={() =>
                handleExample(
                  "I know Python and want to become a Machine Learning Engineer."
                )
              }
            >
              ML Engineer
            </button>

            <button
              onClick={() =>
                handleExample(
                  "I want to learn Generative AI and build RAG applications."
                )
              }
            >
              Generative AI
            </button>

          </div>

        </section>

      )}


      {/* ERROR */}

      {error && (
        <div className="error-message">
          <span>⚠</span>
          {error}
        </div>
      )}


      {/* LOADING */}

      {loading && (

        <section className="loading-screen">

          <div className="loading-orbit">
            ✦
          </div>

          <h2>
            Building your learning path
          </h2>

          <p>
            Searching courses, analyzing relevance,
            and creating your personalized roadmap...
          </p>

          <div className="loading-steps">

            <div className="loading-step active">
              <span>✓</span>
              Understanding your goal
            </div>

            <div className="loading-step active">
              <span>✓</span>
              Searching relevant courses
            </div>

            <div className="loading-step">
              <span>✦</span>
              Creating your learning path
            </div>

          </div>

        </section>

      )}


      {/* RESULTS */}

      {data && !loading && (

        <main className="results-page">

          {/* RESULTS HEADER */}

          <div className="results-header">

            <div>

              <div className="results-badge">
                ✦ Personalized Recommendation
              </div>

              <h1>
                Your AI learning path
              </h1>

              <p>
                Based on:
                <strong> "{data.query}"</strong>
              </p>

            </div>

            <button
              className="new-search"
              onClick={() => {
                setData(null);
                setQuery("");
                setError("");
              }}
            >
              ← New Search
            </button>

          </div>


          {/* AI SUMMARY */}

          {recommendationSummary && (
            <section className="ai-summary">

              <div className="summary-icon">
                ✦
              </div>

              <div>

                <div className="summary-label">
                  AI RECOMMENDATION
                </div>

                <p>
                  {recommendationSummary}
                </p>

              </div>

            </section>
          )}


          {/* LEARNING PATH */}

          {learningPath.length > 0 && (
            <section className="path-section">

              <div className="section-heading">

                <div>
                  <span className="section-number">
                    01
                  </span>

                  <div>
                    <h2>
                      Your Learning Path
                    </h2>

                    <p>
                      Follow this sequence to build your skills progressively.
                    </p>
                  </div>
                </div>

              </div>


              <div className="timeline">

                {learningPath.map(
                  (course, index) => (

                    <div
                      className="timeline-item"
                      key={`${course.course_id || "course"}-${index}`}
                    >

                      <div className="timeline-line">

                        <div className="timeline-number">
                          {String(
                            course.rank ?? index + 1
                          ).padStart(2, "0")}
                        </div>

                        {index !==
                          learningPath.length - 1 && (
                          <div className="timeline-connector"></div>
                        )}

                      </div>


                      <div className="path-course">

                        <div className="path-course-top">

                          <span className="step-label">
                            STEP {course.rank ?? index + 1}
                          </span>

                          <span className="course-id">
                            {course.course_id}
                          </span>

                        </div>

                        <h3>
                          {course.course_name}
                        </h3>

                        <p>
                          {course.reason}
                        </p>

                      </div>

                    </div>

                  )
                )}

              </div>

            </section>
          )}


          {/* COURSE LIBRARY */}

          <section className="library-section">

            <div className="section-heading">

              <div>
                <span className="section-number">
                  02
                </span>

                <div>
                  <h2>
                    Recommended Courses
                  </h2>

                  <p>
                    Courses retrieved and ranked by our AI recommendation engine.
                  </p>
                </div>
              </div>

              <div className="course-count">
                {data.courses?.length || 0} courses
              </div>

            </div>


            <div className="course-grid">

              {data.courses?.map(
                (course, index) => (

                  <article
                    className="course-card"
                    key={course.id}
                  >

                    <div className="card-top">

                      <div className="course-number">
                        {String(
                          index + 1
                        ).padStart(2, "0")}
                      </div>

                      <span className="level-badge">
                        {course.level}
                      </span>

                    </div>


                    <h3>
                      {course.title}
                    </h3>

                    <div className="provider">
                      {course.provider}
                    </div>


                    <p className="description">
                      {course.description}
                    </p>


                    <div className="metadata">

                      <div>
                        <span>DOMAIN</span>
                        <strong>
                          {course.domain}
                        </strong>
                      </div>

                      <div>
                        <span>DURATION</span>
                        <strong>
                          {course.duration}
                        </strong>
                      </div>

                    </div>


                    <div className="detail">

                      <span>
                        SKILLS
                      </span>

                      <p>
                        {course.skills}
                      </p>

                    </div>


                    <div className="detail">

                      <span>
                        CAREER PATHS
                      </span>

                      <p>
                        {course.career_paths}
                      </p>

                    </div>


                    {course.prerequisites && (

                      <div className="detail">

                        <span>
                          PREREQUISITES
                        </span>

                        <p>
                          {course.prerequisites}
                        </p>

                      </div>

                    )}


                    <div className="card-footer">

                      <div className="score">

                        <span>
                          AI RELEVANCE
                        </span>

                        <strong>
                          {Math.round(
                            course.rerank_score * 100
                          )}%
                        </strong>

                      </div>

                      <a
                        href={course.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Explore Course
                        <span>→</span>
                      </a>

                    </div>

                  </article>

                )
              )}

            </div>

          </section>


          {/* FOOTER */}

          <footer className="results-footer">

            <div>
              <strong>PathAI</strong>
              <span>
                AI-powered course recommendations
              </span>
            </div>

            <span>
              Powered by Semantic Search · BM25 · Hybrid RAG · Gemini
            </span>

          </footer>

        </main>

      )}

    </div>
  );
}

export default App;