from src.pipeline import LeadGenPipeline
import os
from dotenv import load_dotenv

load_dotenv(override=True)

def test_new_engine():
    pipeline = LeadGenPipeline(api_key=os.getenv("GEMINI_API_KEY"))
    print("Testing pipeline with 100 SaaS Founders in New York...")
    leads_processed, valid_leads = pipeline.run("100 SaaS Founders in New York", progress_callback=lambda msg, step=None: print(msg))
    print(f"Test Complete! Extracted {len(valid_leads)} super-leads.")

if __name__ == "__main__":
    test_new_engine()
