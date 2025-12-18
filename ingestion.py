import argparse
import asyncio
import hashlib
import os
import ssl
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

from urllib.parse import urlparse

import certifi
from dotenv import load_dotenv
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Silence known non-fatal `langchain_tavily` warnings about pydantic field names
warnings.filterwarnings(
    "ignore",
    message='Field name "output_schema" in "TavilyResearch" shadows an attribute in parent "BaseTool"',
    category=UserWarning,
    module=r"langchain_tavily\..*",
)
warnings.filterwarnings(
    "ignore",
    message='Field name "stream" in "TavilyResearch" shadows an attribute in parent "BaseTool"',
    category=UserWarning,
    module=r"langchain_tavily\..*",
)
from langchain_tavily import TavilyCrawl, TavilyExtract, TavilyMap

from backend.core import get_vectorstore
from consts import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RESOURCES,
    UPSERT_BATCH_SIZE,
)
from logger import (Colors, log_error, log_header, log_info, log_success, log_warning)

load_dotenv()

# Configure SSL to use certifi certificates
ssl.create_default_context(cafile=certifi.where())
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

tavily_extract = TavilyExtract()
tavily_map = TavilyMap(max_depth=5, max_breadth=20, max_pages=1000)
tavily_crawl = TavilyCrawl()


def _validate_ingestion_args(base_url: str, max_resources: int) -> Tuple[str, int]:
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("Documentation base URL must be a non-empty string.")

    base_url = base_url.strip()
    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Documentation base URL must start with http:// or https://")

    if not isinstance(max_resources, int):
        raise ValueError("Max resources to crawl must be an integer.")
    if max_resources < 1:
        raise ValueError("Max resources to crawl must be >= 1.")

    return base_url, max_resources


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def make_deterministic_chunk_ids(chunks: Sequence[Document]) -> List[str]:
    """Generate deterministic IDs for chunks to make ingestion repeatable.

    IDs are based on the chunk source URL + chunk index + chunk content hash.
    """

    ids: List[str] = []
    for i, chunk in enumerate(chunks):
        source_url = (chunk.metadata or {}).get("source") or ""
        chunk_text = chunk.page_content or ""
        ids.append(_sha1(f"{source_url}:{i}:{_sha1(chunk_text)}"))
    return ids


