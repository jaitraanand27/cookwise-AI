
import uuid
import time

from pathlib import Path
from pypdf import PdfReader

from sentence_transformers import SentenceTransformer

from qdrant_client import QdrantClient, models

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import (
    QDRANT_URL,
    QDRANT_API_KEY
)


# Project folder
BASE_DIR = Path(__file__).parent
DATA_FOLDER = BASE_DIR / "data"

# New collection
COLLECTION_NAME = "cookwise_recipes_local"

# Local embedding model
print("Loading local embedding model...")

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

print("Embedding model loaded!")


# Connect Qdrant
qdrant = QdrantClient(
    url=QDRANT_URL,
    api_key=QDRANT_API_KEY,
    timeout=60
)


# Text splitter
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)


# Read PDF files
def load_recipes():

    all_chunks = []

    pdf_files = list(DATA_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found!")
        return []

    for pdf_file in pdf_files:

        print("\nReading:", pdf_file.name)

        reader = PdfReader(str(pdf_file))

        for page_number, page in enumerate(
            reader.pages, start=1
        ):

            text = page.extract_text()

            if text:

                chunks = splitter.split_text(text)

                for chunk_number, chunk in enumerate(chunks):

                    all_chunks.append({
                        "text": chunk,
                        "source": pdf_file.name,
                        "page": page_number,
                        "chunk": chunk_number
                    })

    return all_chunks


# Generate local embeddings
def generate_embeddings(texts):

    embeddings = embedding_model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return embeddings.tolist()


# Create collection
def create_collection():

    collections = qdrant.get_collections()

    collection_names = [
        collection.name
        for collection in collections.collections
    ]

    if COLLECTION_NAME not in collection_names:

        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=384,
                distance=models.Distance.COSINE
            )
        )

        print("\nLocal Qdrant collection created!")

    else:

        print("\nLocal collection already exists!")


# Store recipes
def store_recipes(chunks):

    create_collection()

    batch_size = 10

    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

        texts = [
            item["text"]
            for item in batch
        ]

        embeddings = generate_embeddings(texts)

        points = []

        for item, vector in zip(batch, embeddings):

            point_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f'{item["source"]}:{item["page"]}:{item["chunk"]}'
                )
            )

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "text": item["text"],
                        "source": item["source"],
                        "page": item["page"],
                        "chunk": item["chunk"]
                    }
                )
            )

        qdrant.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )

        print(
            f"Stored {min(start + batch_size, len(chunks))} "
            f"out of {len(chunks)} chunks"
        )


# Main program
if __name__ == "__main__":

    print("\n===== CookWise AI Ingestion Started =====")

    chunks = load_recipes()

    if chunks:

        print("\nTotal chunks:", len(chunks))

        store_recipes(chunks)

        print("\nAll recipes successfully stored!")

    else:

        print("\nNo recipe text available.")

    print("\n===== Ingestion Completed =====")
