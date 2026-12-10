
import json
import time

from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from config import (
    GEMINI_API_KEY,
    QDRANT_URL,
    QDRANT_API_KEY,
    GEMINI_MODEL
)


# ==========================================
# 1. CONNECT GEMINI
# ==========================================

client = genai.Client(
    api_key=GEMINI_API_KEY
)


# ==========================================
# 2. LOAD LOCAL EMBEDDING MODEL
# ==========================================

print("Loading local embedding model...")

embedding_model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

print("Local embedding model loaded!")


# ==========================================
# 3. CONNECT QDRANT
# ==========================================

qdrant = QdrantClient(
    url=QDRANT_URL,
    api_key=QDRANT_API_KEY,
    timeout=60
)

COLLECTION_NAME = "cookwise_recipes_local"


# ==========================================
# 4. CREATE EMBEDDING
# ==========================================

def create_embedding(text):

    embedding = embedding_model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()


# ==========================================
# 5. RETRIEVE RECIPES FROM QDRANT
# ==========================================

def retrieve_recipes(question):

    question_vector = create_embedding(question)

    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=question_vector,
        limit=8,
        with_payload=True
    )

    recipe_context = ""

    for point in results.points:

        payload = point.payload or {}

        recipe_text = payload.get("text", "")
        source = payload.get("source", "")
        page = payload.get("page", "")

        recipe_context += f"""
Source: {source}
Page: {page}

Recipe Information:
{recipe_text}

-------------------------
"""

    return recipe_context


# ==========================================
# 6. GEMINI CONNECTION WITH LIMITED RETRIES
# ==========================================

def generate_response(prompt, json_mode=False):

    for attempt in range(3):

        try:

            if json_mode:

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )

            else:

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt
                )

            if not response.text:

                raise Exception("Gemini returned an empty response.")

            return response.text.strip()

        except Exception as e:

            error_message = str(e)
            error_upper = error_message.upper()

            print("\nGEMINI ERROR:")
            print(error_message)

            # API QUOTA ERROR
            if (
                "429" in error_upper
                or "RESOURCE_EXHAUSTED" in error_upper
            ):

                raise Exception(
                    "Gemini API quota exceeded. "
                    "Check your Google AI Studio usage and model limits. "
                    + error_message
                )

            # SERVER OVERLOAD ERROR
            elif (
                "503" in error_upper
                or "UNAVAILABLE" in error_upper
            ):

                if attempt < 2:

                    wait_time = 15 * (attempt + 1)

                    print(
                        f"Gemini server is busy. "
                        f"Retry {attempt + 1}/3 "
                        f"in {wait_time} seconds..."
                    )

                    time.sleep(wait_time)

                else:

                    raise Exception(
                        "Gemini server is unavailable after 3 attempts. "
                        "Please try again later."
                    )

            else:

                raise Exception(
                    "Gemini request failed: " + error_message
                )


# ==========================================
# 7. DETAILED RECIPE INSTRUCTIONS
# ==========================================

def get_detailed_recipe_instructions():

    return """
For every recipe, provide complete details.

RECIPE DETAILS:

1. Recipe Name
2. Servings
3. Preparation Time
4. Cooking Time
5. Total Time

INGREDIENTS:

- List every ingredient separately.
- Include exact quantities.
- Mention spices, oil and salt.
- Use cups, grams, tablespoons and teaspoons.

PREPARATION:

- Explain washing vegetables.
- Explain peeling and cutting.
- Explain soaking where necessary.
- Explain ingredient preparation.

COOKING INSTRUCTIONS:

- Give 8 to 12 numbered steps wherever appropriate.
- Explain each step separately.
- Mention when to add each ingredient.
- Mention flame level.
- Include approximate cooking duration.
- Explain how to check whether food is cooked.
- Do not combine multiple steps into one paragraph.

COOKING TIPS:

- Give at least 3 useful tips.

SOURCE:

- Mention the actual PDF name and page only when supported.
- Otherwise mention General Cooking Knowledge.
- Never invent PDF source information.

IMPORTANT:

- Use simple English.
- Make instructions beginner-friendly.
- Do not skip important ingredients.
- Give realistic cooking times.
- Never provide incomplete recipes.
"""


# ==========================================
# 8. PARSE RECIPE JSON
# ==========================================

def parse_recipe_response(answer):

    answer = answer.strip()

    answer = answer.replace("```json", "")
    answer = answer.replace("```", "")

    answer = answer.strip()

    try:

        recipes = json.loads(answer)

        if not isinstance(recipes, list):
            raise ValueError("Expected a recipe list.")

        if not recipes:
            raise ValueError("No recipes returned.")

        valid_recipes = []

        for recipe in recipes:

            if not isinstance(recipe, dict):
                continue

            title = recipe.get("title", "Recipe")
            content = recipe.get("content", "")

            if content:

                valid_recipes.append({
                    "title": str(title),
                    "content": str(content)
                })

        if not valid_recipes:
            raise ValueError("No valid recipes found.")

        return valid_recipes

    except (json.JSONDecodeError, ValueError):

        print("Recipe JSON conversion failed!")
        print(answer)

        return [{
            "title": "Recipe Suggestions",
            "content": answer
        }]


# ==========================================
# 9. GENERATE RECIPE LIST
# ==========================================

def generate_recipe_list(prompt):

    answer = generate_response(
        prompt,
        json_mode=True
    )

    return parse_recipe_response(answer)


# ==========================================
# 10. GET ONE COMPLETE RECIPE
# ==========================================

