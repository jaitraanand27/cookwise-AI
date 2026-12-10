
from config import *
from qdrant_client import QdrantClient

qdrant = QdrantClient(
    url=QDRANT_URL,
    api_key=QDRANT_API_KEY
)

collections = qdrant.get_collections()

print("\nAvailable Qdrant Collections:")

for collection in collections.collections:
    print(collection.name)

print("\nConfigured collection:", COLLECTION_NAME)
