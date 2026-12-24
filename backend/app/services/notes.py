from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.models import Note, User
from app.schemas.notes import NewNote, NoteChanges, NoteDetails
from app.services.ownership import find_note, find_project, own_notes


def list_notes(session: Session, user: User, project_id: int) -> Sequence[Note]:
    find_project(session, user, project_id)  # without this, a missing project gives an empty list
    query = own_notes(user).where(Note.project_id == project_id)
    return session.scalars(query.order_by(Note.agreed_on.desc(), Note.id.desc())).all()


def create_note(session: Session, user: User, project_id: int, new_note: NewNote) -> NoteDetails:
    # The lock keeps the project from being deleted before the note is saved.
    project = find_project(session, user, project_id, lock=True)
    # A missing date is left out, so the database sets it to its own date.
    note = Note(project_id=project.id, **new_note.model_dump(exclude_unset=True))
    session.add(note)
    session.flush()  # the database sets the id and created_at
    return commit_and_answer(session, note)


def change_note(session: Session, user: User, note_id: int, changes: NoteChanges) -> NoteDetails:
    note = find_note(session, user, note_id, lock=True)
    for field, value in changes.model_dump(exclude_unset=True).items():
        setattr(note, field, value)
    return commit_and_answer(session, note)


def commit_and_answer(session: Session, note: Note) -> NoteDetails:
    # Read the answer first, because after the commit another call can delete the note.
    answer = NoteDetails.model_validate(note)
    session.commit()
    return answer


def delete_note(session: Session, user: User, note_id: int) -> None:
    session.delete(find_note(session, user, note_id, lock=True))
    session.commit()
