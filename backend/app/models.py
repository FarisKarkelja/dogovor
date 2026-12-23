from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Identity, MetaData, String, Text, func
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
