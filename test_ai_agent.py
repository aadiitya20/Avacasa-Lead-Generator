import os
from src.ai_agent import AIAgent
from dotenv import load_dotenv

load_dotenv()

try:
    print("Testing AIAgent initialization...")
    agent = AIAgent()
    
    print("Testing parse_user_intent...")
    payload = agent.parse_user_intent("5 SaaS founders in London")
    print(f"Payload: {payload}")
    
    print("Testing generate_sheet_name...")
    name = agent.generate_sheet_name("5 SaaS founders in London")
    print(f"Sheet Name: {name}")
    
    print("All good!")
except Exception as e:
    import traceback
    traceback.print_exc()
