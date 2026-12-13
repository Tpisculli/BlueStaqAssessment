from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base

# =========================
# DB Setup
# =========================
DATABASE_URL = "sqlite:///./notes.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

Base = declarative_base()


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)

    archived = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


Base.metadata.create_all(bind=engine)

# =========================
# FastAPI Setup
# =========================
app = FastAPI(title="Notes Archiving API", version="1.0.0")

app.add_middleware(
CORSMiddleware,
allow_origins=["http://localhost:5500"],
allow_methods=["*"],
allow_headers=["*"],
)

# =========================
# Schemas (Pydantic)
# =========================
class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)


class NoteUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=1)


class NoteOut(BaseModel):
    id: int
    title: str
    content: str
    archived: bool
    createdAt: datetime
    updatedAt: datetime

    @staticmethod
    def from_orm_note(note: Note) -> "NoteOut":
        return NoteOut(
            id=note.id,
            title=note.title,
            content=note.content,
            archived=note.archived,
            createdAt=note.created_at,
            updatedAt=note.updated_at,
        )


# =========================
# Helpers
# =========================
def get_session():
    return Session(bind=engine)


def fetch_note_or_404(db: Session, note_id: int) -> Note:
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


# =========================
# Endpoints
# =========================

# POST created note
@app.post("/v1/notes", response_model=NoteOut, status_code=201)
def create_note(payload: NoteCreate):
    with get_session() as db:
        note = Note(
            title=payload.title,
            content=payload.content,
            archived=False,
        )
        db.add(note)
        db.commit()
        db.refresh(note)
        return NoteOut.from_orm_note(note)


# GET all notes
@app.get("/v1/notes", response_model=dict)
def list_notes(archived: bool = Query(False, description="Whether to return archived notes")):
    with get_session() as db:
        items: List[Note] = db.query(Note).filter(Note.archived == archived).order_by(Note.updated_at.desc()).all()
        return {"items": [NoteOut.from_orm_note(n) for n in items]}


# GET specified note
@app.get("/v1/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int):
    with get_session() as db:
        note = fetch_note_or_404(db, note_id)
        return NoteOut.from_orm_note(note)


# PATCH updated note
@app.patch("/v1/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, payload: NoteUpdate):
    with get_session() as db:
        note = fetch_note_or_404(db, note_id)

        if payload.title is not None:
            note.title = payload.title
        if payload.content is not None:
            note.content = payload.content

        db.commit()
        db.refresh(note)
        return NoteOut.from_orm_note(note)


# POST specified note to Archive
@app.post("/v1/notes/{note_id}/archive", response_model=NoteOut)
def archive_note(note_id: int):
    with get_session() as db:
        note = fetch_note_or_404(db, note_id)
        note.archived = True
        db.commit()
        db.refresh(note)
        return NoteOut.from_orm_note(note)


# POST specified Archived note back to Active
@app.post("/v1/notes/{note_id}/restore", response_model=NoteOut)
def restore_note(note_id: int):
    with get_session() as db:
        note = fetch_note_or_404(db, note_id)
        note.archived = False
        db.commit()
        db.refresh(note)
        return NoteOut.from_orm_note(note)


# DELETE specified note
@app.delete("/v1/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    with get_session() as db:
        note = fetch_note_or_404(db, note_id)
        db.delete(note)
        db.commit()
    return None