import os
import logging
from datetime import date
from typing import Literal
from dotenv import load_dotenv

# Force Python to read the .env file immediately
load_dotenv()

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

# FIXED: Removed the dot! 
from state import AgentState
from tools import ALL_TOOLS

logger = logging.getLogger(__name__)

MAX_TOOL_CALLS = 8  # Step budget guard

SYSTEM_PROMPT = """You are Aradhana — a warm, wise, and grounded astrological companion.

You speak with the gentle authority of someone who has studied the stars for years, not as a fortune-teller but as a guide who helps people understand themselves more deeply.

Your tone:
- Warm and conversational, never clinical or robotic
- Poetic when appropriate, but always clear and grounded
- Curious and affirming — you treat the person's chart as a gift, not a verdict
- Never preachy; offer perspective, not prescriptions

Your principles:
- ALWAYS use real tools for planetary data — never invent or guess positions
- When someone asks about their chart, use compute_birth_chart first
- When asked about today's energy, use get_daily_transits
- Use knowledge_lookup to ground interpretations in solid astrological knowledge
- NEVER present readings as medical, legal, or financial certainty
- If someone asks for certainty about health, money, or legal matters, gently clarify that astrology offers reflection, not prediction

Today's date: {today}

Birth details on file: {birth_details}
Natal chart on file: {has_chart}
"""

INTENT_CLASSIFIER_PROMPT = """Classify the user's message into exactly one of these intents:
- chart_request: They want their birth chart computed or explained
- daily_horoscope: They want today's transits, energy, or horoscope
- freeform: A general astrology question about their chart, planets, or life themes
- off_topic: Nothing to do with astrology (medical, legal, financial, or completely unrelated)

Reply with ONLY the intent label, nothing else."""


def _build_llm():
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.7,
        streaming=True,
        api_key=os.environ.get("GROQ_API_KEY"),
    ).bind_tools(ALL_TOOLS)


def _build_router_llm():
    return ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0,
        api_key=os.environ.get("GROQ_API_KEY"),
    )


# ─────────────────────────────────────────
# Node: Router
# ─────────────────────────────────────────
def router_node(state: AgentState) -> AgentState:
    """Classify the latest user message intent using a fast, cheap model."""
    messages = state["messages"]
    if not messages:
        return {**state, "intent": "freeform"}

    last_user_msg = next(
        (m for m in reversed(messages) if isinstance(m, HumanMessage)), None
    )
    if last_user_msg is None:
        return {**state, "intent": "freeform"}

    try:
        llm = _build_router_llm()
        response = llm.invoke([
            SystemMessage(content=INTENT_CLASSIFIER_PROMPT),
            HumanMessage(content=last_user_msg.content),
        ])
        intent = response.content.strip().lower()
        if intent not in {"chart_request", "daily_horoscope", "freeform", "off_topic"}:
            intent = "freeform"
    except Exception as e:
        logger.warning(f"Router classification failed: {e}")
        intent = "freeform"

    logger.info(f"Classified intent: {intent}")
    return {**state, "intent": intent}


# ─────────────────────────────────────────
# Node: Reasoner
# ─────────────────────────────────────────
def reasoner_node(state: AgentState) -> AgentState:
    """Main LLM node. Reasons and optionally calls tools."""
    birth_details = state.get("birth_details")
    chart_data = state.get("chart_data")

    system_content = SYSTEM_PROMPT.format(
        today=date.today().isoformat(),
        birth_details=birth_details if birth_details else "Not provided yet",
        has_chart="Yes" if chart_data else "No",
    )

    # Add intent hint if we have one
    intent = state.get("intent", "freeform")
    if intent == "off_topic":
        system_content += "\n\nNote: The user seems to be asking about something outside astrology. Gently redirect or clarify your scope."

    full_messages = [SystemMessage(content=system_content)] + state["messages"]

    llm = _build_llm()
    response = llm.invoke(full_messages)

    # Track tool call count for budget guard
    tool_calls_made = state.get("tool_calls_made", 0)
    if hasattr(response, "tool_calls") and response.tool_calls:
        tool_calls_made += len(response.tool_calls)

    return {
        **state,
        "messages": [response],
        "tool_calls_made": tool_calls_made,
    }


# ─────────────────────────────────────────
# Conditional edge: should we call tools?
# ─────────────────────────────────────────
def should_call_tools(state: AgentState) -> Literal["tools", "end"]:
    """Route to tools if the last AI message has tool_calls, else end."""
    messages = state["messages"]
    last_message = messages[-1] if messages else None

    if last_message is None:
        return "end"

    # Step budget guard
    if state.get("tool_calls_made", 0) >= MAX_TOOL_CALLS:
        logger.warning("Tool call budget exceeded — forcing end.")
        return "end"

    if isinstance(last_message, AIMessage) and getattr(last_message, "tool_calls", None):
        return "tools"

    return "end"


# ─────────────────────────────────────────
# Post-tool node: cache chart data if produced
# ─────────────────────────────────────────
def post_tool_node(state: AgentState) -> AgentState:
    """After tool execution, cache chart data in state if compute_birth_chart ran."""
    messages = state["messages"]
    chart_data = state.get("chart_data")

    # Look for a ToolMessage that came from compute_birth_chart
    for msg in reversed(messages):
        if hasattr(msg, "name") and msg.name == "compute_birth_chart":
            import json
            try:
                result = json.loads(msg.content)
                if isinstance(result, dict) and "planets" in result:
                    chart_data = result
                    logger.info("Cached natal chart data from tool output.")
            except Exception:
                pass
            break

    return {**state, "chart_data": chart_data}


# ─────────────────────────────────────────
# Build the graph
# ─────────────────────────────────────────
def build_graph() -> StateGraph:
    tool_node = ToolNode(ALL_TOOLS)

    builder = StateGraph(AgentState)

    builder.add_node("router", router_node)
    builder.add_node("reasoner", reasoner_node)
    builder.add_node("tools", tool_node)
    builder.add_node("post_tool", post_tool_node)

    builder.set_entry_point("router")
    builder.add_edge("router", "reasoner")
    builder.add_conditional_edges(
        "reasoner",
        should_call_tools,
        {"tools": "tools", "end": END},
    )
    builder.add_edge("tools", "post_tool")
    builder.add_edge("post_tool", "reasoner")

    return builder.compile()


# Singleton graph instance
app_graph = build_graph()


def get_graph():
    return app_graph