from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Tag, User
from app.schemas.tags import NewTag, TagChanges, TagDetails
from app.services.errors import Conflict
from app.services.ownership import find_tag, own_tags


def list_tags(session: Session, user: User) -> Sequence[Tag]:
    # Two tags of one freelancer never have the same name, so the order needs no id.
    return session.scalars(own_tags(user).order_by(func.lower(Tag.name))).all()


def create_tag(session: Session, user: User, new_tag: NewTag) -> TagDetails:
    tag = Tag(user_id=user.id, **new_tag.model_dump())
    session.add(tag)
    return save_and_answer(session, tag)


def change_tag(session: Session, user: User, tag_id: int, changes: TagChanges) -> TagDetails:
    tag = find_tag(session, user, tag_id, lock=True)
    for field, value in changes.model_dump(exclude_unset=True).items():
        setattr(tag, field, value)
    return save_and_answer(session, tag)


def save_and_answer(session: Session, tag: Tag) -> TagDetails:
    try:
        session.flush()  # the database checks the name, and sets the id and created_at
    except IntegrityError as error:
        if error.orig.diag.constraint_name == "uq_tags_user_id_lower_name":
            raise Conflict("You already have a tag with this name.") from None
        raise
    # Read the answer first, because after the commit another call can delete the tag.
    answer = TagDetails.model_validate(tag)
    session.commit()
    return answer


def delete_tag(session: Session, user: User, tag_id: int) -> None:
    session.delete(find_tag(session, user, tag_id, lock=True))
    session.commit()
