from app.database.connection import engine, Base

# Import models so SQLAlchemy knows about them
from app.models.cloud_account import CloudAccount


def init_db():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()
