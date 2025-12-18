from dotenv import load_dotenv

load_dotenv()
from typing import Set

import streamlit as st

from backend.core import run_ingestion, run_llm, run_llm2
from consts import DEFAULT_BASE_URL, DEFAULT_MAX_RESOURCES

st.set_page_config(
    page_title="Your App Title",
    page_icon="🧊",
    layout="wide",
    initial_sidebar_state="expanded",
)
from io import BytesIO

import requests
# Add these imports
from PIL import Image


def create_sources_string(source_urls: Set[str]) -> str:
    if not source_urls:
        return ""

    header = "sources:\n"
    sorted_urls = sorted(source_urls)

    lines = [f"{i}. {url}" for i, url in enumerate(sorted_urls, start=1)]
    return header + "\n".join(lines) + "\n"


# Add this function to get a profile picture
def get_profile_picture(email):
    # This uses Gravatar to get a profile picture based on email
    # You can replace this with a different service or use a default image
    gravatar_url = f"https://www.gravatar.com/avatar/{hash(email)}?d=identicon&s=200"
    response = requests.get(gravatar_url)
    img = Image.open(BytesIO(response.content))
    return img


# Custom CSS for dark theme and modern look
st.markdown(
    """
<style>
    .stApp {
        background-color: #1E1E1E;
        color: #FFFFFF;
    }
    .stTextInput > div > div > input {
        background-color: #2D2D2D;
        color: #FFFFFF;
    }
    .stButton > button {
        background-color: #4CAF50;
        color: #FFFFFF;
    }
    .stSidebar {
        background-color: #252526;
    }
    .stMessage {
        background-color: #2D2D2D;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Set page config at the very beginning


# Sidebar user information
with st.sidebar:
    st.title("User Profile")

    # You can replace these with actual user data
    user_name = "John Doe"
    user_email = "john.doe@example.com"

    profile_pic = get_profile_picture(user_email)
    st.image(profile_pic, width=150)
    st.write(f"**Name:** {user_name}")
    st.write(f"**Email:** {user_email}")

    st.divider()
    st.subheader("Ingestion")

    base_url = st.text_input("Documentation base URL", value=DEFAULT_BASE_URL)
    max_resources = st.number_input(
        "Max resources to crawl",
        min_value=1,
        value=DEFAULT_MAX_RESOURCES,
        step=1,
    )

    if st.button("Ingest documentation", use_container_width=True):
        with st.spinner("Ingesting documentation..."):
            try:
                summary = run_ingestion(
                    base_url=base_url,
                    max_resources=int(max_resources),
                )

                st.success(
                    "Ingestion complete. "
                    f"Documents: {summary.get('documents_crawled', 0)} | "
                    f"Chunks: {summary.get('chunks_created', 0)}"
                )
                if "batches_total" in summary:
                    st.caption(
                        f"Batches: {summary.get('batches_succeeded', 0)}/{summary.get('batches_total', 0)}"
                    )
            except (ValueError, RuntimeError) as e:
                st.error(str(e))

st.header("LangChain🦜🔗 Udemy Course- Helper Bot")

# Initialize session state
if "chat_answers_history" not in st.session_state:
    st.session_state["chat_answers_history"] = []
    st.session_state["user_prompt_history"] = []
    st.session_state["chat_history"] = []

prompt_to_send = None

# Keep input + submit aligned by placing them in the same form row.
with st.form("chat_input_form", clear_on_submit=False):
    col1, col2 = st.columns([6, 1], vertical_alignment="bottom")

    with col1:
        prompt = st.text_input(
            "Prompt",
            placeholder="Enter your message here...",
            label_visibility="collapsed",
        )

    with col2:
        submitted = st.form_submit_button("Submit", use_container_width=True)

    if submitted:
        prompt_to_send = prompt or "Hello"  # Default message if input is empty

if prompt_to_send:
    with st.spinner("Generating response..."):
        generated_response = run_llm2(
            query=prompt_to_send, chat_history=st.session_state["chat_history"]
        )

        sources = set(doc.metadata["source"] for doc in generated_response["context"])
        formatted_response = (
            f"{generated_response['answer']} \n\n {create_sources_string(sources)}"
        )

        st.session_state["user_prompt_history"].append(prompt_to_send)
        st.session_state["chat_answers_history"].append(formatted_response)
        st.session_state["chat_history"].append(("human", prompt_to_send))
        st.session_state["chat_history"].append(("ai", generated_response["answer"]))

# Display chat history
if st.session_state["chat_answers_history"]:
    for generated_response, user_query in zip(
        st.session_state["chat_answers_history"],
        st.session_state["user_prompt_history"],
    ):
        st.chat_message("user").write(user_query)
        st.chat_message("assistant").write(generated_response)


# Add a footer
st.markdown("---")
st.markdown("Powered by LangChain and Streamlit")
