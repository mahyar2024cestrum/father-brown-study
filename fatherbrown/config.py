"""Central configuration for the Father Brown's Study chat client.

Everything that depends on the environment (paths, model names, API client)
lives here so the rest of the package stays free of setup code.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# --- Paths -----------------------------------------------------------------
PKG_DIR = Path(__file__).resolve().parent
ROOT_DIR = PKG_DIR.parent              # repository root
DATA_DIR = PKG_DIR / "data"
CHROMA_DIR = DATA_DIR / "chroma"       # ChromaDB persistent store (committed)
CORPUS_TXT = DATA_DIR / "father_brown.txt"
STORIES_CSV = DATA_DIR / "stories.csv"

# --- Environment -----------------------------------------------------------
# Load from the repository root so the app works from any working directory.
load_dotenv(ROOT_DIR / ".env")

CHAT_MODEL = os.getenv("MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
COLLECTION_NAME = "father_brown"


# Source text used to build the corpus (Project Gutenberg #223).
GUTENBERG_URL = "https://www.gutenberg.org/cache/epub/223/pg223.txt"
BOOK_TITLE = "The Wisdom of Father Brown"
BOOK_AUTHOR = "G. K. Chesterton"


def get_client() -> OpenAI:
    """Return an OpenAI client configured from OPENAI_API_KEY."""
    return OpenAI()
