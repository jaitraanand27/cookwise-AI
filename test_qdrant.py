
from config import *
from qdrant_client import QdrantClient

try:

    qdrant = QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY,
        timeout=60
    )

    print("\nConnecting to Qdrant...")

    collections = qdrant.get_collections()

    print("\nQdrant connected successfully!")

    for collection in collections.collections:
        print("Collection:", collection.name)

except Exception as e:

    print("\nQdrant connection failed!")
    print("Error:", e)
