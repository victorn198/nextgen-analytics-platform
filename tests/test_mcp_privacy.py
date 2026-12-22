"""Public errors and security events should describe outcomes, not include private input."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from mcp_tools import mcp_server_fastapi as api


MARKER = "synthetic-private-field-82d7"


@pytest.fixture
def client(monkeypatch):
    # Normal authenticated request, using only a synthetic local test token.
    token = "synthetic-local-test-token"
    monkeypatch.setattr(api, "MCP_TOKEN", token)
    with TestClient(api.app, headers={"Authorization": f"Bearer {token}"}) as test_client:
        yield test_client


def check_private_error(response, caplog, status, expected_detail, expected_event):
    assert response.status_code == status
    assert response.json()["detail"] == expected_detail
    assert MARKER not in response.text
    assert MARKER not in caplog.text
    if expected_event:
        assert expected_event in caplog.messages


def test_rejection_logs_only_the_policy_decision(client, monkeypatch, caplog):
    connect = MagicMock()
    monkeypatch.setattr(api, "connect_postgres_from_env", connect)
    response = client.post("/execute_sql", json={"sql": f"not a query: {MARKER}"})
    check_private_error(response, caplog, 400, "Only read-only queries (SELECT/CTE) are allowed.",
                        "SQL request rejected by read-only policy")
    connect.assert_not_called()


def test_database_connection_details_stay_private(client, monkeypatch, caplog):
    connect = MagicMock(side_effect=RuntimeError(f"driver detail: {MARKER}"))
    monkeypatch.setattr(api, "connect_postgres_from_env", connect)
    response = client.post("/execute_sql", json={"sql": "SELECT 1"})
    check_private_error(response, caplog, 500, "Unable to connect to PostgreSQL.",
                        "PostgreSQL connection failed")


@pytest.mark.parametrize(("error", "status", "detail", "event"), [
    (RuntimeError, 500, "Internal query execution error.", "SQL request execution failed"),
    (api.psycopg2.errors.QueryCanceled, 408, "Query exceeded time limit.", None),
    (api.psycopg2.errors.ReadOnlySqlTransaction, 400, "Only read-only queries are allowed.", None),
])
def test_driver_errors_do_not_echo_sql_or_diagnostics(
    client, monkeypatch, caplog, error, status, detail, event
):
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.execute.side_effect = [None, None, error(f"driver detail: {MARKER}")]
    monkeypatch.setattr(api, "connect_postgres_from_env", lambda: connection)
    response = client.post("/execute_sql", json={"sql": "SELECT 1"})
    check_private_error(response, caplog, status, detail, event)
    connection.close.assert_called_once()


def test_cleanup_does_not_mask_the_query_result_or_disclose_details(client, monkeypatch, caplog):
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.execute.side_effect = [None, None, api.psycopg2.errors.QueryCanceled(MARKER)]
    connection.close.side_effect = RuntimeError(MARKER)
    monkeypatch.setattr(api, "connect_postgres_from_env", lambda: connection)
    response = client.post("/execute_sql", json={"sql": "SELECT 1"})
    check_private_error(response, caplog, 408, "Query exceeded time limit.",
                        "PostgreSQL connection cleanup failed")
