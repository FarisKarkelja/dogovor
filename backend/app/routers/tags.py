from fastapi import APIRouter

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.fields import RecordId
from app.schemas.tags import NewTag, TagChanges, TagDetails
from app.services import tags
from app.services.ownership import find_tag

router = APIRouter(prefix="/api/tags")


@router.get("", response_model=list[TagDetails])
def list_tags(user: CurrentUser, session: DbSession):
    return tags.list_tags(session, user)


@router.post("", status_code=201, response_model=TagDetails)
def create_tag(new_tag: NewTag, user: CurrentUser, session: DbSession):
    return tags.create_tag(session, user, new_tag)


@router.get("/{tag_id}", response_model=TagDetails)
def read_tag(tag_id: RecordId, user: CurrentUser, session: DbSession):
    return find_tag(session, user, tag_id)


@router.patch("/{tag_id}", response_model=TagDetails)
def change_tag(tag_id: RecordId, changes: TagChanges, user: CurrentUser, session: DbSession):
    return tags.change_tag(session, user, tag_id, changes)


@router.delete("/{tag_id}", status_code=204)
def delete_tag(tag_id: RecordId, user: CurrentUser, session: DbSession):
    tags.delete_tag(session, user, tag_id)
