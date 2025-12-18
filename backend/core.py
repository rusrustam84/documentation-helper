from operator import itemgetter
from typing import Any, Dict, List, Optional

import importlib
import importlib.metadata as importlib_metadata
import os

from dotenv import load_dotenv

from langchain_chroma import Chroma
from langchain_classic.chains.combine_documents import \
    create_stuff_documents_chain
from langchain_classic.chains.history_aware_retriever import \
    create_history_aware_retriever
from langchain_classic.chains.retrieval import create_retrieval_chain
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from consts import INDEX_NAME

load_dotenv()

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small", show_progress_bar=True, chunk_size=50, retry_min_seconds=10
)


def _is_dist_installed(dist_name: str) -> bool:
    try:
        importlib_metadata.version(dist_name)
        return True
    except importlib_metadata.PackageNotFoundError:
        return False


def _validate_pinecone_sdk() -> None:
    """Ensure the official Pinecone SDK can be imported.

    We need this preflight because the legacy `pinecone-client` distribution can leave behind a
    `pinecone` module that raises on import, or uninstalling it can remove shared files and leave
    `pinecone` in a broken state.
    """

    try:
        # `langchain_pinecone` expects the v3+ SDK to export `Pinecone`.
        from pinecone import Pinecone  # noqa: F401
    except Exception as e:
        raise RuntimeError(
            "Pinecone vector store is required for ingestion, but the Pinecone SDK (`pinecone`) "
            "could not be imported correctly.\n"
            "Fix: remove any legacy `pinecone-client` install and reinstall `pinecone`.\n"
            "If you use pipenv, run:\n"
            "  - `pipenv run pip uninstall -y pinecone-client`\n"
            "  - `pipenv run pip install --force-reinstall pinecone`\n"
            "  - restart your shell/IDE (so it picks up the fixed environment)\n"
            f"Original error: {e.__class__.__name__}: {e}"
        ) from e

def get_vectorstore(*, require_pinecone: bool) -> Any:
    """Create a vectorstore.

    Policy:
    - Chat retrieval may fall back to local Chroma if Pinecone can't be initialized.
    - Ingestion must require Pinecone and fail fast with actionable guidance.
    """

    if require_pinecone and not os.getenv("PINECONE_API_KEY"):
        raise RuntimeError("PINECONE_API_KEY is required for vector storage")

    if require_pinecone and _is_dist_installed("pinecone-client"):
        raise RuntimeError(
            "Pinecone vector store is required for ingestion, but the legacy Pinecone package "
            "`pinecone-client` is installed. This breaks `import pinecone` (the SDK was renamed).\n"
            "Fix (pipenv):\n"
            "  - `pipenv run pip uninstall -y pinecone-client`\n"
            "  - `pipenv run pip install --force-reinstall pinecone`\n"
            "  - restart your shell/IDE\n"
            f"Then ensure the Pinecone index `{INDEX_NAME}` exists (see `consts.py`)."
        )

    if require_pinecone:
        _validate_pinecone_sdk()

    try:
        pinecone_module = importlib.import_module("langchain_pinecone")
        PineconeVectorStore = getattr(pinecone_module, "PineconeVectorStore")
        return PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)
    except Exception as e:
        if require_pinecone:
            raise RuntimeError(
                "Pinecone vector store is required for ingestion, but it could not be initialized.\n"
                "Troubleshooting:\n"
                "- Ensure the official Pinecone SDK `pinecone` is installed (not `pinecone-client`).\n"
                "- Ensure `PINECONE_API_KEY` is set in your environment/.env.\n"
                f"- Ensure the Pinecone index `{INDEX_NAME}` exists (see `consts.py`).\n"
                f"Original error: {e.__class__.__name__}: {e}"
            ) from e

        # Fallback: local Chroma for chat/dev.
        return Chroma(persist_directory="chroma_db", embedding_function=embeddings)


vectorstore = get_vectorstore(require_pinecone=False)


def run_llm(query: str, chat_history: Optional[List[Dict[str, Any]]] = None):
    if chat_history is None:
        chat_history = []
    chat = ChatOpenAI(verbose=True, temperature=0)

    rephrase_prompt = PromptTemplate.from_template(
        """Given the following conversation and a follow up question, rephrase the follow up question to be a standalone question.

Chat History:
{chat_history}

Follow Up Input: {input}

Standalone Question:"""
    )

    retrieval_qa_chat_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """Answer the user's question based solely on the context below.

<context>
{context}
</context>""",
            ),
            ("human", "{input}"),
        ]
    )

    stuff_documents_chain = create_stuff_documents_chain(chat, retrieval_qa_chat_prompt)

    history_aware_retriever = create_history_aware_retriever(
        llm=chat, retriever=vectorstore.as_retriever(), prompt=rephrase_prompt
    )
    qa = create_retrieval_chain(
        retriever=history_aware_retriever, combine_docs_chain=stuff_documents_chain
    )

    result = qa.invoke(input={"input": query, "chat_history": chat_history})
    return result


def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


def run_llm2(query: str, chat_history: Optional[List[Dict[str, Any]]] = None):
    if chat_history is None:
        chat_history = []
    chat = ChatOpenAI(model="gpt-4o-mini", verbose=True, temperature=0)

    # rephrase_prompt = hub.pull("langchain-ai/chat-langchain-rephrase")

    # retrieval_qa_chat_prompt = hub.pull("langchain-ai/retrieval-qa-chat")

    rephrase_prompt = PromptTemplate.from_template(
        """Given the following conversation and a follow up question, rephrase the follow up question to be a standalone question.

Chat History:
{chat_history}

Follow Up Input: {input}

Standalone Question:"""
    )

    retrieval_qa_chat_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """Answer the user's question based solely on the context below.

<context>
{context}
</context>""",
            ),
            ("human", "{input}"),
        ]
    )

    query_from_input = itemgetter("input")

    retrieve_docs_chain = query_from_input | vectorstore.as_retriever()

    rag_chain = (
        {
            "context": retrieve_docs_chain | format_docs,
            "input": query_from_input,
        }
        | retrieval_qa_chat_prompt
        | chat
        | StrOutputParser()
    )

    chain = RunnablePassthrough.assign(context=retrieve_docs_chain).assign(
        answer=rag_chain
    )

    result = chain.invoke({"input": query, "chat_history": chat_history})
    return result


def run_ingestion(base_url: str, max_resources: int) -> Dict[str, Any]:
    """Backend entrypoint for Streamlit to run ingestion."""

    try:
        # Lazy import to avoid Tavily + ingestion imports at module import time.
        from ingestion import ingest

        return ingest(base_url=base_url, max_resources=max_resources)
    except ValueError:
        # Validation errors are user-facing; let Streamlit show them verbatim.
        raise
    except RuntimeError:
        # Ingestion already provides actionable RuntimeErrors (e.g., Pinecone required).
        raise
    except Exception as e:
        raise RuntimeError(
            "Ingestion failed. Check that `TAVILY_API_KEY`, `OPENAI_API_KEY`, and `PINECONE_API_KEY` are set, "
            "and that the configured Pinecone index exists. "
            f"Original error: {e.__class__.__name__}: {e}"
        ) from e