def get_recipe_answer(question):

    context = retrieve_recipes(question)

    prompt = f"""
You are CookWise AI, a professional recipe assistant.

USER QUESTION:
{question}

UPLOADED PDF INFORMATION:
{context if context else "No relevant recipe information found in PDFs."}

Understand exactly which recipe the user wants.

Use relevant PDF information when available.

If the requested recipe is not available in PDFs,
use general cooking knowledge.

Never mix unrelated recipes.

Never invent PDF source names or page numbers.

{get_detailed_recipe_instructions()}

RETURN THE RECIPE IN THIS FORMAT:

# 🍽️ Recipe Name

**Servings:**

**Preparation Time:**

**Cooking Time:**

**Total Time:**

## 🥕 Ingredients

- Ingredient - Quantity

## 🔪 Preparation

Explain all preparation clearly.

## 👩‍🍳 Cooking Instructions

1. First step.
2. Second step.
3. Third step.

Continue with all necessary steps.

## 💡 Cooking Tips

- Tip 1
- Tip 2
- Tip 3

## 📚 Source

Mention actual PDF source if supported.
Otherwise mention General Cooking Knowledge.

FORMATTING RULES:

- Keep every heading separate.
- Use bullet points for ingredients.
- Use numbered cooking steps.
- Leave blank lines between sections.
- Do not combine everything into one paragraph.
- Provide a complete recipe.
"""

    return generate_response(prompt)


# ==========================================
# 11. FIND RECIPES USING INGREDIENTS
# ==========================================

def get_recipe_suggestions(ingredients):

    context = retrieve_recipes(ingredients)

    prompt = f"""
You are CookWise AI.

AVAILABLE INGREDIENTS:
{ingredients}

RELEVANT PDF INFORMATION:
{context if context else "No matching PDF information found."}

Suggest exactly 3 different recipes.

{get_detailed_recipe_instructions()}

Return ONLY valid JSON.

[
    {{
        "title": "Recipe Name",
        "content": "Complete recipe in Markdown format."
    }}
]

Return exactly 3 separate recipes.
Do not use Markdown code fences.
"""

    return generate_recipe_list(prompt)


# ==========================================
# 12. RECIPES BY CATEGORY
# ==========================================

def get_recipes_by_category(category):

    context = retrieve_recipes(category)

    prompt = f"""
You are CookWise AI.

SELECTED CATEGORY:
{category}

RELEVANT PDF INFORMATION:
{context if context else "No matching PDF information found."}

Suggest exactly 5 different recipes from this category.

{get_detailed_recipe_instructions()}

Return ONLY valid JSON.

[
    {{
        "title": "Recipe Name",
        "content": "Complete recipe in Markdown format."
    }}
]

Return exactly 5 separate recipes.
Do not combine recipes.
Do not use Markdown code fences.
"""

    return generate_recipe_list(prompt)


# ==========================================
# 13. VOICE TRANSCRIPTION
# ==========================================

def transcribe_audio(audio_bytes):

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[
            types.Part.from_bytes(
                data=audio_bytes,
                mime_type="audio/wav"
            ),
            "Convert the spoken audio into text. Return only the words spoken."
        ]
    )

    return response.text.strip()


# ==========================================
# 14. GET RECIPE NAME
# ==========================================

def get_recipe_name(answer):

    prompt = f"""
Find the main recipe name from this answer.

Answer:
{answer}

Return only the recipe name.
"""

    response = generate_response(prompt)

    return response.strip()


# ==========================================
# 15. RECIPES BY DIET
# ==========================================

def get_recipes_by_diet(diet):

    context = retrieve_recipes(diet)

    prompt = f"""
You are CookWise AI.

SELECTED DIET:
{diet}

RELEVANT PDF INFORMATION:
{context if context else "No matching PDF information found."}

Suggest exactly 5 different recipes suitable for this diet.

DIETARY RULES:

Vegetarian:
No meat or fish.

Non-Vegetarian:
Include suitable meat, fish or poultry.

Vegan:
No meat, eggs, dairy or animal products.

Gluten-Free:
Avoid wheat, barley and rye.

Dairy-Free:
Avoid milk, cheese, butter and dairy products.

Eggetarian:
Eggs are allowed. No meat or fish.

{get_detailed_recipe_instructions()}

Return ONLY valid JSON.

[
    {{
        "title": "Recipe Name",
        "content": "Complete recipe in Markdown format."
    }}
]

Return exactly 5 separate recipes.
Do not use Markdown code fences.
"""

    return generate_recipe_list(prompt)


# ==========================================
# 16. RECIPES BY COOKING TIME
# ==========================================

def get_recipes_by_time(cooking_time):

    context = retrieve_recipes(cooking_time)

    prompt = f"""
You are CookWise AI.

SELECTED COOKING TIME:
{cooking_time}

RELEVANT PDF INFORMATION:
{context if context else "No matching PDF information found."}

Suggest exactly 5 different recipes.

{get_detailed_recipe_instructions()}

IMPORTANT:

- Follow the selected time range.
- Mention preparation time separately.
- Mention cooking time separately.
- Mention total time.
- Use realistic cooking times.
- Total time must fit the selected range.

Return ONLY valid JSON.

[
    {{
        "title": "Recipe Name",
        "content": "Complete recipe in Markdown format."
    }}
]

Return exactly 5 separate recipes.
Do not use Markdown code fences.
"""

    return generate_recipe_list(prompt)


# ==========================================
# MODULE COMPLETED
# ==========================================

print("CookWise AI RAG module loaded successfully!")
