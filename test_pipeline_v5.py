from src.pipeline import LeadGenPipeline
import os
from dotenv import load_dotenv

load_dotenv(override=True)

def test_new_engine():
    pipeline = LeadGenPipeline(api_key=os.environ.get("GEMINI_API_KEY"))
    print("Testing pipeline with custom Google X-Ray Search...")
    leads_processed, valid_leads = pipeline.run("3 SaaS Founders in London", progress_callback=lambda msg, step=None: print(msg))
    print(f"Test Complete! Extracted {len(valid_leads)} super-leads.")

if __name__ == "__main__":
    test_new_engine()
