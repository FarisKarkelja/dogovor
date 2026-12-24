"""Limits the failed logins for each email.

The attempts are in memory, so the backend must run as one process.
"""

from threading import Lock
from time import monotonic  # does not change when the computer's time changes

MAX_ATTEMPTS = 5
WINDOW_MINUTES = 15

attempts: dict[str, list[float]] = {}  # the times of the last attempts for each email
lock = Lock()  # FastAPI runs several logins at the same moment


def start_attempt(email: str) -> bool:
    """Count an attempt. Return False, without counting it, if there were too many."""
    with lock:
        now = monotonic()
        remove_old_attempts(now)
        recent = attempts.setdefault(email, [])
        if len(recent) >= MAX_ATTEMPTS:
            return False
        recent.append(now)
        return True


def remove_old_attempts(now: float) -> None:
    """Do this for all emails, so the memory does not keep growing."""
    for email, times in list(attempts.items()):
        recent = [time for time in times if now - time < WINDOW_MINUTES * 60]
        if recent:
            attempts[email] = recent
        else:
            del attempts[email]


def clear_attempts(email: str) -> None:
    with lock:
        attempts.pop(email, None)
