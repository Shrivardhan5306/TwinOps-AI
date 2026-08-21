from neo4j import GraphDatabase, exceptions
from app.core.config import settings
from app.core.logging import logger

try:
    driver = GraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
    )
except Exception as e:
    logger.warning(f"Failed to create Neo4j driver: {str(e)}")
    driver = None


def verify_connection() -> str:
    if not driver:
        return "Neo4j Driver Unavailable"
    try:
        with driver.session() as session:
            result = session.run("RETURN 'Neo4j Connected' AS message")
            single = result.single()
            return single["message"] if single else "Neo4j Connected"
    except Exception as e:
        logger.warning(f"Neo4j connection verification failed: {str(e)}")
        return "Neo4j Connection Failed"


def close_connection():
    global driver
    if driver:
        try:
            driver.close()
            logger.info("Neo4j driver closed successfully.")
        except Exception as e:
            logger.warning(f"Error closing Neo4j driver: {str(e)}")
