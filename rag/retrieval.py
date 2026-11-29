
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "data" / "knowledge_index.json"


def retrieve_documents(query, top_k=3):

    with open(INDEX, encoding="utf-8") as file:
        documents = json.load(file)

    contents = [doc["content"] for doc in documents]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    matrix = vectorizer.fit_transform(contents)
    query_vector = vectorizer.transform([query])

    scores = cosine_similarity(query_vector, matrix)[0]

    ranked = scores.argsort()[::-1][:top_k]

    results = []

    for index in ranked:
        if scores[index] > 0:
            results.append({
                "document": documents[index]["content"],
                "relevance_score": round(float(scores[index]), 3)
            })

    return results


if __name__ == "__main__":

    query = "payment response field changed checkout regression"

    results = retrieve_documents(query)

    print("\nRAG SEARCH RESULTS")
    print("==========================")

    for item in results:
        print("\nScore:", item["relevance_score"])
        print(item["document"])
