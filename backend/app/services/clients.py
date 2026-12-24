from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Client, User
from app.schemas.clients import ClientChanges, ClientDetails, NewClient
from app.services.ownership import find_client, own_clients


def list_clients(session: Session, user: User) -> Sequence[Client]:
    query = own_clients(user).order_by(func.lower(Client.name), Client.id)
    return session.scalars(query).all()


def create_client(session: Session, user: User, new_client: NewClient) -> ClientDetails:
    client = Client(user_id=user.id, **new_client.model_dump())
    session.add(client)
    session.flush()  # the database sets the id and created_at
    return commit_and_answer(session, client)


def change_client(
    session: Session, user: User, client_id: int, changes: ClientChanges
) -> ClientDetails:
    client = find_client(session, user, client_id, lock=True)
    for field, value in changes.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
    return commit_and_answer(session, client)


def commit_and_answer(session: Session, client: Client) -> ClientDetails:
    # Read the answer first, because after the commit another call can delete the client.
    answer = ClientDetails.model_validate(client)
    session.commit()
    return answer


def delete_client(session: Session, user: User, client_id: int) -> None:
    session.delete(find_client(session, user, client_id, lock=True))
    session.commit()
