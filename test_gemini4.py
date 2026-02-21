import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    # Try fetching from what the app injected
    print("Warning: GEMINI_API_KEY not found in env")

try:
    print("Initializing client...")
    client = genai.Client(api_key=api_key)
    print("Making request...")
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents='say hello',
        config={
            'temperature': 0.1
        }
    )
    print(f"Success! {response.text}")
except Exception as e:
    import traceback
    traceback.print_exc()
