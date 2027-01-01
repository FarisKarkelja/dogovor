"""Tests for the embeddings of notes and requests.

The rules of the table are in test_table_rules.py, and deleting is in test_deletes.py.
"""

import pytest

from records import new_embedding
from test_ownership import ROUTES, save_records
from test_requests import sent_queries

RECORD_ROUTES = [
    (method, path)
    for method, path in ROUTES
    if path.startswith(("/api/clients", "/api/projects", "/api/requests", "/api/notes"))
]


@pytest.mark.parametrize(("method", "path"), RECORD_ROUTES)
def test_work_with_records_sends_no_query_for_embeddings(me, session, freelancer, method, path):
    ids = save_records(session, freelancer)
    session.add(new_embedding(note_id=ids["note_id"]))
    session.add(new_embedding(request_id=ids["request_id"]))
    session.commit()

    with sent_queries() as queries:
        response = me.request(method, path.format(**ids), json=ROUTES[method, path])

    assert response.is_success
    assert queries
    assert not [query for query in queries if "embeddings" in query]
