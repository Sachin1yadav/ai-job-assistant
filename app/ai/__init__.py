"""All AI code lives in this folder (Phase 2). Read the files in this order:

    llm.py            talk to the LLM (Groq) and get back typed Python objects
    schemas.py        the JSON shapes we ask the LLM to return
    prompts.py        every prompt (instruction text) in one place
    safety.py         prompt-injection checks for text we don't control (JDs, PDFs)
    skills.py         plain-code skill matching ("Postgres" == "PostgreSQL")
    embeddings.py     text -> 384 numbers (meaning), runs locally
    rag.py            store profile pieces in pgvector, search them by meaning
    guardrail.py      plain-code checks: the AI may never invent facts
    tailor_graph.py   the main LangGraph pipeline: analyze JD -> match -> write -> check
    coach.py          the chat agent (LangGraph + tools + memory)
    resume_parser.py  PDF -> profile
    cover_letter.py   cover letter writer
    quota.py          daily AI limit per user
"""
