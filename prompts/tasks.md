# Implementation Tasks Checklist (mark as you go)

This checklist is derived from `prompts/plan.md` and the current repo structure.

Conventions:

- Use `[x]` when a task is complete.
- Prefer the **smallest** change that satisfies acceptance criteria.
- Keep defaults matching current behavior unless specified.

---

## 0) Pre-flight (understand the current behavior)

1. [x] Confirm current ingestion behavior and hardcoding locations
   1. [x] Verify `ingestion.py` hardcodes `"https://python.langchain.com/"` in `tavily_crawl.invoke(...)`
   2. [x] Verify chunking is hardcoded (`chunk_size=4000`, `chunk_overlap=200`)
   3. [x] Verify ingestion imports `vectorstore` from `backend.core` and calls `vectorstore.aadd_documents(...)`
   4. [x] Verify `backend/core.py` creates a module-level `vectorstore` with Pinecone → fallback to Chroma on any exception
   5. [x] Verify `main.py` does not expose ingestion controls in UI (chat-only)
   6. [x] Confirm environment variables expected from `README.md`: `OPENAI_API_KEY`, `PINECONE_API_KEY`, `TAVILY_API_KEY`

2. [x] Decide defaults and write them down (must preserve current behavior)
   1. [x] Choose `DEFAULT_MAX_RESOURCES` (recommended: `50` or `100`)
   2. [x] Confirm chunk defaults should remain `4000` / `200`
   3. [x] Confirm upsert batch default should remain `500` (matches current ingestion call)

---

## 1) Centralize configuration constants (`consts.py`)

1. [x] Add new constants (keep `INDEX_NAME` unchanged)
   1. [x] Edit `consts.py`
   2. [x] Add:
      1. [x] `DEFAULT_BASE_URL = "https://python.langchain.com/"`
      2. [x] `DEFAULT_MAX_RESOURCES = 100`
      3. [x] `CHUNK_SIZE = 4000`
      4. [x] `CHUNK_OVERLAP = 200`
      5. [x] `UPSERT_BATCH_SIZE = 500`
   3. [ ] (Optional) Allow environment overrides (only if it matches repo style)
      1. [ ] Example: `DEFAULT_MAX_RESOURCES = int(os.getenv("MAX_RESOURCES_DEFAULT", "50"))`

2. [x] Acceptance checks
   1. [x] No secrets in code
   2. [x] Defaults match existing behavior

---

## 2) Add a vectorstore factory + enforce Pinecone for ingestion (`backend/core.py`)

1. [x] Implement a `get_vectorstore(require_pinecone: bool)` factory
   1. [x] Edit `backend/core.py`
   2. [x] Keep `embeddings = OpenAIEmbeddings(...)` unchanged unless required
   3. [x] Add `get_vectorstore(*, require_pinecone: bool) -> Any`
      1. [x] Try to import `langchain_pinecone.PineconeVectorStore`
      2. [x] If import/config fails:
         1. [x] If `require_pinecone=True`, raise `RuntimeError` with actionable guidance
            - [x] Mention Pinecone package mismatch (`pinecone` vs `pinecone-client`) if relevant
            - [x] Mention missing `PINECONE_API_KEY` / index name problems
         2. [x] Else return `Chroma(persist_directory="chroma_db", ...)` fallback

2. [x] Preserve chat retrieval behavior
   1. [x] Update module-level `vectorstore = get_vectorstore(require_pinecone=False)` (or equivalent)
   2. [x] Confirm `run_llm()` and `run_llm2()` still use a retriever from that vectorstore

3. [x] Acceptance checks
   1. [x] Ingestion path can request Pinecone and fail fast when misconfigured
   2. [x] Chat can still run with Pinecone when configured; fallback behavior remains explicit

---

## 3) Refactor ingestion into a callable API (`ingestion.py`)

