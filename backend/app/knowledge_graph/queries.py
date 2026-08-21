from typing import List, Dict, Any, Optional
from app.knowledge_graph.connection import driver
from app.core.logging import logger

RELATIONSHIP_CYPHER_MAP = {
    "runs_in": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:RUNS_IN]->(tgt) RETURN count(r)",
    "belongs_to": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:BELONGS_TO]->(tgt) RETURN count(r)",
    "uses": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:USES]->(tgt) RETURN count(r)",
    "attached_to": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:ATTACHED_TO]->(tgt) RETURN count(r)",
    "contains": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:CONTAINS]->(tgt) RETURN count(r)",
    "depends_on": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:DEPENDS_ON]->(tgt) RETURN count(r)",
    "connected_to": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:CONNECTED_TO]->(tgt) RETURN count(r)",
    "hosted_on": "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:HOSTED_ON]->(tgt) RETURN count(r)",
}

DEFAULT_REL_CYPHER = "MATCH (src:DigitalTwin {id: $source_id}), (tgt:DigitalTwin {id: $target_id}) MERGE (src)-[r:RELATED_TO]->(tgt) RETURN count(r)"


def init_neo4j_constraints() -> bool:
    """
    Safely creates uniqueness constraints in Neo4j using IF NOT EXISTS.
    """
    if not driver:
        return False

    constraints = [
        "CREATE CONSTRAINT twin_id_unique IF NOT EXISTS FOR (t:DigitalTwin) REQUIRE t.id IS UNIQUE",
        "CREATE CONSTRAINT account_id_unique IF NOT EXISTS FOR (c:CloudAccount) REQUIRE c.id IS UNIQUE",
        "CREATE CONSTRAINT resource_id_unique IF NOT EXISTS FOR (r:Resource) REQUIRE r.id IS UNIQUE"
    ]

    try:
        with driver.session() as session:
            for stmt in constraints:
                session.run(stmt)
        return True
    except Exception as e:
        logger.warning(f"Failed to create Neo4j constraints: {str(e)}")
        return False


def sync_cloud_account_node(account_dict: Dict[str, Any]) -> bool:
    """
    MERGE CloudAccount node in Neo4j safely without storing credentials.
    """
    if not driver:
        return False

    query = """
    MERGE (c:CloudAccount {id: $account_id})
    SET c.provider = $provider,
        c.name = $name,
        c.account_identifier = $account_identifier
    """
    params = {
        "account_id": str(account_dict["id"]),
        "provider": account_dict["provider"],
        "name": account_dict["account_name"],
        "account_identifier": account_dict["account_id"]
    }

    try:
        with driver.session() as session:
            session.run(query, params)
        return True
    except Exception as e:
        logger.warning(f"Failed to sync CloudAccount node {account_dict.get('id')}: {str(e)}")
        return False


def sync_resource_node(resource_dict: Dict[str, Any]) -> bool:
    """
    MERGE Resource node in Neo4j.
    """
    if not driver:
        return False

    query = """
    MERGE (r:Resource {id: $res_db_id})
    SET r.resource_id = $resource_id,
        r.provider = $provider,
        r.resource_type = $resource_type,
        r.name = $name,
        r.region = $region
    """
    params = {
        "res_db_id": str(resource_dict["id"]),
        "resource_id": resource_dict["resource_id"],
        "provider": resource_dict["provider"],
        "resource_type": resource_dict["resource_type"],
        "name": resource_dict["name"],
        "region": resource_dict.get("region") or ""
    }

    try:
        with driver.session() as session:
            session.run(query, params)
        return True
    except Exception as e:
        logger.warning(f"Failed to sync Resource node {resource_dict.get('id')}: {str(e)}")
        return False


def sync_owns_relationship(account_id: int, twin_id: int) -> bool:
    """
    MERGE (CloudAccount)-[:OWNS]->(DigitalTwin)
    """
    if not driver:
        return False

    query = """
    MATCH (c:CloudAccount {id: $account_id}), (t:DigitalTwin {id: $twin_id})
    MERGE (c)-[r:OWNS]->(t)
    """
    params = {
        "account_id": str(account_id),
        "twin_id": str(twin_id)
    }

    try:
        with driver.session() as session:
            session.run(query, params)
        return True
    except Exception as e:
        logger.warning(f"Failed to sync OWNS relationship ({account_id} -> {twin_id}): {str(e)}")
        return False


def sync_represents_relationship(twin_id: int, resource_db_id: int) -> bool:
    """
    MERGE (DigitalTwin)-[:REPRESENTS]->(Resource)
    """
    if not driver:
        return False

    query = """
    MATCH (t:DigitalTwin {id: $twin_id}), (r:Resource {id: $res_db_id})
    MERGE (t)-[rel:REPRESENTS]->(r)
    """
    params = {
        "twin_id": str(twin_id),
        "res_db_id": str(resource_db_id)
    }

    try:
        with driver.session() as session:
            session.run(query, params)
        return True
    except Exception as e:
        logger.warning(f"Failed to sync REPRESENTS relationship ({twin_id} -> {resource_db_id}): {str(e)}")
        return False


