from __future__ import annotations

import json
import os
import asyncio
from typing import Any, Dict, Optional

from flask import Flask, request, jsonify
from flask_cors import CORS

try:
    from dotenv import load_dotenv  # type: ignore
except Exception:
    load_dotenv = None  # type: ignore

try:
    # Reuse MCP tool loading from agent client
    from Medscribe.agent.mcp_client1 import get_mcp_tools_sync  # type: ignore
except Exception as exc:  # pragma: no cover
    get_mcp_tools_sync = None  # type: ignore


def _load_env() -> None:
    if load_dotenv:
        try:
            load_dotenv()
        except Exception:
            pass


_load_env()
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# Cache MCP tools at startup
_TOOLS_BY_NAME: Dict[str, Any] = {}
if get_mcp_tools_sync is not None:
    try:
        tools = get_mcp_tools_sync()
        for t in tools or []:
            name = getattr(t, "name", None)
            if name:
                _TOOLS_BY_NAME[name] = t
    except Exception:
        # Tools will be lazily loaded on first request if startup load fails
        _TOOLS_BY_NAME = {}


def _ensure_tools_loaded() -> None:
    global _TOOLS_BY_NAME
    if _TOOLS_BY_NAME:
        return
    if get_mcp_tools_sync is None:
        raise RuntimeError("MCP client unavailable; install langchain-mcp-adapters")
    tools = get_mcp_tools_sync()
    for t in tools or []:
        name = getattr(t, "name", None)
        if name:
            _TOOLS_BY_NAME[name] = t


async def _run_langagent(raw_notes: str, patient_name: Optional[str]) -> Dict[str, Any]:
    _ensure_tools_loaded()
    get_patient = _TOOLS_BY_NAME.get("get_patient_data")
    structure_notes = _TOOLS_BY_NAME.get("structure_doctor_notes")
    if not get_patient or not structure_notes:
        raise RuntimeError("Required MCP tools not available")

    patient_json = ""
    if (patient_name or "").strip():
        patient_json = await get_patient.ainvoke({"patient_name": patient_name})

    structured = await structure_notes.ainvoke({
        "raw_notes": raw_notes,
        "patient_data": patient_json
    })

    # Try to parse output JSON from agent
    structured_obj: Any
    try:
        structured_obj = json.loads(structured)
    except Exception:
        structured_obj = None

    # Try to parse patient JSON if possible
    patient_obj: Any
    try:
        patient_obj = json.loads(patient_json) if patient_json else None
    except Exception:
        patient_obj = patient_json or None

    result: Dict[str, Any] = {
        "patient_name": patient_name,
        "patient_data": patient_obj,
        "model_info": {
            "provider": "ibm_watsonx.ai",
            "model": os.getenv("WATSONX_MODEL", "ibm/granite-3-8b-instruct"),
            "mode": "live"
        }
    }

    if structured_obj and isinstance(structured_obj, dict):
        # Pass through structured JSON from agent for UI consumption
        result.update(structured_obj)
    else:
        # Fallback: return as plain text under structured_output
        result["structured_output"] = structured

    return result


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/structure")
def structure():
    data = request.get_json(silent=True) or {}
    raw_notes = (data.get("raw_notes") or "").strip()
    patient_name = (data.get("patient_name") or "").strip() or None
    if len(raw_notes) < 5:
        return jsonify({"error": "raw_notes must be at least 5 characters"}), 400
    try:
        result = asyncio.run(_run_langagent(raw_notes, patient_name))
        return jsonify(result), 200
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


# ---------- Agent-oriented endpoints ----------

@app.get("/agent/tools")
def agent_list_tools():
    try:
        _ensure_tools_loaded()
        tools = []
        for name, tool in _TOOLS_BY_NAME.items():
            desc = getattr(tool, "description", "") or ""
            tools.append({"name": name, "description": desc})
        return jsonify({"tools": tools})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


async def _invoke_tool_async(tool_name: str, arguments: Dict[str, Any]) -> Any:
    _ensure_tools_loaded()
    tool = _TOOLS_BY_NAME.get(tool_name)
    if not tool:
        raise RuntimeError(f"Tool '{tool_name}' not found")
    return await tool.ainvoke(arguments or {})


@app.post("/agent/tool")
def agent_invoke_tool():
    data = request.get_json(silent=True) or {}
    tool_name = (data.get("tool_name") or "").strip()
    arguments = data.get("arguments") or {}
    if not tool_name:
        return jsonify({"error": "tool_name is required"}), 400
    try:
        result = asyncio.run(_invoke_tool_async(tool_name, arguments))
        # Attempt to decode JSON-like strings automatically
        try:
            parsed = json.loads(result) if isinstance(result, str) else None
        except Exception:
            parsed = None
        return jsonify({"tool_name": tool_name, "result": parsed if parsed is not None else result})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.post("/agent/get_patient_data")
def agent_get_patient_data():
    data = request.get_json(silent=True) or {}
    patient_name = (data.get("patient_name") or "").strip()
    if not patient_name:
        return jsonify({"error": "patient_name is required"}), 400
    try:
        content = asyncio.run(_invoke_tool_async("get_patient_data", {"patient_name": patient_name}))
        try:
            parsed = json.loads(content)
        except Exception:
            parsed = content
        return jsonify({"patient_name": patient_name, "patient_data": parsed})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.post("/agent/structure")
def agent_structure():
    # Alias to /structure for clarity
    return structure()


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("AGENT_PORT", os.getenv("PORT", "5002")))
    debug = os.getenv("DEBUG", "1") == "1"
    use_reloader = os.getenv("USE_RELOADER", "1") == "1"
    app.run(host=host, port=port, debug=debug, use_reloader=use_reloader)


