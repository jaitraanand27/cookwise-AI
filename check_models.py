from config import *
from google import genai

client = genai.Client(
    api_key=GEMINI_API_KEY
)

models = client.models.list()

print("\nAvailable Gemini Models:\n")

for model in models:

    if "generateContent" in (model.supported_actions or []):
        print(model.name)