
import streamlit as st
import streamlit.components.v1 as components
import json
import os

from rag import (
    get_recipe_answer,
    get_recipe_suggestions,
    get_recipes_by_category,
    transcribe_audio,
    get_recipes_by_diet,
    get_recipes_by_time
)

st.set_page_config(
    page_title="CookWise AI",
    page_icon="🍳",
    layout="wide"
)

FAVOURITES_FILE = "favorites.json"
HISTORY_FILE = "recipe_history.json"


# LOAD FAVOURITES
def load_favourites():

    if os.path.exists(FAVOURITES_FILE):

        try:
            with open(FAVOURITES_FILE, "r") as file:
                return json.load(file)

        except (json.JSONDecodeError, OSError):
            return []

    return []


# SAVE FAVOURITES
def save_favourites(favourites):

    with open(FAVOURITES_FILE, "w") as file:
        json.dump(favourites, file, indent=4)


# ADD ONE RECIPE TO FAVOURITES
def add_favourite(title, content):

    favourites = load_favourites()

    new_recipe = {
        "title": title,
        "content": content
    }

    # Check duplicate recipes
    for recipe in favourites:

        if (
            recipe.get("title") == title
            and recipe.get("content") == content
        ):
            return False

    favourites.append(new_recipe)

    save_favourites(favourites)

    return True


# REMOVE ONE RECIPE FROM FAVOURITES
def remove_favourite(index):

    favourites = load_favourites()

    if 0 <= index < len(favourites):

        favourites.pop(index)

        save_favourites(favourites)


# LOAD HISTORY
def load_history():

    if os.path.exists(HISTORY_FILE):

        try:
            with open(HISTORY_FILE, "r") as file:
                return json.load(file)

        except (json.JSONDecodeError, OSError):
            return []

    return []


# SAVE HISTORY
def save_history(history):

    with open(HISTORY_FILE, "w") as file:
        json.dump(history, file, indent=4)


# ADD TO HISTORY
def add_to_history(title, content):

    history = load_history()

    history.append({
        "title": title,
        "content": content
    })

    save_history(history)


# CONVERT RESULTS INTO INDIVIDUAL ITEMS
def get_recipe_items(title, result):

    if isinstance(result, list):

        items = []

        for i, recipe in enumerate(result):

            if isinstance(recipe, dict):

                recipe_title = recipe.get(
                    "title",
                    "Recipe " + str(i + 1)
                )

                recipe_content = recipe.get(
                    "content",
                    str(recipe)
                )

            else:

                recipe_title = "Recipe " + str(i + 1)
                recipe_content = str(recipe)

            items.append({
                "title": recipe_title,
                "content": recipe_content
            })

        return items

    if isinstance(result, dict):

        return [{
            "title": result.get("title", title),
            "content": result.get("content", str(result))
        }]

    return [{
        "title": title,
        "content": str(result)
    }]


# SPEAK ANSWER
def speak_answer(answer):

    answer_json = json.dumps(str(answer)).replace(
        "</", "<\\/"
    )

    html_code = f"""
    <html>
    <body>

        <button onclick="speak()">🔊 Speak Answer</button>
        <button onclick="stop()">⏹ Stop</button>

        <script>

            const answer = {answer_json};

            function speak() {{

                window.speechSynthesis.cancel();

                let speech = new SpeechSynthesisUtterance(answer);

                speech.lang = "en-IN";
                speech.rate = 1;

                window.speechSynthesis.speak(speech);

            }}

            function stop() {{

                window.speechSynthesis.cancel();

            }}

        </script>

    </body>
    </html>
    """

    components.html(html_code, height=60)


# DISPLAY RESULTS WITH INDIVIDUAL FAVOURITE BUTTONS
def display_recipe_results(title, result, key_prefix):

    recipes = get_recipe_items(title, result)

    for i, recipe in enumerate(recipes):

        st.markdown("### 🍽️ " + recipe["title"])

        st.markdown(recipe["content"])

        if st.button(
            "❤️ Add to Favourites",
            key=key_prefix + "_save_" + str(i)
        ):

            saved = add_favourite(
                recipe["title"],
                recipe["content"]
            )

            if saved:
                st.success("Recipe added to Favourites!")

            else:
                st.info("This recipe is already in Favourites.")

        st.divider()


# MAIN APPLICATION
st.title("🍳 CookWise AI")

st.write("Your AI Recipe Assistant")

st.divider()


# SESSION STATE
if "last_result" not in st.session_state:
    st.session_state.last_result = ""

if "last_title" not in st.session_state:
    st.session_state.last_title = ""


# CREATE TABS
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([

    "Ask Recipe",
    "Find Recipes",
    "Recipe Categories",
    "Favourites",
    "History",
    "Dietary Filters",
    "Cooking Time"

])


