import os
import random
import streamlit as st
from groq import Groq, GroqError

# ---------------------------------------------------------------------------
# Page Configuration & Pastel Theme Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="StoryCraft AI – Your Imagination, Our Stories",
    page_icon="✨",
    layout="centered",
)

PASTEL_CSS = """
<style>
    /* Soft pastel background across purple, pink, and light blue */
    .stApp {
        background: linear-gradient(135deg, #f3e8ff 0%, #fce7f3 50%, #e0f2fe 100%);
        color: #2d1b4e;
    }

    /* Hero banner card */
    .hero-card {
        background: rgba(255, 255, 255, 0.78);
        backdrop-filter: blur(8px);
        border: 2px solid #e9d5ff;
        border-radius: 20px;
        padding: 1.75rem 1.5rem;
        text-align: center;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(168, 85, 247, 0.12);
    }

    .hero-title {
        font-size: 2rem;
        font-weight: 800;
        color: #4c1d95;
        margin: 0 0 0.4rem 0;
    }

    .hero-subtitle {
        font-size: 1.08rem;
        color: #831843;
        margin: 0;
    }

    /* Story output card */
    .story-card {
        background: rgba(255, 255, 255, 0.88);
        border-left: 6px solid #c084fc;
        border-top: 1px solid #fbcfe8;
        border-right: 1px solid #bae6fd;
        border-bottom: 1px solid #fbcfe8;
        border-radius: 18px;
        padding: 1.5rem 1.75rem;
        margin-top: 1rem;
        margin-bottom: 1rem;
        box-shadow: 0 6px 20px rgba(56, 189, 248, 0.14);
    }

    .story-heading {
        color: #581c87;
        font-size: 1.5rem;
        font-weight: 700;
        margin-top: 0;
        margin-bottom: 0.75rem;
    }

    .story-body {
        color: #1e1b4b;
        font-size: 1.03rem;
        line-height: 1.75;
        white-space: pre-line;
    }

    /* Primary action buttons */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #a855f7 0%, #ec4899 55%, #38bdf8 100%);
        color: #ffffff;
        font-weight: 700;
        border: none;
        border-radius: 12px;
        padding: 0.6rem 1.2rem;
    }

    div.stButton > button[kind="primary"]:hover {
        filter: brightness(1.05);
    }
</style>
"""
st.markdown(PASTEL_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Constants & Helper Functions
# ---------------------------------------------------------------------------
GENRES = [
    "Fantasy",
    "Adventure",
    "Mystery",
    "Romance",
    "Comedy",
    "Horror",
    "Science Fiction",
    "Moral Story",
]

LENGTH_GUIDANCE = {
    "Short Story": "Write a concise story of around 250–350 words.",
    "Medium Story": "Write a well-paced story of around 550–750 words.",
    "Long Story": "Write a rich, detailed story of around 950–1,200 words.",
}

AGE_GUIDANCE = {
    "Children": "Use warm, simple, playful language with gentle themes and a clear, uplifting tone suitable for young kids.",
    "Teenagers": "Use engaging, relatable pacing, vivid imagery, and themes that resonate with teens while keeping content age-appropriate.",
    "Adults": "Use nuanced character depth, rich atmosphere, and mature storytelling appropriate for adult readers.",
}

FREE_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
]


def get_groq_api_key() -> str | None:
    """Retrieve GROQ_API_KEY safely from Streamlit secrets or environment variables."""
    try:
        if "GROQ_API_KEY" in st.secrets and st.secrets["GROQ_API_KEY"]:
            return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:
        # st.secrets raises if no secrets.toml exists locally; fall back to env var
        pass

    env_key = os.getenv("GROQ_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()

    return None


def parse_title_and_body(raw_text: str, fallback_title: str) -> tuple[str, str]:
    """Extract a leading '# Title' line if present, otherwise use a fallback title."""
    lines = [line.strip() for line in raw_text.strip().splitlines() if line.strip()]
    if not lines:
        return fallback_title, ""

    first_line = lines[0]
    if first_line.startswith("#"):
        title = first_line.lstrip("#").strip() or fallback_title
        body = "\n\n".join(lines[1:]).strip()
        return title, body

    return fallback_title, "\n\n".join(lines).strip()


def generate_story(
    api_key: str,
    model_name: str,
    story_idea: str,
    genre: str,
    characters: str,
    length: str,
    age_group: str,
    regenerate: bool = False,
) -> tuple[str, str]:
    """Call Groq Chat Completions API and return (story_title, story_body)."""
    client = Groq(api_key=api_key)

    variation_note = ""
    if regenerate:
        variation_seed = random.randint(1000, 9999)
        variation_note = (
            f"\n- Create a fresh, distinct plot twist, setting detail, and opening "
            f"compared to previous drafts (variation #{variation_seed})."
        )

    system_prompt = (
        "You are StoryCraft AI, a creative and imaginative storyteller. "
        "Always start your response with a single title line formatted as '# <Catchy Story Title>', "
        "followed by a blank line and the story itself. Do not add extra commentary before or after."
    )

    user_prompt = (
        f"Write a {genre} story based on this idea: {story_idea}\n"
        f"Main characters: {characters}\n"
        f"Target audience: {age_group}. {AGE_GUIDANCE[age_group]}\n"
        f"Length requirement: {LENGTH_GUIDANCE[length]}"
        f"{variation_note}"
    )

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.9 if regenerate else 0.78,
    )

    content = response.choices[0].message.content or ""
    fallback = f"The {genre} Tale of {characters.split(',')[0].strip()}"
    return parse_title_and_body(content, fallback)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
