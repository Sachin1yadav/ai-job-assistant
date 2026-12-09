# The shape of a resume. Used by the profile AND (later) every resume.
# Read it bottom-up: ResumeData is the whole thing, the classes above are its parts.
# Each list item has an "id" (any string, e.g. made by the frontend) so React can use it as a key.
from pydantic import BaseModel, EmailStr


class Link(BaseModel):
    label: str | None = None
    url: str


class Bullet(BaseModel):
    id: str
    text: str
    source_id: str | None = None  # Phase 2: which profile item this came from


class Basics(BaseModel):
    name: str
    headline: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    location: str | None = None
    links: list[Link] = []


class SkillGroup(BaseModel):
    id: str
    group: str
    items: list[str] = []


class Experience(BaseModel):
    id: str
    company: str
    role: str
    location: str | None = None
    start: str | None = None  # "2023-04"
    end: str | None = None
    current: bool = False
    bullets: list[Bullet] = []


class Project(BaseModel):
    id: str
    name: str
    link: str | None = None
    tech: list[str] = []
    bullets: list[Bullet] = []


class Education(BaseModel):
    id: str
    degree: str
    school: str
    start: str | None = None
    end: str | None = None
    grade: str | None = None


class ResumeData(BaseModel):
    basics: Basics
    summary: str = ""
    skills: list[SkillGroup] = []
    experience: list[Experience] = []
    projects: list[Project] = []
    education: list[Education] = []
