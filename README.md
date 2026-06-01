# Aradhana: AI Astrology Agent

## Architecture Overview
This is a full-stack, streaming AI astrology agent. 
* **Frontend:** React with dynamic UI elements (Zodiac badge generation) and Server-Sent Events (SSE) for real-time text streaming.
* **Backend:** FastAPI bridging the React UI with the AI engine.
* **Brain:** LangGraph utilizing Groq's LLaMA 3. 
* **Tools:** Uses `ephem` for real astronomical calculations and `geopy` for coordinate resolution. 

## Setup Instructions
1. Clone the repository.
2. **Backend:** `cd backend`, run `pip install -r requirements.txt`, and start the server with `python main.py` (ensure your GROQ_API_KEY is set in your environment).
3. **Frontend:** `cd frontend`, run `npm install`, and start the app with `npm run dev`.

## The LangGraph Flow
1. **User Input** -> Sent to the Agent Node.
2. **Agent Node** -> Decides if tools are needed based on strict Pydantic schemas.
3. **Tool Node** -> Executes `compute_birth_chart` (via Ephem) or `geocode_place` (via Geopy).
4. **Agent Node** -> Synthesizes tool output into a natural language reading and streams to the client.

## Known Limitations & Trade-offs (Scoping)
* **No Database:** To prioritize core agent reliability and the evaluation harness, I opted out of building persistent memory (the stretch goal). Chat history resets on page refresh.
* **Tool Constraint:** I intentionally limited the agent to the 3 core mathematical/geocoding tools and removed a 4th RAG knowledge tool to prevent the Groq model from fumbling sequential tool calls.