1. [x] Create callable ingestion functions
   1. [x] Edit `ingestion.py`
   2. [x] Add:
      1. [x] `async def ingest_async(base_url: str, max_resources: int) -> dict`
      2. [x] `def ingest(base_url: str, max_resources: int) -> dict` (sync wrapper for Streamlit)

2. [x] Add input validation (fail with user-friendly messages)
   1. [x] Validate `base_url`:
      1. [x] Non-empty
      2. [x] Starts with `http://` or `https://`
      3. [x] Raise `ValueError("...")` with an actionable message
   2. [x] Validate `max_resources`:
      1. [x] Is an integer
      2. [x] `>= 1`
      3. [x] Raise `ValueError("...")`

3. [x] Make crawling configurable
   1. [x] Replace hardcoded Tavily crawl URL with `base_url`
   2. [x] Apply crawl limit by slicing results:
      1. [x] Iterate `res["results"][:max_resources]`
      2. [x] Confirm summary stats reflect *limited* count

4. [x] Make chunking configurable via `consts.py`
   1. [x] Import `CHUNK_SIZE`, `CHUNK_OVERLAP` from `consts.py`
   2. [x] Use them in `RecursiveCharacterTextSplitter(...)`
   3. [x] Ensure existing logging mentions the configured values

5. [x] Ensure ingestion uses Pinecone (no silent fallback)
   1. [x] Remove `from backend.core import vectorstore` usage in ingestion
   2. [x] Import `get_vectorstore` from `backend.core`
   3. [x] Instantiate `vectorstore = get_vectorstore(require_pinecone=True)` inside ingestion

6. [x] Make ingestion repeatable (idempotent-ish) with deterministic IDs
   1. [x] Decide ID strategy (recommended)
      1. [x] `doc_id = sha1(source_url)`
      2. [x] For each chunk, compute `chunk_id = sha1(source_url + ":" + chunk_index + ":" + sha1(chunk_text))`
   2. [x] Generate `ids` list aligned 1:1 with chunk documents
   3. [x] Upsert using `vectorstore.aadd_documents(chunks, ids=ids)` if supported
   4. [x] If the vectorstore wrapper does not support `ids`, document the limitation and ensure ingestion still completes

7. [x] Keep / improve stage logging
   1. [x] Start
   2. [x] Crawl complete
   3. [x] Split complete
   4. [x] Upsert complete
   5. [x] Finish + summary dict returned

8. [x] Update the CLI entrypoint
   1. [x] Keep `python ingestion.py` working
   2. [x] (Optional) Add `argparse` flags:
      1. [x] `--base-url`
      2. [x] `--max-resources`
      3. [x] Use `DEFAULT_BASE_URL` / `DEFAULT_MAX_RESOURCES` when args omitted

9. [x] Acceptance checks
   1. [x] No hardcoded `https://python.langchain.com/` remains in ingestion logic
   2. [x] Ingestion fails fast with clear error if Pinecone is missing/misconfigured
   3. [x] Ingestion respects `max_resources`
   4. [x] Documents are chunked before upserting

---

## 4) Add a backend entrypoint to run ingestion (`backend/core.py`)

1. [x] Add `run_ingestion(base_url: str, max_resources: int) -> dict`
   1. [x] Implement in `backend/core.py`
   2. [x] Lazily import ingestion inside the function (avoid heavy imports at module import time)
   3. [x] Call `ingestion.ingest(base_url=..., max_resources=...)`

2. [x] Define error policy for UI
   1. [x] Let `ValueError` bubble up unchanged (UI shows validation messages)
   2. [x] Catch Tavily/Pinecone/network exceptions and rethrow `RuntimeError` with short actionable message

3. [x] Acceptance checks
   1. [x] `run_ingestion` is callable from Streamlit
   2. [x] Errors are user-displayable

---

## 5) Update Streamlit UI to collect inputs and trigger ingestion (`main.py`)

