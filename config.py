import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL_NAME = "claude-opus-4-6"
MAX_TOKENS = 16000
SUPPORTED_EXTENSIONS = {".csv", ".json", ".xlsx", ".xls", ".db", ".sqlite"}
MAX_PREVIEW_ROWS = 20
MAX_SQL_RESULT_ROWS = 100
