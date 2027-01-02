from fastapi import APIRouter

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.ask import AnswerDetails, Question
from app.services.ask import answer_question

router = APIRouter(prefix="/api/ask")


@router.post("", response_model=AnswerDetails)
def ask(question: Question, user: CurrentUser, session: DbSession):
    return answer_question(session, user, question.question)
