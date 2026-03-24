#!/usr/bin/env python3
"""LangChain Agent for retrieving patient data and structuring doctor notes"""

import os
import asyncio
import sys
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

from mcp_client1 import get_mcp_tools_sync

load_dotenv()

# Get MCP tools
mcp_tools = get_mcp_tools_sync()
print(f"Loaded {len(mcp_tools)} tools from MCP server")

# Sanity check env for watsonx (tools will use it)
_ = os.getenv("WATSONX_APIKEY")

# Test with sample doctor notes
async def main():
    patient_name = "John Smith"
    raw_notes = """Patient came in with persistent headache for 3 days. 
    Reports stress at work and not sleeping well. 
    BP 140/90, HR 78. Head looks normal on exam. 
    No fever. Gave ibuprofen and advised rest. 
    Come back if it gets worse. Might be tension headache."""
    
    user_query = f"""
    Patient name: {patient_name}
    
    Raw doctor notes:
    {raw_notes}
    
    Please:
    1. Retrieve patient data for {patient_name}
    2. Use that data and the raw notes to structure a professional SOAP format doctor note
    Make sure to note any allergies and chronic conditions in the assessment/plan."""
    
    print(f"Patient: {patient_name}\n")
    print(f"Raw Notes:\n{raw_notes}\n")
    print("Processing...\n")
    
    # Find tools by name from the loaded MCP tools
    def get_tool(name: str):
        for t in mcp_tools:
            if getattr(t, "name", "") == name:
                return t
        raise RuntimeError(f"Tool '{name}' not found")

    get_patient = get_tool("get_patient_data")
    structure_notes = get_tool("structure_doctor_notes")

    # 1) Get patient data (sync invoke)
    patient_json = await get_patient.ainvoke({"patient_name": patient_name})
    print("Patient data:\n", patient_json, "\n")

    # 2) Structure notes (sync invoke)
    structured = await structure_notes.ainvoke({
        "raw_notes": raw_notes,
        "patient_data": patient_json
    })
    print("Structured Output:\n", structured)

if __name__ == "__main__":
    asyncio.run(main())