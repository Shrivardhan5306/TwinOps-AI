from unittest.mock import patch, MagicMock
from app.knowledge_graph.connection import verify_connection
from app.knowledge_graph.queries import sync_twin_node, sync_twin_relationship


def test_verify_connection_fallback():
    with patch("app.knowledge_graph.connection.driver", None):
        msg = verify_connection()
        assert "Unavailable" in msg or "Failed" in msg


def test_sync_twin_node_mock():
    with patch("app.knowledge_graph.queries.driver") as mock_driver:
        mock_session = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session

        twin_dict = {
            "id": 1,
            "resource_id": "i-123456",
            "cloud_account_id": 10,
            "provider": "aws",
            "resource_type": "ec2_instance",
            "name": "web-server",
            "region": "us-east-1",
            "status": "running",
            "is_mock": True,
            "updated_at": "2026-08-21T00:00:00"
        }

        success = sync_twin_node(twin_dict)
        assert success is True
        mock_session.run.assert_called_once()
        args, _ = mock_session.run.call_args
        query_str, params = args[0], args[1]
        assert "MERGE (t:DigitalTwin {id: $twin_id})" in query_str
        assert params["twin_id"] == "1"


def test_sync_twin_relationship_mock():
    with patch("app.knowledge_graph.queries.driver") as mock_driver:
        mock_session = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session

        rel_dict = {
            "id": 1,
            "source_twin_id": 1,
            "target_twin_id": 2,
            "relationship_type": "runs_in"
        }

        success = sync_twin_relationship(rel_dict)
        assert success is True
        mock_session.run.assert_called_once()
        args, _ = mock_session.run.call_args
        query_str, params = args[0], args[1]
        assert "MERGE (src)-[r:RUNS_IN]->(tgt)" in query_str
        assert params["source_id"] == "1"
        assert params["target_id"] == "2"
