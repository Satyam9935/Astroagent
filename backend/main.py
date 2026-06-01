import os
import json
import logging
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from agent import app_graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AstroAgent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    birth_data: dict

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    async def event_generator():
        context_msg = f"[User Profile - Name: {req.birth_data.get('name')}, DOB: {req.birth_data.get('dob')}, Time: {req.birth_data.get('tob')}, City: {req.birth_data.get('city')}]\n\nUser: {req.message}"
        
        try:
            async for event in app_graph.astream_events({"messages": [HumanMessage(content=context_msg)]}, version="v2"):
                kind = event.get("event")
                data = event.get("data", {})

                # Stream the text back to React word-by-word
                if kind == "on_chat_model_stream":
                    chunk = data.get("chunk")
                    if chunk and chunk.content and isinstance(chunk.content, str):
                        # Manual formatting exactly how your App.tsx wants it
                        yield f"data: {json.dumps({'type': 'text', 'content': chunk.content})}\n\n"
                        await asyncio.sleep(0)

                # Send the grey tool-calling bubbles to React
                elif kind == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    yield f"data: {json.dumps({'type': 'tool', 'content': f'Calling {tool_name}...'})}\n\n"
                    await asyncio.sleep(0)

        except Exception as e:
            logger.error(f"Graph error: {e}", exc_info=True)
            yield f"data: {json.dumps({'type': 'text', 'content': f'[Error: Something went wrong.]'})}\n\n"

    # Use native StreamingResponse!
    return StreamingResponse(event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)