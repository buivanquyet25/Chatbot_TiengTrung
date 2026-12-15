# src/config.py
import os
import warnings
from dotenv import load_dotenv

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv()  # fallback

# Đã sửa thành "giao_trinh.txt" cho khớp với file bạn tạo
RAW_DATA_PATH = os.path.join(BASE_DIR, "data", "raw", "giao_trinh.txt")
VECTOR_DB_PATH = os.path.join(BASE_DIR, "data", "vector_db")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
