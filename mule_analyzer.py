import os
import json
from google import genai
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google.genai import types

# Load Environment Variables
load_dotenv()

# Check for API Key
if not os.getenv("GOOGLE_API_KEY"):
    raise ValueError("❌ ERROR: GOOGLE_API_KEY not found in .env")

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# --- 3. Assessment Report Generator ---
class AssessmentReport(BaseModel):
    api_name: str
    complexity_score: int = Field(description="Score 1-10 based on number of endpoints and logic depth")
    risk_level: str = Field(description="Low, Medium, or High")
    estimated_hours: int = Field(description="Estimated hours for a developer to migrate this manually")
    key_challenges: list[str] = Field(description="List of specific Azure compatibility issues")
    azure_recommendations: list[str] = Field(description="Suggested Azure resources")

def generate_assessment_report(raml_content: str):
    print("🧠 AI AGENT: Generating Management Report...")
    prompt = f"""
    You are a Migration Lead assessing a MuleSoft API for migration to Azure.
    Analyze this RAML. Do NOT generate code. Generate a Risk & Effort Assessment.
    INPUT RAML:
    {raml_content}
    """
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AssessmentReport,
            ),
        )
        return response.text
    except Exception as e:
        print(f"❌ ASSESSMENT ERROR: {e}")
        return None

# --- 1. Logic App Skeleton Generator ---
def generate_logic_app_skeleton(raml_content: str):
    print("🧠 AI AGENT: Architecting Azure Logic App Workflow...")
    prompt = f"""
    You are an Azure Logic App Expert.
    TASK: Generate ONLY the Logic App Workflow Definition JSON.
    
    STRICT REQUIREMENTS:
    1. Do NOT wrap this in a 'resources' or 'deploymentTemplate' object.
    2. Start the JSON directly with the 'definition' key.
    3. The $schema must be: "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"
    4. Structure of 'triggers': 
       "manual": {{ "type": "Request", "kind": "Http", "inputs": {{ "schema": {{}} }} }}
    5. Structure of 'cases' in the Switch action:
       "cases" must be an OBJECT, not an array. Each case is a key (e.g., "Case_1") containing a "case" property and an "actions" object.
    INPUT RAML:
    {raml_content}
    """
    try:
        response = client.models.generate_content(model="gemini-2.5-flash-lite", contents=prompt)
        return response.text.replace("```json", "").replace("```", "").strip()
    except Exception as e:
        print(f"❌ Generation Error: {e}")
        return None

# --- 2. Swagger Converter ---
def convert_raml_to_swagger(raml_content: str):
    print("🧠 AI AGENT: Reading RAML and engineering OpenAPI spec...")
    prompt = f"""
    You are a Senior Integration Architect migrating from MuleSoft to Azure.
    TASK: Convert the provided RAML 1.0 definition into a valid OpenAPI 3.0.1 (Swagger) JSON specification.
    REQUIREMENTS:
    1. STRICTLY return only the JSON. No markdown, no explanation.
    2. Convert RAML 'types' to OpenAPI 'components/schemas'.
    3. Convert RAML 'resource types' and 'traits' if present.
    INPUT RAML:
    {raml_content}
    """
    try:
        response = client.models.generate_content(model="gemini-2.5-flash-lite", contents=prompt)
        return response.text.replace("```json", "").replace("```", "").strip()
    except Exception as e:
        print(f"❌ Conversion Error: {e}")
        return None