# TAB 1: ASK RECIPE
with tab1:

    st.subheader("🍽️ Ask Anything About Recipes")

    question = st.text_input(
        "Type your recipe question:"
    )

    audio = st.audio_input(
        "🎤 Or record your question"
    )

    if st.button("Get Answer", key="get_answer"):

        try:

            if audio is not None:

                with st.spinner("Converting your voice to text..."):

                    question = transcribe_audio(
                        audio.getvalue()
                    )

                st.write("Recognized question:", question)

            if question:

                with st.spinner("CookWise AI is preparing your answer..."):

                    answer = get_recipe_answer(question)

                st.session_state.last_result = answer
                st.session_state.last_title = question

                add_to_history(question, answer)

            else:

                st.warning("Please type or record a question.")

        except Exception as e:

            st.error("Error: " + str(e))


# TAB 2: FIND RECIPES
with tab2:

    st.subheader("🥗 Find Recipes Using Ingredients")

    ingredients = st.text_area(
        "Enter the ingredients you have:",
        placeholder="Rice, tomato, onion, egg"
    )

    if st.button("Find Recipes", key="find_recipes"):

        if ingredients:

            try:

                with st.spinner("Finding recipes..."):

                    suggestions = get_recipe_suggestions(
                        ingredients
                    )

                title = "Recipes using " + ingredients

                st.session_state.last_result = suggestions
                st.session_state.last_title = title

                add_to_history(title, suggestions)

            except Exception as e:

                st.error("Error: " + str(e))

        else:

            st.warning("Please enter ingredients.")


# TAB 3: RECIPE CATEGORIES

# TAB 3: RECIPE CATEGORIES

with tab3:

    st.subheader("🍛 Explore Recipe Categories")

    category = st.selectbox(
        "Choose a recipe category:",
        [
            "South Indian",
            "North Indian",
            "Chinese",
            "Italian",
            "Desserts",
            "Breakfast",
            "Snacks",
            "Healthy Food"
        ]
    )

    if st.button("Explore Recipes"):

        try:

            with st.spinner("Finding recipes..."):

                recipes = get_recipes_by_category(category)

            title = category + " Recipes"

            st.session_state.last_result = recipes
            st.session_state.last_title = title

            add_to_history(title, recipes)

        except Exception as e:

            st.error("Error: " + str(e))



# TAB 4: FAVOURITES
with tab4:

    st.subheader("❤️ Your Favourite Recipes")

    favourites = load_favourites()

    if favourites:

        st.write(
            "You have saved",
            len(favourites),
            "favourite recipes."
        )

        for i, recipe in enumerate(favourites):

            st.markdown(
                "### ❤️ " + recipe.get("title", "Recipe")
            )

            st.write(recipe.get("content", ""))

            if st.button(
                "🗑️ Remove Favourite",
                key="remove_favourite_" + str(i)
            ):

                remove_favourite(i)

                st.success("Recipe removed from Favourites!")

                st.rerun()

            st.divider()

    else:

        st.info("No favourite recipes saved yet.")

        st.write(
            "Go to Ask Recipe or Find Recipes "
            "and click Add to Favourites."
        )


# TAB 5: HISTORY
with tab5:

    st.subheader("📚 Your Recipe History")

    history = load_history()

    if history:

        for recipe in reversed(history):

            st.markdown(
                "### " + recipe["title"]
            )

            st.write(recipe["content"])

            st.divider()

        if st.button("Clear History"):

            save_history([])

            st.success("History cleared!")

            st.rerun()

    else:

        st.info("No recipe history available yet.")


# LATEST RECIPE RESULT
if st.session_state.last_result:

    st.divider()

    st.subheader("🍽️ Latest Recipe Result")

    display_recipe_results(
        st.session_state.last_title,
        st.session_state.last_result,
        "latest"
    )

    # VOICE OUTPUT
    if isinstance(st.session_state.last_result, list):

        voice_text = "\n".join(
            str(item) for item in st.session_state.last_result
        )

    else:

        voice_text = str(st.session_state.last_result)

    speak_answer(voice_text)


# TAB 6: DIETARY FILTERS
with tab6:

    st.subheader("🥗 Find Recipes Based on Your Diet")

    diet = st.selectbox(
        "Choose your dietary preference:",
        [
            "Vegetarian",
            "Non-Vegetarian",
            "Vegan",
            "Gluten-Free",
            "Dairy-Free",
            "Eggetarian"
        ]
    )

    if st.button("Find Suitable Recipes"):

        try:

            with st.spinner("Finding suitable recipes..."):

                recipes = get_recipes_by_diet(diet)

            title = diet + " Recipes"

            st.session_state.last_result = recipes
            st.session_state.last_title = title

            add_to_history(title, recipes)

        except Exception as e:

            st.error("Error: " + str(e))


# TAB 7: COOKING TIME FILTER
with tab7:

    st.subheader("⏱️ Find Recipes by Cooking Time")

    cooking_time = st.selectbox(
        "Choose your cooking time:",
        [
            "Under 15 minutes",
            "15-30 minutes",
            "30-60 minutes",
            "More than 60 minutes"
        ]
    )

    if st.button("Find Recipes by Time"):

        try:

            with st.spinner("Finding recipes..."):

                recipes = get_recipes_by_time(cooking_time)

            title = cooking_time + " Recipes"

            st.session_state.last_result = recipes
            st.session_state.last_title = title

            add_to_history(title, recipes)

        except Exception as e:

            st.error("Error: " + str(e))