1. [x] Add ingestion controls (recommended: in sidebar)
   1. [x] Import defaults from `consts.py`:
      1. [x] `DEFAULT_BASE_URL`
      2. [x] `DEFAULT_MAX_RESOURCES`
   2. [x] Add text input:
      1. [x] Label `Documentation base URL`
      2. [x] Default `DEFAULT_BASE_URL`
   3. [x] Add number input:
      1. [x] Label `Max resources to crawl`
      2. [x] Default `DEFAULT_MAX_RESOURCES`
      3. [x] Min value `1`
   4. [x] Add button `Ingest documentation`

2. [x] Wire UI to backend
   1. [x] Import `run_ingestion` from `backend.core` (or access via existing import style)
   2. [x] On click:
      1. [x] Show `st.spinner("...")`
      2. [x] Call `run_ingestion(base_url, max_resources)`
      3. [x] On success, display `st.success(...)` + summary values
      4. [x] On `ValueError`/`RuntimeError`, display `st.error(...)` with the message

3. [x] Preserve existing chat behavior
   1. [x] Ensure `run_llm2(...)` flow remains unchanged
   2. [x] Ensure ingestion controls do not break page layout or form submission

4. [x] Acceptance checks
   1. [x] User can input a URL + max resources
   2. [x] Ingestion runs with user-supplied values
   3. [x] UI shows clear success/failure feedback

---

## 6) Documentation updates (`README.md`) (recommended)

1. [x] Document new ingestion UI controls
   1. [x] Describe `Documentation base URL` + default
   2. [x] Describe `Max resources to crawl` + default

2. [x] Document config behavior and required env vars
   1. [x] Confirm `.env` requires: `PINECONE_API_KEY`, `OPENAI_API_KEY`, `TAVILY_API_KEY`
   2. [x] Mention Pinecone index name location: `consts.py` → `INDEX_NAME`
   3. [x] Mention Pinecone SDK note (`pinecone` vs `pinecone-client`) if still applicable

3. [ ] (Optional) Document env overrides for defaults/chunking if implemented

---

## 7) Manual verification checklist (end-to-end)

1. [ ] Verify environment setup
   1. [ ] `.env` contains:
      1. [ ] `PINECONE_API_KEY=...`
      2. [ ] `OPENAI_API_KEY=...`
      3. [ ] `TAVILY_API_KEY=...`
   2. [ ] `consts.py` `INDEX_NAME` matches an existing Pinecone index

2. [ ] Run Streamlit
   1. [ ] `pipenv run streamlit run main.py`

3. [ ] Ingest with defaults
   1. [ ] Click `Ingest documentation`
   2. [ ] Confirm success message
   3. [ ] Confirm summary counts are reasonable (docs crawled, chunks created, batches/vectors upserted)

4. [ ] Ingest with custom parameters
   1. [ ] Set URL to a different docs site
   2. [ ] Set `Max resources to crawl` to `3`
   3. [ ] Ingest and confirm only ~3 pages are processed

5. [ ] Repeat ingestion (idempotency)
   1. [ ] Run ingestion again with same settings
   2. [ ] Confirm no crash
   3. [ ] Confirm upsert-like behavior (no index creation errors; duplicates minimized if IDs supported)

6. [ ] Chat sanity check
   1. [ ] Ask a question in chat
   2. [ ] Confirm response returns with sources

---

## 8) Troubleshooting messages to surface (UI-facing)

1. [x] Missing Tavily key
   1. [x] If `TAVILY_API_KEY` missing, ingestion should fail with: `TAVILY_API_KEY is required for crawling`

2. [x] Missing Pinecone key / invalid index
   1. [x] If `PINECONE_API_KEY` missing, ingestion should fail with: `PINECONE_API_KEY is required for vector storage`
   2. [x] If index not found, show message indicating `INDEX_NAME` must exist in Pinecone

3. [x] Pinecone SDK mismatch
   1. [x] If the environment has `pinecone-client` instead of `pinecone`, fail fast and instruct to install the correct package

4. [x] Invalid URL / invalid max resources
   1. [x] Show validation errors without stack traces
