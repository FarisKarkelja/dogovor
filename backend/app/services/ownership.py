"""Every query for a freelancer's records starts here, so it finds only their own."""

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import Client, User
from app.services.errors import NotFound


def own_clients(user: User) -> Select[tuple[Client]]:
    return select(Client).where(Client.user_id == user.id)


def find_client(session: Session, user: User, client_id: int, lock: bool = False) -> Client:
    """Lock the client before changing or deleting it, so a second call waits for the first."""
    query = own_clients(user).where(Client.id == client_id)
    if lock:
        query = query.with_for_update(of=Client)
    client = session.scalar(query)
    if client is None:
        raise NotFound("Client not found.")
    return client
