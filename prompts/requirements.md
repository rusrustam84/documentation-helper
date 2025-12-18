# Requirements

## 1. Overview
The `documentation-helper` project currently crawls and ingests documentation from a hardcoded base URL (`https://python.langchain.com/`) using Tavily, with ingestion logic implemented in `ingestion.py` and a Streamlit UI implemented via `main.py` and backend logic in `backend/core.py`.

This change set must make the crawl base URL and the number of resources to crawl configurable from the Streamlit UI, propagate those values through the app layers, and update ingestion to (1) store embeddings/documents in Pinecone and (2) split documents into smaller chunks before storage.

## 2. Goals
1. Replace the hardcoded crawl URL with a user-provided URL coming from the Streamlit UI.
2. Make the number of resources/pages to crawl configurable from the Streamlit UI.
3. Propagate both inputs through `main.py` → `backend/core.py` → `ingestion.py`.
4. Store ingested data in the Pinecone vector database (instead of a local store).
5. Split documents into smaller chunks using a document splitter before embedding/storage.

## 3. Scope
### In scope
- Streamlit UI changes to accept:
  - Base URL to crawl.
  - Max number of resources/pages to crawl.
- Backend changes to pass these values as explicit arguments.
- Ingestion changes to:
  - Use Pinecone as the vector store.
  - Split documents into chunks before embedding/storage.

### Out of scope (unless already present and trivial to enable)
- Redesigning the overall app flow or UX beyond adding the needed inputs.
- Adding multi-tenant/index-per-user support.
- Implementing authentication/authorization.

## 4. Functional Requirements

### 4.1 UI (Streamlit) requirements
1. The UI must provide a text input for the crawl base URL.
   - Label example: `Documentation base URL`.
   - Default value should be the current hardcoded value (`https://python.langchain.com/`) to preserve existing behavior.
2. The UI must provide a numeric input for the maximum number of resources/pages to crawl.
   - Label example: `Max resources to crawl`.
   - Must restrict to a reasonable range (e.g., min `1`).
   - Must have a default value that preserves existing behavior (use the current implicit/default limit if one exists; otherwise define one).
3. When the user triggers ingestion (button/action), the UI must call into the backend with:
   - `base_url` (string)
   - `max_resources` (int)
4. The UI must show user-facing feedback:
   - Validation errors (invalid URL / missing Pinecone config).
   - Ingestion progress / completion / failure message.

### 4.2 Backend orchestration (`backend/core.py`) requirements
1. Backend entrypoints used by `main.py` must accept `base_url` and `max_resources` as parameters.
2. Backend must forward these parameters to ingestion logic without relying on hardcoded constants.
3. Backend must handle and bubble up errors in a way the UI can display (exceptions or structured return values).

### 4.3 Ingestion (`ingestion.py`) requirements
1. The crawl target must be configurable via an argument (e.g., `base_url`).
2. The crawl limit must be configurable via an argument (e.g., `max_resources`).
3. The ingestion process must:
   - Crawl/collect raw documents from the target site using Tavily (existing behavior).
   - Convert crawled content into `Document` objects (or the project’s current document representation).
   - Split documents into chunks using a document splitter before embeddings/vector store insert.
4. The vector store must be Pinecone:
   - Data must be written to a Pinecone index.
   - The implementation must use the project’s existing configuration approach (`.env` / environment variables / `consts.py`) where applicable.
5. Chunking requirements:
   - Chunk size and overlap must be explicitly configured (constants or environment variables are acceptable).
   - The splitter choice should align with the libraries already used in the project (e.g., LangChain text splitters).
6. The ingestion process must be repeatable:
   - Re-running ingestion should not crash due to existing index/namespace; it should either upsert or handle duplicates gracefully, consistent with Pinecone usage.

## 5. Configuration Requirements
1. Pinecone configuration must be supplied via environment variables and/or existing config modules.
2. Required Pinecone settings (names may vary by SDK/version, but must be documented/used consistently):
   - API key
   - Environment/region (if applicable)
   - Index name
   - Namespace (optional but recommended)
3. If configuration is missing or invalid, the application must:
   - Fail fast with a clear error message.
   - Show a user-friendly message in the Streamlit UI.

## 6. Validation & Error Handling
1. URL validation:
   - The base URL must be non-empty.
   - It must be a valid HTTP/HTTPS URL.
2. Max resources validation:
   - Must be an integer ≥ 1.
3. Network/API failures:
   - Tavily errors and Pinecone errors must be caught and surfaced clearly.
4. Logging:
   - Ingestion should log key stages: start, crawl complete, split complete, upsert complete, finish.

## 7. Acceptance Criteria
1. User can change the crawl base URL in the Streamlit UI and ingestion targets the provided URL.
2. User can change the max number of resources to crawl in the Streamlit UI and ingestion respects the limit.
3. No code path relies on the hardcoded `https://python.langchain.com/` URL for ingestion.
4. Ingestion stores vectors/documents in Pinecone.
5. Documents are split into chunks before being embedded/stored.
6. Existing default behavior is preserved when the user does not change inputs (defaults match previous behavior).
7. Errors (invalid URL, missing Pinecone configuration, API failures) are displayed in the UI with actionable messages.

## 8. Implementation Checklist (Step-by-step)
1. Identify the current hardcoded URL and crawl limit in `ingestion.py`.
2. Refactor ingestion API to accept:
   - `base_url: str`
   - `max_resources: int`
3. Update `backend/core.py` to accept and forward these parameters.
4. Update `main.py` Streamlit UI:
   - Add URL input with default `https://python.langchain.com/`.
   - Add numeric input for max resources.
   - Pass both values to the backend call.
5. Integrate Pinecone vector store:
   - Read Pinecone config from environment.
   - Initialize Pinecone client/index.
   - Upsert embeddings/chunks.
6. Add document splitting:
   - Choose splitter.
   - Configure chunk size/overlap.
   - Split prior to embedding/upsert.
7. Verify end-to-end flow:
   - Run the app.
   - Ingest with default settings.
   - Ingest with a different URL and different max resource count.
8. Update README (optional but recommended) with required env vars and how to run.
