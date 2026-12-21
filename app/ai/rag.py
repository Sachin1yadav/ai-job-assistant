"""RAG = Retrieval-Augmented Generation.

1. Retrieve: find the parts of YOUR profile most related to a question (search by meaning).
2. Augment:  put those parts into the prompt.
3. Generate: the LLM answers using that real evidence instead of guessing.

Where the vectors live: the `profile_items` table in our normal Postgres database, using the
pgvector extension. No separate vector database needed (one less service to run and pay for).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.embeddings import embed_texts
from app.models import ProfileItem
from app.schemas.resume_data import ResumeData


@dataclass
class Chunk:
    item_id: str  # id of the bullet / project / skill group inside ResumeData
    kind: str
    text: str


def profile_to_chunks(profile: ResumeData) -> list[Chunk]:
    """Split the profile into small, meaningful pieces ("chunks").

    One chunk = one idea (one bullet, one skill group). Small chunks make search precise.
    We add context to each one ("Backend Dev at Acme: ...") so a bullet still makes sense alone.
    """
    chunks: list[Chunk] = []
    if profile.summary.strip():
        chunks.append(Chunk("summary", "summary", f"Summary: {profile.summary.strip()}"))
    for group in profile.skills:
        if group.items:
            chunks.append(Chunk(group.id, "skills", f"{group.group} skills: {', '.join(group.items)}"))
    for exp in profile.experience:
        for b in exp.bullets:
            if b.text.strip():
                chunks.append(Chunk(b.id, "experience", f"{exp.role} at {exp.company}: {b.text.strip()}"))
    for proj in profile.projects:
        tech = f" ({', '.join(proj.tech)})" if proj.tech else ""
        chunks.append(Chunk(proj.id, "project", f"Project {proj.name}{tech}"))
        for b in proj.bullets:
            if b.text.strip():
                chunks.append(Chunk(b.id, "project", f"Project {proj.name}: {b.text.strip()}"))
    for edu in profile.education:
        chunks.append(Chunk(edu.id, "education", f"{edu.degree} at {edu.school}"))
    return chunks


def sync_profile_items(db: Session, user_id: uuid.UUID, profile: ResumeData) -> int:
    """Rebuild this user's vectors from their profile. Skips the work if nothing changed."""
    chunks = profile_to_chunks(profile)
    existing = db.execute(select(ProfileItem.item_id, ProfileItem.text).where(ProfileItem.user_id == user_id)).all()
    if sorted((r.item_id, r.text) for r in existing) == sorted((c.item_id, c.text) for c in chunks):
        return len(chunks)  # already up to date

    vectors = embed_texts([c.text for c in chunks])
    db.execute(delete(ProfileItem).where(ProfileItem.user_id == user_id))
    db.add_all(
        ProfileItem(user_id=user_id, item_id=c.item_id, kind=c.kind, text=c.text, embedding=v)
        for c, v in zip(chunks, vectors)
    )
    db.commit()
    return len(chunks)


def search(db: Session, user_id: uuid.UUID, query_vector: list[float], limit: int = 3) -> list[tuple[ProfileItem, float]]:
    """The closest profile items to a query, with similarity 0..1.

    Security: we filter by user_id FIRST, so a search can never return another user's data.
    `cosine_distance` is pgvector's `<=>` operator: 0 = same meaning. similarity = 1 - distance.
    """
    distance = ProfileItem.embedding.cosine_distance(query_vector)
    rows = db.execute(
        select(ProfileItem, distance.label("distance"))
        .where(ProfileItem.user_id == user_id)
        .order_by(distance)
        .limit(limit)
    ).all()
    return [(item, round(1 - float(dist), 3)) for item, dist in rows]
