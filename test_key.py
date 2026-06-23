import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
key = os.getenv("GEMINI_API_KEY")

genai.configure(api_key=key)

try:
    for m in genai.list_models():
        print(m.name)
except Exception as e:
    print("ERROR:", e)
