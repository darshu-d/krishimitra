import os

import pytest

os.environ.setdefault("KM_LLM_PROVIDER", "offline")
os.environ.setdefault("KM_STORE", "memory")
os.environ.setdefault("KM_EMBEDDER", "hash")
os.environ.setdefault("KM_DATA_GOV_API_KEY", "test-key")

from app.config import get_settings  # noqa: E402
from app.mock_http import mock_client  # noqa: E402
from app.rag.index import get_retriever  # noqa: E402


@pytest.fixture(scope="session")
def settings():
    return get_settings()


@pytest.fixture(scope="session")
def retriever():
    return get_retriever()


@pytest.fixture
async def http():
    client = mock_client()
    yield client
    await client.aclose()
