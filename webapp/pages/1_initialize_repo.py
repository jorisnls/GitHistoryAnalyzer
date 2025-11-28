import os
from pathlib import Path
from src.parse_git_log import parse_git_log_with_diff
from src.nlp import summarize_commit_info
import json
from dotenv import load_dotenv
from src.utils import get_git_log_with_diff
import streamlit as st

load_dotenv()

st.set_page_config(page_title="Initialize a repository", page_icon="!")

st.title("Initialize a repository")
st.write("""Create a knowledge base for the new repository.

Warning: uses OpenAI API. 
""")

DEFAULT_REPO_NAME = "ChefTreffHackFIChallenge"
APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR / "data"
BASE_REPOS_DIR = Path(__file__).resolve().parents[3]

path_to_repo = st.text_input("Type the repository name", placeholder=DEFAULT_REPO_NAME, value=DEFAULT_REPO_NAME)
path_input = Path(path_to_repo).expanduser()
if path_input.is_absolute():
    repo_full_path = path_input
else:
    repo_full_path = (BASE_REPOS_DIR / path_input).resolve()
repo_name = repo_full_path.name

process_git_history = st.button("Process git history")
if process_git_history:
    if not repo_full_path.exists():
        st.error(f"Repository path not found: {repo_full_path}")
        st.stop()
    gitlog_out = get_git_log_with_diff(str(repo_full_path))

# Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)

# Write the raw output
    git_log_path = DATA_DIR / f"{repo_name}_git.log"
    with open(git_log_path, 'w') as f:
        f.write(gitlog_out)

# Parse and create a json database
    with st.status("Processing repository...", expanded=True) as status:
        # Do some work
        st.markdown("**Extracting commit history from the repository...**")
        commit_data = parse_git_log_with_diff(gitlog_out)
        st.markdown(f"**Summarizing the commit history with AI...**")
        # More work
        commit_data = summarize_commit_info(commit_data, str(DATA_DIR / f"{repo_name}_commit_DB.json"))
        # Final step
        status.update(label="Processing complete!", state="complete")


# Summarize the differences and commit messages - LLM REQUESTS HERE!

    ### BACKUP
    commit_db_path = DATA_DIR / f"{repo_name}_commit_DB.json"
    with open(commit_db_path, 'w') as f:
        json.dump(commit_data, f, indent=2)
    #st.info("Git history for the repository has been processed.")
    st.markdown(f"**The database is saved as** `{commit_db_path}`")

# CREATE HIGHER-LEVEL SUMMARY

## Embeddings
#make_embeddings = st.button("Create embeddings?")

#if make_embeddings:




