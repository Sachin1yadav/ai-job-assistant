"""Resume Coach: a chat AGENT with tools and memory, built with LangGraph.

What makes it an "agent" (and not just a chatbot)? It DECIDES what to do. We give the LLM a list
of tools (normal Python functions). For each message it can answer directly, or say
"call search_my_experience('docker')", read the result, maybe call another tool, then answer.
This loop is called ReAct (Reason + Act):

        ┌─────────┐   wants a tool?   ┌───────┐
  ───▶  │  agent  │ ───── yes ──────▶ │ tools │
        │  (LLM)  │ ◀──── result ──── │       │
        └─────────┘                   └───────┘
             │ no: final answer
             ▼
            END

Memory: the LLM forgets everything between calls. So we save every message in the
`chat_messages` table and send the last few back with each new question.

Security: the tools are created per request and only read THIS user's rows (user_id from the
login token). The LLM can't ask for another user's data because no tool accepts a user id.
"""

import uuid
from datetime import UTC, datetime

import groq
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai.embeddings import embed_query
from app.ai.llm import AIError, get_llm
from app.ai.rag import search, sync_profile_items
from app.ai.safety import wrap
from app.ai.tailor_graph import compact_profile
from app.models import ChatMessage, Job, Profile
from app.schemas.resume_data import ResumeData

HISTORY_LIMIT = 12  # how many past messages we resend (more = better memory, more tokens)


def make_tools(db: Session, user_id: uuid.UUID) -> list:
    """Tools = Python functions the LLM may call. The docstring is what the LLM reads to decide
    when to use each tool, so it must be clear."""

    def load_profile() -> ResumeData | None:
        row = db.scalar(select(Profile).where(Profile.user_id == user_id))
        return ResumeData.model_validate(row.data) if row else None

    @tool
    def get_my_profile() -> str:
        """Get the user's full master profile: summary, skills, experience bullets, projects, education."""
        profile = load_profile()
        return wrap("profile", compact_profile(profile)) if profile else "The user has no profile yet."

    @tool
    def search_my_experience(query: str) -> str:
        """Search the user's profile BY MEANING, e.g. 'leading a team' or 'docker'. Returns the closest bullets."""
        profile = load_profile()
        if not profile:
            return "The user has no profile yet."
        sync_profile_items(db, user_id, profile)
        hits = search(db, user_id, embed_query(query), limit=5)
        if not hits:
            return "Nothing found."
        return "\n".join(f"- (similarity {sim:.2f}) {item.text}" for item, sim in hits)

    @tool
    def list_my_jobs() -> str:
        """List the jobs the user saved: title, company, status, and match score if analyzed."""
        jobs = db.scalars(select(Job).where(Job.user_id == user_id).order_by(Job.created_at.desc()).limit(25)).all()
        if not jobs:
            return "No saved jobs."
        return "\n".join(
            f"- {j.title} at {j.company} | status: {j.status} | match: "
            + (f"{j.analysis['score']}/100" if j.analysis else "not analyzed")
            for j in jobs
        )

    @tool
    def get_job_details(title_or_company: str) -> str:
        """Get one saved job's description and its match report (strengths, gaps). Search by title or company."""
        term = f"%{title_or_company.strip()}%"
        job = db.scalar(
            select(Job)
            .where(Job.user_id == user_id, or_(Job.title.ilike(term), Job.company.ilike(term)))
            .order_by(Job.created_at.desc())
        )
        if not job:
            return f"No saved job matches '{title_or_company}'. Use list_my_jobs to see them."
        return job_context(job)

    return [get_my_profile, search_my_experience, list_my_jobs, get_job_details]


def job_context(job: Job) -> str:
    """A job + a short version of its match report, as text for the LLM."""
    parts = [f"JOB: {job.title} at {job.company} (status: {job.status})", wrap("jd", job.description[:3500])]
    a = job.analysis
    if a:
        missing = [s["skill"] for s in a["skills"] if s["status"] == "missing"]
        parts.append(
            f"MATCH REPORT: score {a['score']}/100, verdict {a['fit']['verdict']}. {a['fit']['summary']}\n"
            f"Strengths: {'; '.join(p['title'] for p in a['fit']['strengths'])}\n"
            f"Weaknesses: {'; '.join(p['title'] for p in a['fit']['weaknesses'])}\n"
            f"Missing skills: {', '.join(missing) or 'none'}"
        )
    return "\n".join(parts)


def build_agent(tools: list):
    """The ReAct loop from the diagram above, as a LangGraph graph."""
    llm = get_llm(effort="low", temperature=0.4).bind_tools(tools)  # tell the LLM which tools exist

    def agent(state: MessagesState) -> dict:
        return {"messages": [llm.invoke(state["messages"])]}

    g = StateGraph(MessagesState)  # MessagesState = state with a "messages" list that new messages get appended to
    g.add_node("agent", agent)
    g.add_node("tools", ToolNode(tools))  # ToolNode runs whatever tool calls the LLM asked for
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", tools_condition)  # tool calls -> "tools", plain answer -> END
    g.add_edge("tools", "agent")
    return g.compile()


def history(db: Session, user_id: uuid.UUID, job_id: uuid.UUID | None, limit: int = 100) -> list[ChatMessage]:
    """Messages of one conversation (one per job, plus one general), oldest first."""
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id, ChatMessage.job_id == job_id if job_id else ChatMessage.job_id.is_(None))
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    ).all()
    return list(reversed(rows))


def chat(db: Session, user_id: uuid.UUID, text: str, job: Job | None) -> tuple[str, list[str]]:
    """Answer one message. Returns (answer, names of the tools the agent used)."""
    tools = make_tools(db, user_id)
    job_ctx = f"\nThe user opened this chat from a job page. Context:\n{job_context(job)}" if job else ""

    messages: list[BaseMessage] = [SystemMessage(prompts.COACH.format(job_context=job_ctx))]
    for m in history(db, user_id, job.id if job else None, limit=HISTORY_LIMIT):
        messages.append(HumanMessage(m.content) if m.role == "user" else AIMessage(m.content))
    messages.append(HumanMessage(text))
    # Timestamps set here, not by the database: inside one transaction Postgres now() gives both
    # messages the SAME time, and then the question and answer could come back in either order.
    asked_at = datetime.now(UTC)

    try:
        # recursion_limit: max steps, so a confused agent can't loop forever (and burn our quota)
        result = build_agent(tools).invoke({"messages": messages}, config={"recursion_limit": 10, "run_name": "coach"})
    except groq.RateLimitError as e:
        raise AIError("The AI is busy (free tier limit). Please try again in a minute.", 429) from e
    except groq.APIError as e:
        raise AIError(f"AI provider error: {str(e)[:150]}") from e

    new_messages = result["messages"][len(messages):]
    used = [call["name"] for m in new_messages if isinstance(m, AIMessage) for call in m.tool_calls]
    answer = str(result["messages"][-1].content).strip() or "Sorry, I couldn't come up with an answer. Try rephrasing?"

    db.add_all([
        ChatMessage(user_id=user_id, job_id=job.id if job else None, role="user", content=text, created_at=asked_at),
        ChatMessage(user_id=user_id, job_id=job.id if job else None, role="assistant", content=answer,
                    created_at=datetime.now(UTC)),
    ])
    db.commit()
    return answer, list(dict.fromkeys(used))
