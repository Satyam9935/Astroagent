from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
from agent import app_graph
from langchain_core.messages import HumanMessage
import json

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class ChatRequest(BaseModel):
    message: str
    birth_data: dict

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    async def event_generator():
        context_msg = f"[User Profile - Name: {req.birth_data.get('name')}, DOB: {req.birth_data.get('dob')}, Time: {req.birth_data.get('tob')}, City: {req.birth_data.get('city')}]\n\nUser: {req.message}"
        
        async for event in app_graph.astream_events({"messages": [HumanMessage(content=context_msg)]}, version="v2"):
            kind = event["event"]
            if kind == "on_chat_model_stream":
                chunk = event["data"]["chunk"].content
                if chunk:
                    yield json.dumps({'type': 'text', 'content': chunk})
            elif kind == "on_tool_start":
                tool_name = event["name"]
                yield json.dumps({'type': 'tool', 'content': f'Calling {tool_name}...'})

    return EventSourceResponse(event_generator())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)