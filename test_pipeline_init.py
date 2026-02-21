import os
import sys
from dotenv import load_dotenv

load_dotenv()
if not os.getenv("GEMINI_API_KEY"):
    os.environ["GEMINI_API_KEY"] = "fake_key_for_import_test"

try:
    from src.pipeline import LeadGenPipeline
    print("Pipeline imported successfully!")
    pipeline = LeadGenPipeline()
    print("Pipeline initialized successfully!")
    
    # We can't easily mock the whole run, but let's check for basic errors:
    print("All backend modules loaded OK.")
except Exception as e:
    import traceback
    traceback.print_exc()
