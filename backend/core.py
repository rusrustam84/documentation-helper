from operator import itemgetter
from typing import Any, Dict, List, Optional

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

# Prefer Pinecone, but gracefully fall back to local Chroma if the Pinecone SDK is misinstalled.
try:
    from langchain_pinecone import PineconeVectorStore

    vectorstore = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)
except Exception:
    # Common case: legacy `pinecone-client` package is installed and raises on import.
    vectorstore = Chroma(persist_directory="chroma_db", embedding_function=embeddings)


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