if "story_title" not in st.session_state:
    st.session_state.story_title = ""
if "story_body" not in st.session_state:
    st.session_state.story_body = ""
if "last_params" not in st.session_state:
    st.session_state.last_params = None

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-card">
        <div class="hero-title">✨ StoryCraft AI – Your Imagination, Our Stories ✨</div>
        <p class="hero-subtitle">Turn your ideas into magical stories with AI.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar settings for model selection & setup help
with st.sidebar:
    st.header("⚙️ Story Settings")
    selected_model = st.selectbox(
        "Groq Free-Tier Model",
        options=FREE_MODELS,
        index=0,
        help="Active Groq models available on the free tier.",
    )
    st.divider()
    st.caption(
        "🔒 **API Key Setup:** Add `GROQ_API_KEY` to `.streamlit/secrets.toml` "
        "(for local runs or Streamlit Community Cloud) or set it as an environment variable."
    )

# ---------------------------------------------------------------------------
# Input Form
# ---------------------------------------------------------------------------
with st.container(border=True):
    st.subheader("🎨 Craft Your Story Idea")

    story_idea = st.text_area(
        "1. Story Idea / Topic",
        placeholder="Example: A shy clockmaker discovers a pocket watch that pauses time for ten seconds...",
        height=95,
    )

    col1, col2 = st.columns(2)
    with col1:
        genre = st.selectbox("2. Genre", options=GENRES)
    with col2:
        characters = st.text_input(
            "3. Character Names",
            placeholder="Example: Maya, Barnaby, Captain Pip",
        )

    col3, col4 = st.columns(2)
    with col3:
        length = st.radio(
            "4. Story Length",
            options=["Short Story", "Medium Story", "Long Story"],
            horizontal=True,
        )
    with col4:
        age_group = st.selectbox(
            "5. Age Group",
            options=["Children", "Teenagers", "Adults"],
        )

    generate_clicked = st.button(
        "🪄 Generate My Story",
        type="primary",
        use_container_width=True,
    )


def run_generation(is_regenerate: bool = False) -> None:
    """Validate inputs and API key, then call Groq with error handling."""
    idea_to_use = story_idea.strip()
    chars_to_use = characters.strip()
    genre_to_use = genre
    length_to_use = length
    age_to_use = age_group

    # If regenerating and user hasn't typed new inputs, reuse last parameters
    if is_regenerate and not idea_to_use and st.session_state.last_params:
        params = st.session_state.last_params
        idea_to_use = params["story_idea"]
        chars_to_use = params["characters"]
        genre_to_use = params["genre"]
        length_to_use = params["length"]
        age_to_use = params["age_group"]

    if not idea_to_use:
        st.warning("💡 Please enter a **Story Idea** before generating your story.")
        return

    if not chars_to_use:
        chars_to_use = "Alex and Sam"

    api_key = get_groq_api_key()
    if not api_key:
        st.error(
            "🔑 **Groq API Key not found.** Set `GROQ_API_KEY` in `.streamlit/secrets.toml` "
            "or as an environment variable (`export GROQ_API_KEY='gsk_...'`)."
        )
        return

    spinner_msg = "🔄 Crafting a fresh version of your story..." if is_regenerate else "✨ Weaving your story with Groq AI..."
    try:
        with st.spinner(spinner_msg):
            title, body = generate_story(
                api_key=api_key,
                model_name=selected_model,
                story_idea=idea_to_use,
                genre=genre_to_use,
                characters=chars_to_use,
                length=length_to_use,
                age_group=age_to_use,
                regenerate=is_regenerate,
            )

        if not body:
            st.error("⚠️ The model returned an empty story. Please try again.")
            return

        st.session_state.story_title = title
        st.session_state.story_body = body
        st.session_state.last_params = {
            "story_idea": idea_to_use,
            "genre": genre_to_use,
            "characters": chars_to_use,
            "length": length_to_use,
            "age_group": age_to_use,
        }
    except GroqError as exc:
        st.error(f"🚫 **Groq API Error:** {exc}")
    except Exception as exc:
        st.error(f"⚠️ **Unexpected Error:** {exc}")


if generate_clicked:
    run_generation(is_regenerate=False)

# ---------------------------------------------------------------------------
# Story Display, Regenerate & Copy Controls
# ---------------------------------------------------------------------------
if st.session_state.story_body:
    st.markdown(
        f"""
        <div class="story-card">
            <h2 class="story-heading">📖 {st.session_state.story_title}</h2>
            <div class="story-body">{st.session_state.story_body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("🔄 Regenerate Story", use_container_width=True):
            run_generation(is_regenerate=True)
    with btn_col2:
        full_story_text = f"{st.session_state.story_title}\n\n{st.session_state.story_body}"
        st.download_button(
            label="💾 Download Story (.txt)",
            data=full_story_text,
            file_name="storycraft_story.txt",
            mime="text/plain",
            use_container_width=True,
        )

    with st.expander("📋 Copy Story Text"):
        st.caption("Use the copy icon in the top-right corner of the box below to copy the full story:")
        st.code(full_story_text, language=None)