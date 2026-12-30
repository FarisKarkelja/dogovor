from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.models import Client, Note, Project, User
from app.schemas.notes import NewNote, NoteChanges, NoteDetails, NoteWithParents
from app.services.ownership import find_note, find_project, own_notes
from app.services.requests import id_and_name

# The order of every list of notes: the newest agreement first.
list_order = (Note.agreed_on.desc(), Note.id.desc())


def list_notes(session: Session, user: User, project_id: int) -> Sequence[Note]:
    find_project(session, user, project_id)  # without this, a missing project gives an empty list
    query = own_notes(user).where(Note.project_id == project_id).order_by(*list_order)
    return session.scalars(query).all()


def search_notes(
    session: Session, user: User, words: str, project_id: int | None
) -> list[NoteWithParents]:
    """Own notes that contain every word, in any order. None means the notes of all projects."""
    query = own_notes(user).order_by(*list_order)
    query = query.with_only_columns(
        *Note.__table__.columns,
        id_and_name(Project).label("project"),
        id_and_name(Client).label("client"),
    )
    for word in words.split():
        # Ignores capital letters. With autoescape, %, _ and \ are normal characters.
        query = query.where(Note.content.icontains(word, autoescape=True))
    if project_id is not None:
        find_project(session, user, project_id)  # a missing project is an error, not an empty list
        query = query.where(Note.project_id == project_id)
    return [NoteWithParents.model_validate(row) for row in session.execute(query)]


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
