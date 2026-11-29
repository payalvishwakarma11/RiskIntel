
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "rag" / "knowledge_base.txt"
OUTPUT = ROOT / "data" / "knowledge_index.json"


def ingest_documents():

    text = SOURCE.read_text(encoding="utf-8")

    documents = [
        part.strip()
        for part in text.split("DOCUMENT")
        if part.strip()
    ]

    records = []

    for index, document in enumerate(documents, start=1):
        records.append({
            "id": index,
            "content": document
        })

    OUTPUT.parent.mkdir(exist_ok=True)

    with open(OUTPUT, "w", encoding="utf-8") as file:
        json.dump(records, file, indent=4)

    print("Knowledge base indexed successfully!")
    print("Total documents:", len(records))
    print("Saved:", OUTPUT)


if __name__ == "__main__":
    ingest_documents()
