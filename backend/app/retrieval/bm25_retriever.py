import re
from rank_bm25 import BM25Okapi


class BM25Retriever:

    def __init__(self, courses):
        self.courses = courses

        documents = [
            self._create_document(course)
            for course in courses
        ]

        tokenized_documents = [
            self._tokenize(document)
            for document in documents
        ]

        self.bm25 = BM25Okapi(tokenized_documents)

    def _tokenize(self, text):
       return re.findall(
        r"[a-zA-Z0-9+#.-]+",
        text.lower()
    )

    def _create_document(self, course):

        return " ".join([
            str(course.get("title", "")),
            str(course.get("provider", "")),
            str(course.get("domain", "")),
            str(course.get("level", "")),
            str(course.get("skills", "")),
            str(course.get("career_paths", "")),
            str(course.get("prerequisites", "")),
            str(course.get("description", ""))
        ])

    def search(self, query, top_k=10):

        tokenized_query = self._tokenize(query)

        scores = self.bm25.get_scores(tokenized_query)

        ranked_indices = scores.argsort()[::-1][:top_k]

        results = []

        for index in ranked_indices:

            course = self.courses[index].copy()

            course["bm25_score"] = float(scores[index])

            results.append(course)

        return results