import os
import inspect
from typing import TypedDict

from dotenv import load_dotenv
from langfuse import Langfuse
from langchain_google_genai import ChatGoogleGenerativeAI
try:
    from langfuse.langchain import CallbackHandler
except ImportError:  # Backward compatibility with older Langfuse releases.
    from langfuse.callback import CallbackHandler
from langgraph.graph import END, StateGraph


class GraphState(TypedDict):
    user_input: str
    draft_answer: str
    final_answer: str


def build_llm() -> ChatGoogleGenerativeAI:
    model_name = os.getenv("LANGGRAPH_MODEL", "gemini-2.5-pro")
    return ChatGoogleGenerativeAI(model=model_name, temperature=0.2)


def build_langfuse_handler() -> CallbackHandler:
    host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")

    if not public_key or not secret_key:
        raise ValueError("LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are required.")

    # Initialize a Langfuse client first; some SDK versions require this
    # before callback tracing can attach to the matching public key.
    Langfuse(
        public_key=public_key,
        secret_key=secret_key,
        host=host,
    )

    # Langfuse callback constructor differs across versions.
    # Newer versions accept fewer kwargs and read secrets/host from env vars.
    params = inspect.signature(CallbackHandler.__init__).parameters
    kwargs = {}
    if "public_key" in params:
        kwargs["public_key"] = public_key
    if "secret_key" in params:
        kwargs["secret_key"] = secret_key
    if "host" in params:
        kwargs["host"] = host
    return CallbackHandler(**kwargs)


def draft_node(state: GraphState) -> GraphState:
    llm = build_llm()
    prompt = (
        "You are a concise AI assistant. Create a first draft answer.\n\n"
        f"User question: {state['user_input']}"
    )
    response = llm.invoke(prompt)
    return {**state, "draft_answer": response.content}


def refine_node(state: GraphState) -> GraphState:
    llm = build_llm()
    prompt = (
        "Improve the draft answer. Keep it practical and clear.\n\n"
        f"User question: {state['user_input']}\n\n"
        f"Draft answer: {state['draft_answer']}"
    )
    response = llm.invoke(prompt)
    return {**state, "final_answer": response.content}


def build_graph():
    workflow = StateGraph(GraphState)
    workflow.add_node("draft", draft_node)
    workflow.add_node("refine", refine_node)
    workflow.set_entry_point("draft")
    workflow.add_edge("draft", "refine")
    workflow.add_edge("refine", END)
    return workflow.compile()


def run_once(question: str) -> str:
    graph = build_graph()
    langfuse_handler = build_langfuse_handler()

    result = graph.invoke(
        {"user_input": question, "draft_answer": "", "final_answer": ""},
        config={
            "run_name": "langgraph-tracer-run",
            "tags": ["langgraph", "poc"],
            "callbacks": [langfuse_handler],
        },
    )
    return result["final_answer"]


if __name__ == "__main__":
    load_dotenv()
    sample_question = (
        "Summarize why LangGraph can be better than no-code workflow for agentic tasks."
    )
    answer = run_once(sample_question)
    print("\n=== Final Answer ===\n")
    print(answer)
