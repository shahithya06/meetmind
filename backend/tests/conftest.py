import pytest
import anyio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import ActionItem, Meeting, TranscriptChunk, TranscriptSegment  # noqa: F401


class ApiClient:
    def request(self, method: str, url: str, **kwargs):
        async def send():
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
                return await client.request(method, url, **kwargs)
        return anyio.run(send)

    def get(self, url: str, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self.request("DELETE", url, **kwargs)


@pytest.fixture
def client():
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield ApiClient()
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def db_factory(client):
    del client  # Keep the test database alive while this fixture is in use.
    from app.db.session import get_db

    dependency = app.dependency_overrides[get_db]
    session_generator = dependency()
    session = next(session_generator)
    try:
        yield session
    finally:
        session.close()
        try:
            next(session_generator)
        except StopIteration:
            pass
