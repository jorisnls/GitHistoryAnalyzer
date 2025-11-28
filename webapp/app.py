import os
import json
from pathlib import Path
import streamlit as st
from openai import OpenAI
from src.utils import load_commit_data, format_commit_data, format_git_time

from src.sanity_checks import define_processing_mode

# Set page configuration
st.set_page_config(page_title="Git Repo AI Assistant", layout="wide")

APP_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = APP_DIR / "prompts"
DATA_DIR = APP_DIR / "data"

# --- CONFIGURATION ---
API_KEY = st.secrets.get("OPENAI_API_KEY", os.getenv("OPENAI_API_KEY"))
if not API_KEY:
    st.error("OpenAI API key not found. Please set OPENAI_API_KEY in Streamlit secrets or environment.")
    st.stop()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
client = OpenAI(api_key=API_KEY)

# --- STREAMLIT UI SETUP ---
st.title("📘 Git Repository Chatbot")
st.markdown("Ask about what happened in your repo: what, who, and when.")

# Sidebar
st.sidebar.title("💬 AI Git Assistant")

# Home page chat functionality
repo_name = st.sidebar.text_input("Repository name", value="ChefTreffHackFIChallenge")
json_path = DATA_DIR / f"{repo_name}_commit_DB.json"

# Load commit data (cached)
try:
    commit_data = load_commit_data(str(json_path))
except FileNotFoundError:
    st.error(f"File not found: {json_path}")
    st.write(f"Current working directory: {os.getcwd()}")
    st.stop()

data_processing_mode = define_processing_mode(commit_data)
if data_processing_mode == 'Summary':
    st.warning("Running AI in data-saving mode: No deep dive into the code changes.")
    for commit in commit_data:
        for file in commit['files_changed']:
            if 'diff' in file:
                del file['diff']
if data_processing_mode == 'Full':
    st.success("Git history is within limits, running AI in with full data.")
if data_processing_mode == 'Prefilter':
    for commit in commit_data:
        for file in commit['files_changed']:
            if 'diff' in file:
                del file['diff']
    st.warning("Running AI in extreme data-saving mode: No deep dives into the code. (this may impact accuracy! Prefilter the data manually if possible)")
    st.info("Restricting data to 2000 latest commits")
    commit_data = commit_data[:2000]

#######
def build_context_blob(commits, mode):
    if mode == 'Full':
        try:
            return json.dumps(commits)
        except (TypeError, ValueError):
            return str(commits)
    try:
        return f"{format_commit_data(commits)}\n\n"
    except Exception:
        fallback = format_commit_data(commits)[:1000000]
        return f"Commit history is too large, here are only the latest commits.\n {fallback}\n\n"

prompt_path = PROMPTS_DIR / 'read_git_summaries_init_llm'
if not prompt_path.exists():
    st.error(f"Prompt file not found: {prompt_path}")
    st.stop()

with open(prompt_path, 'r') as f:
    init_prompt = f.read()

context_blob = build_context_blob(commit_data, data_processing_mode)
base_messages = [
    {"role": "system", "content": init_prompt},
    {"role": "user", "content": context_blob}
]

with st.form(key="question_form", clear_on_submit=True):
    question = st.text_input("Ask a question", placeholder="e.g., What changed recently?")
    submit_button = st.form_submit_button("Ask", use_container_width=True)

    # You can hide the submit button if you want to rely solely on Enter key
    # To hide it, use CSS:
    st.markdown("""<style>.stButton button {display: none;}</style>""", unsafe_allow_html=True) # Consider to fix

# Then replace your if statement with this:
if submit_button and question:
    with st.spinner("Thinking..."):
        prompt = (
            f"User question: {question}\n"
            f"Only answer based on the commit summaries and metadata. Use commonly known language understandable by non-technical stakeholders."
        )
        messages = base_messages + [{"role": "user", "content": prompt}]
        try:
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                temperature=0.2,
            )
            answer = response.choices[0].message.content
        except Exception as e:
            st.error(f"OpenAI request failed: {e}")
            answer = None

    if answer:
        st.success("AI Response")
        st.write(answer)
else:
    st.info("Ask me anything about this Git repository")