from datetime import date, datetime

from sqlalchemy import (
    ARRAY,
    REAL,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    String,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    # Fixed names, so migrations can refer to every constraint and index.
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
        }
    )


class IdAndTimestamps:
    """Columns that every table has, except request_tags."""

    # sort_order puts the id first and the timestamps last in the table.
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True, sort_order=-1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), sort_order=1
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), sort_order=1
    )


def not_blank(column: str) -> CheckConstraint:
    """The text has at least one visible character. NULL passes, so optional columns can use it."""
    return CheckConstraint(rf"{column} ~ '\S'", name=f"{column}_not_blank")


def lowercase(column: str) -> CheckConstraint:
    return CheckConstraint(f"{column} = lower({column})", name=f"{column}_lowercase")


def one_of(column: str, *values: str) -> CheckConstraint:
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_allowed")


# In every relationship to child records, passive_deletes leaves the deleting
# to ON DELETE CASCADE in the database, instead of loading the children first.


class User(IdAndTimestamps, Base):
    __tablename__ = "users"
    __table_args__ = (
        not_blank("name"),
        not_blank("email"),
        lowercase("email"),
        not_blank("password_hash"),
    )

    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    clients: Mapped[list["Client"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    tags: Mapped[list["Tag"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


class Client(IdAndTimestamps, Base):
    __tablename__ = "clients"
    __table_args__ = (
        not_blank("name"),
        not_blank("company"),
        not_blank("email"),
        lowercase("email"),
        not_blank("phone"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    company: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(50))

    user: Mapped["User"] = relationship(back_populates="clients")
    projects: Mapped[list["Project"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", passive_deletes=True
    )


class Project(IdAndTimestamps, Base):
    __tablename__ = "projects"
    __table_args__ = (
        not_blank("name"),
        not_blank("description"),
    )

    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)

    client: Mapped["Client"] = relationship(back_populates="projects")
    requests: Mapped[list["Request"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )
    notes: Mapped[list["Note"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )


# Links requests and tags, many-to-many. The database does not check that both
# belong to the same freelancer.
request_tags = Table(
    "request_tags",
    Base.metadata,
    Column("request_id", ForeignKey("requests.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True),
)


class Request(IdAndTimestamps, Base):
    """A change request from a client, not an HTTP request."""

    __tablename__ = "requests"
    __table_args__ = (
        not_blank("title"),
        not_blank("description"),
        one_of("status", "open", "in_progress", "done"),
        one_of("priority", "low", "medium", "high"),
    )

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default="open")
    priority: Mapped[str] = mapped_column(String(20), server_default="medium")
    due_date: Mapped[date | None]

    project: Mapped["Project"] = relationship(back_populates="requests")
    tags: Mapped[list["Tag"]] = relationship(
        secondary=request_tags, back_populates="requests", passive_deletes=True
    )


class Note(IdAndTimestamps, Base):
    __tablename__ = "notes"
    __table_args__ = (not_blank("content"),)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    content: Mapped[str] = mapped_column(Text)
    # The day the agreement was made, which can be earlier than created_at.
    agreed_on: Mapped[date] = mapped_column(server_default=func.current_date())

    project: Mapped["Project"] = relationship(back_populates="notes")


class Tag(IdAndTimestamps, Base):
    __tablename__ = "tags"
    __table_args__ = (
        not_blank("name"),
        # "Bug" and "bug" are the same tag. This index also covers user_id.
        Index("uq_tags_user_id_lower_name", "user_id", text("lower(name)"), unique=True),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50))

    user: Mapped["User"] = relationship(back_populates="tags")
    requests: Mapped[list["Request"]] = relationship(
        secondary=request_tags, back_populates="tags", passive_deletes=True
    )


class Embedding(IdAndTimestamps, Base):
    """The meaning of one note or request as numbers, for the search of the Ask page.

    Note and Request have no relationship back to it, so they never load or change it.
    """

    __tablename__ = "embeddings"
    __table_args__ = (
        CheckConstraint("num_nonnulls(note_id, request_id) = 1", name="exactly_one_record"),
        not_blank("fingerprint"),
    )

    # The index of each unique constraint also covers the foreign key.
    note_id: Mapped[int | None] = mapped_column(
        ForeignKey("notes.id", ondelete="CASCADE"), unique=True
    )
    request_id: Mapped[int | None] = mapped_column(
        ForeignKey("requests.id", ondelete="CASCADE"), unique=True
    )
    # A hash of what the vector was made from. If it is different now, the vector is outdated.
    fingerprint: Mapped[str] = mapped_column(String(64))
    vector: Mapped[list[float]] = mapped_column(ARRAY(REAL))

    note: Mapped["Note | None"] = relationship()
    request: Mapped["Request | None"] = relationship()
