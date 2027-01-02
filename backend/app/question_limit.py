"""Limits the questions of each user on the Ask page, because all users share one free quota.

The questions are in memory, so the backend must run as one process.
"""

from threading import Lock
from time import monotonic  # does not change when the computer's time changes

MAX_QUESTIONS = 50
WINDOW_HOURS = 24

questions: dict[int, list[float]] = {}  # the times of the last questions for each user id
lock = Lock()  # FastAPI runs several questions at the same moment


def start_question(user_id: int) -> bool:
    """Count a question. Return False, without counting it, if there were too many."""
    with lock:
        now = monotonic()
        remove_old_questions(now)
        recent = questions.setdefault(user_id, [])
        if len(recent) >= MAX_QUESTIONS:
            return False
        recent.append(now)
        return True


def remove_old_questions(now: float) -> None:
    """Do this for all users, so the memory does not keep growing."""
    for user_id, times in list(questions.items()):
        recent = [time for time in times if now - time < WINDOW_HOURS * 60 * 60]
        if recent:
            questions[user_id] = recent
        else:
            del questions[user_id]
