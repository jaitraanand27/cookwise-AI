
import os
from dotenv import load_dotenv

# Load API keys from .env file
load_dotenv()

# Gemini API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Qdrant connection details
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# Gemini models
GEMINI_MODEL = os.getenv("GEMINI_MODEL")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")

# Qdrant collection name
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

print("CookWise AI configuration loaded!")
