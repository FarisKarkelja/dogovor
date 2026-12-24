"""Add demo data to the database in DATABASE_URL. All people and companies are invented.

Running it again replaces the two demo users and everything under them.
Other users are not touched. Both demo users log in with DEMO_PASSWORD from backend/.env.
"""

from collections import Counter
from collections.abc import Callable
from datetime import date, timedelta

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import ENV_FILE
from app.database import engine
from app.models import Client, Note, Project, Request, Tag, User
from app.security import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH, hash_password

LEJLA = "lejla.demo@example.com"
MARKO = "marko.demo@example.com"


class DemoSettings(BaseSettings):
    """Not part of the app's settings, so the app starts without DEMO_PASSWORD."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True)

    demo_password: str = Field(
        min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH, repr=False
    )


def read_demo_password() -> str:
    try:
        return DemoSettings().demo_password
    except ValidationError:
        raise SystemExit(
            "DEMO_PASSWORD is missing or has the wrong length. Set it in backend/.env, with "
            f"{MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters. Nothing was changed."
        ) from None


def build_lejla(day: Callable[[int], date]) -> User:
    bug = Tag(name="Bug")
    design = Tag(name="Design")
    content = Tag(name="Content")
    seo = Tag(name="SEO")
    mobile = Tag(name="Mobile")

    return User(
        name="Lejla Demo",
        email=LEJLA,
        tags=[bug, design, content, seo, mobile],
        clients=[
            Client(
                name="Nina Novak",
                company="Blue Fig Bistro",
                email="nina.bistro@example.com",
                phone="+387 00 111 222",
                projects=[
                    Project(
                        name="Restaurant website",
                        description="New website with an online menu, opening hours and a contact page.",
                        requests=[
                            Request(
                                title="Navigation does not open on phones",
                                description="On some phones, tapping the navigation button does nothing. It must open on every screen size.",
                                status="open",
                                priority="high",
                                due_date=day(-4),
                                tags=[bug, mobile],
                            ),
                            Request(
                                title="Use the new logo and colors",
                                description="Replace the old logo on every page and use the dark blue from the new logo for buttons and links.",
                                status="done",
                                priority="medium",
                                due_date=day(-10),
                                tags=[design],
                            ),
                            Request(
                                title="Add a page about catering",
                                description="New page with the catering offer, three photos and a contact button. People should find it when they search for catering in the city.",
                                status="open",
                                priority="medium",
                                due_date=day(14),
                                tags=[content, seo],
                            ),
                        ],
                        notes=[
                            Note(
                                content="Agreed with Nina: the menu page shows lunch and dinner as two separate lists, with prices in euros. Nina sends the text, and I update the menu twice a year, in April and October. These two updates are included in the price.",
                                agreed_on=day(-30),
                            ),
                            Note(
                                content="Agreed with Nina: photos of the food are only on the home page, not in the menu. The restaurant hires and pays the photographer.",
                                agreed_on=day(-12),
                            ),
                        ],
                    ),
                    Project(
                        name="Table booking",
                        description="Online table booking, added to the restaurant website.",
                        requests=[
                            Request(
                                title="Make the booking form fit small screens",
                                description="The date and time fields are cut off on small phones. Put them below each other and make the button wider.",
                                status="in_progress",
                                priority="high",
                                due_date=day(6),
                                tags=[design, mobile],
                            ),
                            Request(
                                title="Booking email arrives twice",
                                description="Guests get the same confirmation email two times after they book a table. They should get it once.",
                                status="in_progress",
                                priority="high",
                                due_date=day(-3),
                                tags=[bug],
                            ),
                        ],
                        notes=[
                            Note(
                                content="Agreed with Nina: guests can book a table up to 30 days ahead, for at most 8 people. Larger groups must call the restaurant.",
                                agreed_on=day(-20),
                            ),
                        ],
                    ),
                ],
            ),
            Client(
                name="Harbor Dental Studio",
                email="office.dental@example.com",
                projects=[
                    Project(
                        name="Clinic website redesign",
                        description="New design for the existing website, with a separate page for each treatment.",
                        requests=[
                            Request(
                                title="Replace the old price list",
                                description="The price list on the website is from last year. Use the new one that the clinic sent by email.",
                                status="open",
                                priority="medium",
                                due_date=day(-8),
                                tags=[content],
                            ),
                            Request(
                                title="Add search descriptions to the treatment pages",
                                description="Each treatment page needs its own title and a short description for search results.",
                                status="open",
                                priority="low",
                                tags=[seo],
                            ),
                        ],
                        notes=[
                            Note(
                                content="Agreed with the clinic: the redesign includes six treatment pages. Each extra page costs 80 euros.",
                                agreed_on=day(-45),
                            ),
                            Note(
                                content="Agreed with the clinic: online appointments are not part of this project. Patients book by phone, and the phone number is at the top of every page.",
                                agreed_on=day(-7),
                            ),
                        ],
                    ),
                ],
            ),
            Client(
                name="Tom Wheeler",
                company="Two Wheels Bike Shop",
                phone="+387 00 333 444",
                projects=[
                    Project(
                        name="Online shop",
                        requests=[
                            Request(
                                title="Show delivery costs before checkout",
                                description="Customers see the delivery cost only on the last page. Show it in the cart, below the total.",
                                status="open",
                                priority="low",
                                due_date=day(21),
                            ),
                        ],
                        notes=[
                            Note(
                                content="Agreed with Tom: customers can pay by card or in cash on delivery. Delivery costs 5 euros, and it is free for orders over 100 euros.",
                                agreed_on=day(-16),
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )


def build_marko(day: Callable[[int], date]) -> User:
    bug = Tag(name="Bug")
    design = Tag(name="Design")

    return User(
        name="Marko Demo",
        email=MARKO,
        tags=[bug, design],
        clients=[
            Client(
                name="Iva Green",
                company="Green Step Yoga",
                email="iva.yoga@example.com",
                projects=[
                    Project(
                        name="Yoga studio website",
                        description="Website with the weekly class schedule and prices.",
                        requests=[
                            Request(
                                title="Wrong start time for the Monday class",
                                description="The schedule shows the Monday evening class at 18:00, but it starts at 19:00.",
                                status="open",
                                priority="high",
                                due_date=day(-5),
                                tags=[bug],
                            ),
                            Request(
                                title="Use larger photos on the home page",
                                description="Replace the small photos at the top of the home page with one large photo of the studio.",
                                status="in_progress",
                                priority="medium",
                                due_date=day(9),
                                tags=[design],
                            ),
                            Request(
                                title="Add a page about gift cards",
                                description="Short page that explains how to buy a gift card at the studio.",
                                status="done",
                                priority="low",
                            ),
                        ],
                        notes=[
                            Note(
                                content="Agreed with Iva: the schedule shows one week at a time. The studio changes the class times itself, with a simple form.",
                                agreed_on=day(-25),
                            ),
                            Note(
                                content="Agreed with Iva: the website is only in English for now. A second language would be a new project with its own price.",
                                agreed_on=day(-9),
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )


def seed(session: Session) -> Counter:
    """Replace the demo users, and return how many records were created in each table."""
    password = read_demo_password()  # first, so a wrong value stops the seed before any query

    session.execute(delete(User).where(User.email.in_([LEJLA, MARKO])))

    # Overdue is calculated with the database's date, so the demo dates use it too.
    today = session.scalar(select(func.current_date()))

    def day(offset: int) -> date:
        return today + timedelta(days=offset)

    users = [build_lejla(day), build_marko(day)]
    for user in users:
        user.password_hash = hash_password(password)
    session.add_all(users)

    created = Counter(record.__tablename__ for record in session.new)
    created["request_tags"] = sum(
        len(record.tags) for record in session.new if isinstance(record, Request)
    )
    session.flush()
    return created


def main() -> None:
    # One transaction: if anything fails, the old data stays as it was.
    with Session(engine) as session, session.begin():
        created = seed(session)

    print("Demo data created:")
    for table, count in sorted(created.items()):
        print(f"  {table}: {count}")


if __name__ == "__main__":
    main()
