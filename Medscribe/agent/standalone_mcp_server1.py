#!/usr/bin/env python3
"""MCP Server with patient data retrieval and note structuring"""

import os
import json
from mcp.server.fastmcp import FastMCP
from langchain_ibm import ChatWatsonx
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("Medical Notes Server")

# Mock patient database
PATIENT_DATABASE = {
    "John Smith": {
        "age": 45,
        "gender": "Male",
        "allergies": ["Penicillin", "Sulfa drugs"],
        "chronic_conditions": ["Hypertension", "Type 2 Diabetes"],
        "current_medications": ["Lisinopril 10mg", "Metformin 500mg"],
        "last_visit": "2025-11-05"
    },
    "Sarah Johnson": {
        "age": 32,
        "gender": "Female",
        "allergies": ["None documented"],
        "chronic_conditions": ["Asthma"],
        "current_medications": ["Albuterol inhaler PRN"],
        "last_visit": "2025-11-08"
    },
    "Michael Chen": {
        "age": 58,
        "gender": "Male",
        "allergies": ["NSAIDs"],
        "chronic_conditions": ["COPD", "Coronary artery disease"],
        "current_medications": ["Atorvastatin 40mg", "Tiotropium inhaler"],
        "last_visit": "2025-11-01"
    }
}


@mcp.tool()
def get_patient_data(patient_name: str) -> str:
    """Retrieve patient medical history and data by name"""
    if patient_name in PATIENT_DATABASE:
        patient_data = PATIENT_DATABASE[patient_name]
        return json.dumps(patient_data, indent=2)
    else:
        return json.dumps({"error": f"Patient '{patient_name}' not found in database"})


@mcp.tool()
def structure_doctor_notes(raw_notes: str, patient_data: str = "") -> str:
    """Convert unstructured doctor notes into structured JSON with citations, incorporating patient data"""
    llm = ChatWatsonx(
        model_id="ibm/granite-3-8b-instruct",
        url=os.getenv("WATSONX_URL"),
        apikey=os.getenv("WATSONX_APIKEY"),
        project_id=os.getenv("WATSONX_PROJECT_ID"),
        params={
            "decoding_method": "greedy",
            "temperature": 0,
            "max_new_tokens": 2000
        }
    )
    
    patient_context = f"\nPatient Background:\n{patient_data}" if patient_data else ""
    
    prompt = f"""You are a clinical documentation assistant. Read the NOTE and optional PATIENT BACKGROUND, then return ONLY valid JSON (no prose, no markdown) following this schema. Use evidence from the NOTE to justify claims with sentence ID citations.

JSON schema:
{{
  "summary_bullets": [{{ "text": str, "citations": [int] }}],
  "suggested_orders": [{{ 
      "type": "medication"|"lab"|"imaging"|"consult"|"other",
      "name": str,
      "reason": str,
      "citations": [int],
      "confidence": number,
      "external_citations": [{{"title": str, "url": str, "year": number, "snippet": str}}]
  }}],
  "id_to_sentence": {{ "1": str, "2": str, "3": str }}
}}

Rules:
- summary_bullets: 3–5 items.
- suggested_orders: up to 4 items. Focus on treatment first when appropriate; include dose/route/duration if standard and supported.
- Limit citations per item to the 1–3 strongest sentence IDs from id_to_sentence (unique, ascending).
- If evidence is insufficient, omit the item (do not guess).
- confidence is a number in [0,1].

PATIENT BACKGROUND:
{patient_context}

NOTE:
{raw_notes}

Return ONLY JSON. Ensure valid JSON (no trailing commas), and that all arrays/objects are closed."""
    
    response = llm.invoke(prompt)
    return response.content


if __name__ == "__main__":
    mcp.run(transport="stdio")