# Technical Implementation Plan (LLM-Friendly)

This document is a step-by-step technical plan for implementing the requirements in `prompts/requirements.md` for the `documentation-helper` repo.

## 0) Goal (What must change)

1. Make the crawl base URL configurable from the Streamlit UI (default: `https://python.langchain.com/`).
2. Make the maximum number of resources/pages to crawl configurable from the Streamlit UI.
3. Propagate both values through `main.py` → `backend/core.py` → `ingestion.py`.
4. Ensure ingestion stores vectors/documents in Pinecone.
5. Ensure ingestion chunks documents before embedding/storage.

## 1) Repo reality check (What exists today)

### Current entry points

- `main.py`
  - Streamlit chat UI.
  - Calls `backend.core.run_llm2(query=..., chat_history=...)`.
  - Does **not** expose ingestion controls in the UI yet.

- `backend/core.py`
  - Builds embeddings via `OpenAIEmbeddings`.
  - Creates `vectorstore` at import time:
    - Tries `langchain_pinecone.PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)`.
    - Falls back to local `Chroma(persist_directory="chroma_db", ...)` on any exception.
  - Exposes `run_llm()` and `run_llm2()` for chat retrieval.

- `ingestion.py`
  - Async pipeline that uses Tavily (`TavilyCrawl`) to crawl.
  - **Hardcodes** crawl URL: `https://python.langchain.com/`.
  - Chunks docs using `RecursiveCharacterTextSplitter(chunk_size=4000, chunk_overlap=200)`.
  - Indexes using `vectorstore` imported from `backend.core` and calls `await vectorstore.aadd_documents(...)`.

- `consts.py`
  - Defines only `INDEX_NAME = "langchain-rag-index"`.

### Env vars documented in `README.md`

- `PINECONE_API_KEY`
- `OPENAI_API_KEY`
- `TAVILY_API_KEY`

## 2) Design decisions (Make these explicit before coding)

### 2.1 Configuration contract

Keep existing behavior by default:

- Default crawl base URL: `https://python.langchain.com/`
- Default max resources: pick a sane default that preserves current behavior.
  - Because `ingestion.py` currently crawls without an explicit limit, define a default (example: `50` or `100`) and document it.

Add explicit constants (or env overrides) for:

- `DEFAULT_BASE_URL`
- `DEFAULT_MAX_RESOURCES`
- `CHUNK_SIZE`
- `CHUNK_OVERLAP`
- `UPSERT_BATCH_SIZE`

### 2.2 Pinecone “fail-fast” vs fallback

Requirement: ingestion must store in Pinecone.

Today `backend/core.py` silently falls back to Chroma if Pinecone import/config fails.

Implement this policy:

- For **chat retrieval**: fallback to Chroma is acceptable only if explicitly desired.
- For **ingestion**: Pinecone must be required; if Pinecone is unavailable/misconfigured, raise a clear error that the UI can display.

### 2.3 Repeatability (idempotent ingestion)

Requirement: rerunning ingestion should not crash and should behave like upsert.

Implement deterministic vector IDs for chunks so re-runs update/upsert the same vectors.

Example deterministic ID scheme:

- `doc_id = sha1(source_url)`
- `chunk_id = sha1(source_url + ":" + str(chunk_index) + ":" + sha1(chunk_text))`

Pass `ids=[...]` to `vectorstore.add_documents(...)` / `aadd_documents(...)` if supported.

## 3) Implementation steps (Do these in order)

### Step 1 — Add/centralize configuration constants

**Files to edit**:

- `consts.py`

**Add** (example names; keep code style consistent):

- `INDEX_NAME` stays.
- Add:
  - `DEFAULT_BASE_URL = "https://python.langchain.com/"`
  - `DEFAULT_MAX_RESOURCES = 50` (choose final default)
  - `CHUNK_SIZE = 4000`
  - `CHUNK_OVERLAP = 200`
  - `UPSERT_BATCH_SIZE = 500`

Optionally allow env overrides:

- `DEFAULT_MAX_RESOURCES = int(os.getenv("MAX_RESOURCES_DEFAULT", "50"))`
- Similar for chunking.

**Acceptance check**:

- All defaults match current behavior where possible.
- No secrets are placed in code.

### Step 2 — Create a Pinecone vectorstore factory (to control fallback)

**Files to edit**:

- `backend/core.py`

**Goal**:

- Stop relying on a single global `vectorstore` that silently chooses Chroma.
- Provide a function that can either:
  - require Pinecone and fail fast, OR
  - allow fallback (if desired for chat).

**Implementation sketch**:

1. Keep `embeddings = OpenAIEmbeddings(...)` as-is.
2. Add:

   - `def get_vectorstore(*, require_pinecone: bool) -> Any:`
     - Try to import `PineconeVectorStore`.
     - If import/config fails:
       - if `require_pinecone` is `True`: raise `RuntimeError` with actionable message.
       - else: return Chroma fallback.

3. Update existing `vectorstore = ...` usage:

   - For chat retrieval (`run_llm`, `run_llm2`), you may keep a module-level `vectorstore = get_vectorstore(require_pinecone=False)`.
   - For ingestion, call `get_vectorstore(require_pinecone=True)` from the ingestion path.

**Acceptance check**:

- A missing/misinstalled Pinecone SDK produces a clear error for ingestion.
- Chat retrieval still works with Pinecone when configured.

### Step 3 — Refactor ingestion into a callable API

**Files to edit**:

- `ingestion.py`

**Goal**:

- Replace the hardcoded URL and implicit limits.
- Provide a callable function used by UI/backend.

**Required API**:

