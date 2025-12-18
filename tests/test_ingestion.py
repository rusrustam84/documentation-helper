import os

import pytest


# Ensure OpenAI classes can be instantiated during module imports.
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("PINECONE_API_KEY", "test")


def test_validate_ingestion_args_rejects_empty_url():
    import ingestion

    with pytest.raises(ValueError, match="base URL"):
        ingestion.ingest(base_url="", max_resources=1)


def test_validate_ingestion_args_rejects_non_http_scheme():
    import ingestion

    with pytest.raises(ValueError, match=r"http:// or https://"):
        ingestion.ingest(base_url="ftp://example.com", max_resources=1)


def test_validate_ingestion_args_rejects_invalid_max_resources():
    import ingestion

    with pytest.raises(ValueError, match=r">= 1"):
        ingestion.ingest(base_url="https://example.com", max_resources=0)


def test_make_deterministic_chunk_ids_is_stable():
    from langchain_core.documents import Document

    import ingestion

    chunks = [
        Document(page_content="hello", metadata={"source": "https://example.com/a"}),
        Document(page_content="world", metadata={"source": "https://example.com/a"}),
    ]

    ids1 = ingestion.make_deterministic_chunk_ids(chunks)
    ids2 = ingestion.make_deterministic_chunk_ids(chunks)

    assert ids1 == ids2
    assert len(ids1) == len(chunks)
    assert len(set(ids1)) == len(chunks)


def test_ingest_requires_tavily_key(monkeypatch):
    import ingestion

    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match=r"TAVILY_API_KEY is required for crawling"):
        ingestion.ingest(base_url="https://example.com", max_resources=1)


def test_get_vectorstore_fail_fast_when_required(monkeypatch):
    import backend.core as core

    real_import_module = core.importlib.import_module

    def _import_module(name: str):
        if name == "langchain_pinecone":
            raise ImportError("langchain_pinecone not available")
        return real_import_module(name)

    monkeypatch.setattr(core.importlib, "import_module", _import_module)

    with pytest.raises(RuntimeError, match="Pinecone vector store is required"):
        core.get_vectorstore(require_pinecone=True)


def test_get_vectorstore_falls_back_when_not_required(monkeypatch):
    import backend.core as core

    real_import_module = core.importlib.import_module

    def _import_module(name: str):
        if name == "langchain_pinecone":
            raise ImportError("langchain_pinecone not available")
        return real_import_module(name)

    monkeypatch.setattr(core.importlib, "import_module", _import_module)

    vs = core.get_vectorstore(require_pinecone=False)
    assert hasattr(vs, "as_retriever")


def test_get_vectorstore_errors_when_pinecone_client_installed(monkeypatch):
    import backend.core as core

    monkeypatch.setattr(
        core,
        "_is_dist_installed",
        lambda name: True if name == "pinecone-client" else False,
    )

    with pytest.raises(RuntimeError, match=r"pinecone-client"):
        core.get_vectorstore(require_pinecone=True)


def test_get_vectorstore_calls_pinecone_sdk_preflight(monkeypatch):
    import backend.core as core

    monkeypatch.setattr(core, "_is_dist_installed", lambda _name: False)
    monkeypatch.setattr(core, "_validate_pinecone_sdk", lambda: (_ for _ in ()).throw(RuntimeError("sdk broken")))

    with pytest.raises(RuntimeError, match=r"sdk broken"):
        core.get_vectorstore(require_pinecone=True)
