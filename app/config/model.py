
from langchain_deepseek import ChatDeepSeek
import os

from dotenv import load_dotenv

load_dotenv(override=True)

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL")

MODEL_NAME = "deepseek-chat"

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

llm = ChatDeepSeek(
    model=MODEL_NAME,
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
    temperature=0,
)
