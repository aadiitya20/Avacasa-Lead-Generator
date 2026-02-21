import os
import traceback
from google import genai
from pydantic import BaseModel

class MySchema(BaseModel):
    name: str

os.environ["GEMINI_API_KEY"] = "fake_key_123"
client = genai.Client()

try:
    response = client.models.generate_content(
        model='gemini-1.5-pro',
        contents='test',
        config={
            'response_mime_type': 'application/json',
            'response_schema': MySchema.model_json_schema(),
            'temperature': 0.1
        }
    )
except Exception as e:
    traceback.print_exc()
