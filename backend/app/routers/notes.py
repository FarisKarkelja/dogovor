from fastapi import APIRouter

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.fields import RecordId
from app.schemas.notes import NewNote, NoteChanges, NoteDetails
from app.services import notes
from app.services.ownership import find_note

router = APIRouter(prefix="/api")


@router.get("/projects/{project_id}/notes", response_model=list[NoteDetails])
def list_notes(project_id: RecordId, user: CurrentUser, session: DbSession):
    return notes.list_notes(session, user, project_id)


@router.post("/projects/{project_id}/notes", status_code=201, response_model=NoteDetails)
def create_note(project_id: RecordId, new_note: NewNote, user: CurrentUser, session: DbSession):
    return notes.create_note(session, user, project_id, new_note)


@router.get("/notes/{note_id}", response_model=NoteDetails)
def read_note(note_id: RecordId, user: CurrentUser, session: DbSession):
    return find_note(session, user, note_id)


@router.patch("/notes/{note_id}", response_model=NoteDetails)
def change_note(note_id: RecordId, changes: NoteChanges, user: CurrentUser, session: DbSession):
    return notes.change_note(session, user, note_id, changes)


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: RecordId, user: CurrentUser, session: DbSession):
    notes.delete_note(session, user, note_id)
