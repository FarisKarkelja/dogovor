"""Errors that the services raise, each with a message for the user.

The shared handler in main.py turns them into an answer with a status code.
"""


class WrongLogin(Exception):
    pass


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class TooManyAttempts(Exception):
    pass
