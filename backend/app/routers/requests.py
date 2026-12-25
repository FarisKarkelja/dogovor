from typing import Annotated

from fastapi import APIRouter, Query

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.fields import RecordId
from app.schemas.requests import (
    NewRequest,
    RequestChanges,
    RequestDetails,
    RequestWithParents,
    Status,
)
from app.services import requests

router = APIRouter(prefix="/api")


@router.get("/requests", response_model=list[RequestWithParents])
def list_all_requests(
    user: CurrentUser,
    session: DbSession,
    status: Annotated[set[Status], Query()] = set(),
    overdue: bool | None = None,
):
    return requests.list_all_requests(session, user, status, overdue)


@router.get("/projects/{project_id}/requests", response_model=list[RequestDetails])
def list_requests(project_id: RecordId, user: CurrentUser, session: DbSession):
    return requests.list_requests(session, user, project_id)


@router.post("/projects/{project_id}/requests", status_code=201, response_model=RequestDetails)
def create_request(
    project_id: RecordId, new_request: NewRequest, user: CurrentUser, session: DbSession
):
    return requests.create_request(session, user, project_id, new_request)


@router.get("/requests/{request_id}", response_model=RequestDetails)
def read_request(request_id: RecordId, user: CurrentUser, session: DbSession):
    return requests.read_request(session, user, request_id)


@router.patch("/requests/{request_id}", response_model=RequestDetails)
def change_request(
    request_id: RecordId, changes: RequestChanges, user: CurrentUser, session: DbSession
):
    return requests.change_request(session, user, request_id, changes)


@router.delete("/requests/{request_id}", status_code=204)
def delete_request(request_id: RecordId, user: CurrentUser, session: DbSession):
    requests.delete_request(session, user, request_id)