def sync_twin_node(twin_dict: Dict[str, Any]) -> bool:
    """
    Syncs a single DigitalTwin record to Neo4j using parameterized Cypher queries.
    """
    if not driver:
        return False

    query = """
    MERGE (t:DigitalTwin {id: $twin_id})
    SET t.resource_id = $resource_id,
        t.cloud_account_id = $cloud_account_id,
        t.provider = $provider,
        t.resource_type = $resource_type,
        t.name = $name,
        t.region = $region,
        t.status = $status,
        t.is_mock = $is_mock,
        t.updated_at = $updated_at
    """
    params = {
        "twin_id": str(twin_dict["id"]),
        "resource_id": twin_dict["resource_id"],
        "cloud_account_id": str(twin_dict["cloud_account_id"]),
        "provider": twin_dict["provider"],
        "resource_type": twin_dict["resource_type"],
        "name": twin_dict["name"],
        "region": twin_dict.get("region") or "",
        "status": twin_dict.get("status") or "",
        "is_mock": twin_dict.get("is_mock", False),
        "updated_at": str(twin_dict.get("updated_at") or "")
    }

    try:
        with driver.session() as session:
            session.run(query, params)
        return True
    except Exception as e:
        logger.warning(f"Failed to sync DigitalTwin node {twin_dict.get('id')} to Neo4j: {str(e)}")
        return False


def sync_twin_relationship(rel_dict: Dict[str, Any]) -> bool:
    """
    Syncs a single DigitalTwinRelationship record to Neo4j using parameterized Cypher queries.
    """
    if not driver:
        return False

    rel_type = rel_dict.get("relationship_type", "").lower()
    cypher_stmt = RELATIONSHIP_CYPHER_MAP.get(rel_type, DEFAULT_REL_CYPHER)

    params = {
        "source_id": str(rel_dict["source_twin_id"]),
        "target_id": str(rel_dict["target_twin_id"])
    }

    try:
        with driver.session() as session:
            session.run(cypher_stmt, params)
        return True
    except Exception as e:
        logger.warning(f"Failed to sync DigitalTwin relationship {rel_dict.get('id')} to Neo4j: {str(e)}")
        return False


def query_account_graph(
    account_id: int,
    provider: Optional[str] = None,
    region: Optional[str] = None,
    resource_type: Optional[str] = None,
    status: Optional[str] = None
) -> Optional[Dict[str, List[Dict[str, Any]]]]:
    """
    Queries Neo4j for nodes and relationships associated with a CloudAccount.
    """
    if not driver:
        return None

    query = """
    MATCH (c:CloudAccount {id: $account_id})-[:OWNS]->(t:DigitalTwin)
    WHERE ($provider IS NULL OR t.provider = $provider)
      AND ($region IS NULL OR t.region = $region)
      AND ($resource_type IS NULL OR t.resource_type = $resource_type)
      AND ($status IS NULL OR t.status = $status)
    OPTIONAL MATCH (t)-[r]->(other:DigitalTwin)
    RETURN t, r, other, c
    """
    params = {
        "account_id": str(account_id),
        "provider": provider.lower() if provider else None,
        "region": region,
        "resource_type": resource_type,
        "status": status
    }

    nodes_map: Dict[str, Dict[str, Any]] = {}
    edges_list: List[Dict[str, Any]] = []

    try:
        with driver.session() as session:
            result = session.run(query, params)
            for record in result:
                t = record.get("t")
                if t is not None:
                    twin_node_id = f"twin-{t['id']}"
                    if twin_node_id not in nodes_map:
                        nodes_map[twin_node_id] = {
                            "id": twin_node_id,
                            "label": "DigitalTwin",
                            "twin_id": int(t["id"]),
                            "resource_id": t.get("resource_id", ""),
                            "resource_type": t.get("resource_type", ""),
                            "name": t.get("name", ""),
                            "provider": t.get("provider", ""),
                            "region": t.get("region", ""),
                            "status": t.get("status", ""),
                            "is_mock": t.get("is_mock", False)
                        }

                other = record.get("other")
                r = record.get("r")
                if other is not None and r is not None:
                    other_node_id = f"twin-{other['id']}"
                    if other_node_id not in nodes_map:
                        nodes_map[other_node_id] = {
                            "id": other_node_id,
                            "label": "DigitalTwin",
                            "twin_id": int(other["id"]),
                            "resource_id": other.get("resource_id", ""),
                            "resource_type": other.get("resource_type", ""),
                            "name": other.get("name", ""),
                            "provider": other.get("provider", ""),
                            "region": other.get("region", ""),
                            "status": other.get("status", ""),
                            "is_mock": other.get("is_mock", False)
                        }

                    rel_type = getattr(r, "type", None) or (r[1] if isinstance(r, (list, tuple)) else str(r))
                    edge_obj = {
                        "source": f"twin-{t['id']}",
                        "target": other_node_id,
                        "relationship": str(rel_type).upper()
                    }
                    if edge_obj not in edges_list:
                        edges_list.append(edge_obj)

        return {"nodes": list(nodes_map.values()), "edges": edges_list}
    except Exception as e:
        logger.warning(f"Neo4j account graph query failed: {str(e)}")
        return None