async def index_documents_async(
    *,
    vectorstore: Any,
    documents: List[Document],
    ids: Optional[Sequence[str]] = None,
    batch_size: int = UPSERT_BATCH_SIZE,
) -> Dict[str, Any]:
    """Process documents in batches asynchronously."""

    log_header("VECTOR STORAGE PHASE")
    log_info(
        f"📚 VectorStore Indexing: Preparing to add {len(documents)} documents to vector store",
        Colors.DARKCYAN,
    )

    # Create batches
    batches = [documents[i : i + batch_size] for i in range(0, len(documents), batch_size)]

    log_info(
        f"📦 VectorStore Indexing: Split into {len(batches)} batches of {batch_size} documents each"
    )

    # Process all batches concurrently
    async def add_batch(batch: List[Document], batch_num: int):
        try:
            batch_ids = None
            if ids is not None:
                start = (batch_num - 1) * batch_size
                batch_ids = ids[start : start + len(batch)]

            try:
                if batch_ids is None:
                    await vectorstore.aadd_documents(batch)
                else:
                    await vectorstore.aadd_documents(batch, ids=list(batch_ids))
            except TypeError:
                # Some vectorstore wrappers may not support passing `ids=`.
                log_warning(
                    "VectorStore Indexing: Vectorstore does not support `ids=`; proceeding without deterministic IDs."
                )
                await vectorstore.aadd_documents(batch)

            log_success(
                f"VectorStore Indexing: Successfully added batch {batch_num}/{len(batches)} ({len(batch)} documents)"
            )
        except Exception as e:
            log_error(f"VectorStore Indexing: Failed to add batch {batch_num} - {e}")
            return False
        return True

    # Process batches concurrently
    tasks = [add_batch(batch, i + 1) for i, batch in enumerate(batches)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Count successful batches
    successful = sum(1 for result in results if result is True)

    if successful == len(batches):
        log_success(
            f"VectorStore Indexing: All batches processed successfully! ({successful}/{len(batches)})"
        )
    else:
        log_warning(
            f"VectorStore Indexing: Processed {successful}/{len(batches)} batches successfully"
        )

    return {
        "batches_total": len(batches),
        "batches_succeeded": successful,
    }


async def ingest_async(base_url: str, max_resources: int) -> Dict[str, Any]:
    """Crawl + chunk + upsert documentation into Pinecone."""

    base_url, max_resources = _validate_ingestion_args(base_url=base_url, max_resources=max_resources)

    if not os.getenv("TAVILY_API_KEY"):
        raise RuntimeError("TAVILY_API_KEY is required for crawling")

    # Enforce Pinecone for ingestion (no silent fallback).
    vectorstore = get_vectorstore(require_pinecone=True)

    log_header("DOCUMENTATION INGESTION PIPELINE")

    log_info(
        f"🗺️  TavilyCrawl: Starting crawl (base_url={base_url}, max_resources={max_resources})",
        Colors.PURPLE,
    )
    # Crawl the documentation site

    res = tavily_crawl.invoke(
        {"url": base_url, "max_depth": 5, "extract_depth": "advanced"}
    )

    crawl_results = (res or {}).get("results", [])
    limited_results = crawl_results[:max_resources]

    # Convert Tavily crawl results to LangChain Document objects
    all_docs = []
    for tavily_crawl_result_item in limited_results:
        url = tavily_crawl_result_item.get("url")
        raw_content = tavily_crawl_result_item.get("raw_content")
        if not url or not raw_content:
            continue

        log_info(f"TavilyCrawl: Successfully crawled {url} from documentation site")
        all_docs.append(Document(page_content=raw_content, metadata={"source": url}))

    log_success(
        f"TavilyCrawl: Crawl complete (results={len(crawl_results)}, used={len(all_docs)})"
    )

    # Split documents into chunks
    log_header("DOCUMENT CHUNKING PHASE")
    log_info(
        f"✂️  Text Splitter: Processing {len(all_docs)} documents with {CHUNK_SIZE} chunk size and {CHUNK_OVERLAP} overlap",
        Colors.YELLOW,
    )
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = text_splitter.split_documents(all_docs)
    log_success(
        f"Text Splitter: Created {len(chunks)} chunks from {len(all_docs)} documents"
    )

    ids = make_deterministic_chunk_ids(chunks)

    # Process documents asynchronously
    index_result = await index_documents_async(
        vectorstore=vectorstore,
        documents=chunks,
        ids=ids,
        batch_size=UPSERT_BATCH_SIZE,
    )

    log_header("PIPELINE COMPLETE")
    log_success("🎉 Documentation ingestion pipeline finished successfully!")
    log_info("📊 Summary:", Colors.BOLD)
    log_info(f"   • Base URL: {base_url}")
    log_info(f"   • Max resources: {max_resources}")
    log_info(f"   • Documents extracted: {len(all_docs)}")
    log_info(f"   • Chunks created: {len(chunks)}")
    log_info(
        f"   • Batches: {index_result['batches_succeeded']}/{index_result['batches_total']}"
    )

    return {
        "base_url": base_url,
        "max_resources": max_resources,
        "documents_crawled": len(all_docs),
        "chunks_created": len(chunks),
        **index_result,
    }


def ingest(base_url: str, max_resources: int) -> Dict[str, Any]:
    """Sync wrapper for Streamlit."""

    return asyncio.run(ingest_async(base_url=base_url, max_resources=max_resources))


def _parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crawl + ingest documentation into Pinecone")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--max-resources", type=int, default=DEFAULT_MAX_RESOURCES)
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    asyncio.run(ingest_async(base_url=args.base_url, max_resources=args.max_resources))