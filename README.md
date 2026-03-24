# IBM Medscribe AI

IBM Medscribe AI is an AI-assisted clinical note analysis workflow built with a React frontend and Flask backend, with IBM watsonx powering structured summarization in live mode. The project turns raw physician notes into organized outputs, suggested actions, and citation-aware review screens, while also supporting mock-mode demos and agent-style workflows for structured note processing.

## Highlights
- Exposes 8 backend endpoints across health checks, note analysis, structured output, tool discovery, and agent workflow routes.
- Includes 3 frontend pages and 5 reusable UI components for sign-in, note review, chat-style interaction, and structured evidence rendering.
- Supports both mock and live IBM watsonx execution modes so the app can demo locally without credentials and switch to real inference when available.
- Covers 1,349 lines across frontend, backend, and 3 agent workflow modules for tool loading, patient-data retrieval, and structured note orchestration.

## Stack
- React
- JavaScript
- Flask
- Python
- IBM watsonx
- Vite
- React Router

## Local Setup
1. Start the frontend:

```bash
cd Medscribe/frontend
npm install
npm run start
```

2. Start the backend in a separate terminal:

```bash
cd Medscribe/backend
python3 -m venv venv
source venv/bin/activate
pip install flask flask-cors python-dotenv
python app.py
```

3. Optional live IBM watsonx mode:

```bash
export WATSONX_APIKEY=...
export WATSONX_PROJECT_ID=...
export WATSONX_MODEL=ibm/granite-13b-chat-v2
```

4. Optional agent workflow dependencies:

```bash
pip install langchain-ibm langchain-mcp-adapters mcp
python Medscribe/backend/langagent_app.py
```

## Screenshots
- Placeholder: landing page and product overview
- Placeholder: structured note analysis view with citations
- Placeholder: treatment recommendation and evidence panels
- Placeholder: mock mode versus live mode demo flow
