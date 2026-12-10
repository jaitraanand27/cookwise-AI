
from google import genai
from qdrant_client import QdrantClient
from config import *

print("CookWise AI connection test started!")

# Test Gemini connection
try:
    client = genai.Client(api_key=GEMINI_API_KEY)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Say Hello from CookWise AI"
    )

    print("\nGemini connected successfully!")
    print(response.text)

except Exception as e:
    print("\nGemini connection failed!")
    print(e)


# Test Qdrant connection
try:
    qdrant = QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY,
        timeout=60,
        prefer_grpc=False
    )

    result = qdrant.get_collections()

    print("\nQdrant connected successfully!")
    print("Collections:", result.collections)

except Exception as e:
    print("\nQdrant connection failed!")
    print("Error:", e)
