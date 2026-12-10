import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "data" / "knowledge_index.json"


def retrieve_documents(query, top_k=3, min_score=0.025):
    if not INDEX.exists():
        return []

    with open(INDEX, encoding="utf-8") as file:
        documents = json.load(file)

    if not documents or not query.strip():
        return []

    contents = [doc.get("content", "") for doc in documents]
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True
    )

    try:
        matrix = vectorizer.fit_transform(contents)
        query_vector = vectorizer.transform([query])
    except ValueError:
        return []

    scores = cosine_similarity(query_vector, matrix)[0]
    ranked = scores.argsort()[::-1]
    results = []

    for index in ranked:
        score = float(scores[index])
        if score < min_score or len(results) >= top_k:
            continue
        doc = documents[index]
        results.append({
            "document": doc.get("content", ""),
            "source": doc.get("source", "general"),
            "path": doc.get("path"),
            "relevance_score": round(score, 3)
        })

    return results


if __name__ == "__main__":
    query = "changed source file API regression tests dependencies"
    for item in retrieve_documents(query):
        print("\nScore:", item["relevance_score"], "| Source:", item["source"])
        print(item["document"])
