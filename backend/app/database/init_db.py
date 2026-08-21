from app.database.connection import engine, Base
from app.models.cloud_account import CloudAccount
from app.models.resource import Resource
from app.models.digital_twin import DigitalTwin, DigitalTwinRelationship
from app.models.decision import DecisionRecord


def init_db():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()
