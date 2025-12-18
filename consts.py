INDEX_NAME = "langchain-rag-index"

# Ingestion defaults (must preserve current behavior as closely as possible)
DEFAULT_BASE_URL = "https://python.langchain.com/"

# The previous ingestion pipeline had no explicit crawl limit.
# We choose a sane default to keep ingestion bounded while still indexing a meaningful set of pages.
DEFAULT_MAX_RESOURCES = 100

# Document chunking
CHUNK_SIZE = 4000
CHUNK_OVERLAP = 200

# Pinecone upsert batching (matches current ingestion call)
UPSERT_BATCH_SIZE = 500
