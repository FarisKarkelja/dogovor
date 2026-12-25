from fastapi import APIRouter

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.clients import ClientChanges, ClientDetails, NewClient
from app.schemas.fields import RecordId
from app.services import clients
from app.services.ownership import find_client

router = APIRouter(prefix="/api/clients")


@router.get("", response_model=list[ClientDetails])
def list_clients(user: CurrentUser, session: DbSession):
    return clients.list_clients(session, user)


@router.post("", status_code=201, response_model=ClientDetails)
def create_client(new_client: NewClient, user: CurrentUser, session: DbSession):
    return clients.create_client(session, user, new_client)


@router.get("/{client_id}", response_model=ClientDetails)
def read_client(client_id: RecordId, user: CurrentUser, session: DbSession):
    return find_client(session, user, client_id)


@router.patch("/{client_id}", response_model=ClientDetails)
def change_client(
    client_id: RecordId, changes: ClientChanges, user: CurrentUser, session: DbSession
):
    return clients.change_client(session, user, client_id, changes)


@router.delete("/{client_id}", status_code=204)
def delete_client(client_id: RecordId, user: CurrentUser, session: DbSession):
    clients.delete_client(session, user, client_id)