- `async def ingest_async(base_url: str, max_resources: int) -> dict:`
  - Returns summary stats for UI display (e.g., docs crawled, chunks created, vectors upserted).

- `def ingest(base_url: str, max_resources: int) -> dict:`
  - Synchronous wrapper for Streamlit (calls the async function).

**Detailed changes**:

1. Add input validation:
   - `base_url` must be non-empty and `http://` or `https://`.
   - `max_resources` must be `>= 1`.
   - Raise `ValueError` with a user-friendly message.

2. Crawl using Tavily:
   - Replace:
     - `"url": "https://python.langchain.com/"`
   - With:
     - `"url": base_url`

3. Apply crawl limit:
   - TavilyCrawl returns `res["results"]`.
   - Convert only the first `max_resources` entries:
     - `for item in res["results"][:max_resources]: ...`

4. Chunking:
   - Replace hardcoded chunk settings with constants from `consts.py`.

5. Pinecone vectorstore:
   - Do **not** import `vectorstore` from `backend.core` directly.
   - Instead import `get_vectorstore` from `backend.core` and call:
     - `vectorstore = get_vectorstore(require_pinecone=True)`
   - This ensures ingestion fails fast if Pinecone is unavailable.

6. Deterministic IDs:
   - Generate `ids` aligned with chunks.
   - Use `aadd_documents(chunks, ids=ids)` if supported by the vectorstore implementation.
   - If the SDK wrapper does not accept `ids`, document the limitation and ensure ingestion still upserts (Pinecone usually upserts by ID; without IDs, duplicates may occur).

7. Keep logging stages:
   - start
   - crawl complete
   - split complete
   - upsert complete
   - finish

8. Update the CLI entrypoint:
   - Keep `if __name__ == "__main__": asyncio.run(...)` working.
   - Optional: add `argparse` to accept `--base-url` and `--max-resources` for local runs.

**Acceptance check**:

- No hardcoded `https://python.langchain.com/` remains in ingestion logic.
- Calling `ingest(base_url, max_resources)` performs crawl → chunk → upsert to Pinecone.

### Step 4 — Add backend entrypoint for ingestion

**Files to edit**:

- `backend/core.py`

**Goal**:

- Provide a backend-level function that the UI can call.

**Add**:

- `def run_ingestion(base_url: str, max_resources: int) -> dict:`
  - Imports `ingestion.ingest` lazily inside the function to avoid heavy imports at module import.
  - Returns ingestion summary dict.

**Error policy**:

- Let `ValueError` bubble up for validation errors (UI shows it).
- Catch and wrap Tavily/Pinecone exceptions into `RuntimeError` with a short, actionable message.

**Acceptance check**:

- `backend.core.run_ingestion(...)` can be invoked from Streamlit.

### Step 5 — Update Streamlit UI to collect inputs and trigger ingestion

**Files to edit**:

- `main.py`

**Goal**:

- Add UI controls and a button to run ingestion.
- Preserve existing default behavior.

**UI requirements mapping**:

1. Add a text input:
   - Label: `Documentation base URL`
   - Default: `DEFAULT_BASE_URL`

2. Add a number input:
   - Label: `Max resources to crawl`
   - Default: `DEFAULT_MAX_RESOURCES`
   - Min: `1`

3. Add an ingestion trigger:
   - Button: `Ingest documentation`

4. Display feedback:
   - Show validation errors.
   - Show progress spinner/status.
   - On success, show summary counts returned from backend.

**Implementation sketch**:

- In the sidebar (recommended), create an “Ingestion” section.
- On click:
  - Call `backend.core.run_ingestion(base_url, max_resources)`.
  - Use `st.spinner(...)` and `st.success(...)` / `st.error(...)`.

**Acceptance check**:

- User can input URL and max resources.
- Clicking ingest triggers the pipeline using those values.

### Step 6 — Documentation updates (optional but recommended)

**Files to edit**:

- `README.md`

**Add/Update**:

- Document the new UI inputs.
- Document defaults and optional env overrides for chunking and limits.
- Ensure Pinecone requirements are clear (index must exist; `INDEX_NAME` location).

## 4) Verification checklist (manual)

### 4.1 Environment setup

Ensure `.env` contains:

```env
PINECONE_API_KEY=...
OPENAI_API_KEY=...
TAVILY_API_KEY=...
```

Ensure `consts.py` `INDEX_NAME` matches an existing Pinecone index.

### 4.2 Run ingestion from UI

1. Start Streamlit:

```bash
pipenv run streamlit run main.py
```

2. In the UI sidebar:
   - Keep defaults and click `Ingest documentation`.
   - Confirm success message and summary counts.

3. Change inputs:
   - Set another documentation URL.
   - Set `Max resources to crawl` to a small number (e.g. `3`).
   - Click ingest; confirm only ~3 pages worth of documents are processed.

### 4.3 Re-run ingestion (repeatability)

- Click ingestion twice with same settings.
- Confirm:
  - It does not crash.
  - Upsert behavior is used (no “index already exists” failures).

## 5) Troubleshooting guidance (what errors to surface)

- Missing env vars:
  - If `TAVILY_API_KEY` missing: fail ingestion with message `TAVILY_API_KEY is required for crawling`.
  - If `PINECONE_API_KEY` missing: fail ingestion with message `PINECONE_API_KEY is required for vector storage`.
  - If `OPENAI_API_KEY` missing: embeddings/LLM calls will fail; surface a clear message.

- Pinecone SDK mismatch:
  - If `pinecone-client` is installed instead of `pinecone`, the import may fail.
  - For ingestion, fail fast and instruct to install the correct package.

- Tavily failures:
  - Network errors, rate limits, or invalid URLs should surface as user-facing errors.
