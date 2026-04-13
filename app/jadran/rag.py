from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_milvus import Milvus
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
import os
from .prompts import SYSTEM_PROMPT


def _get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        base_url=os.getenv("VLLM_URL", "http://localhost:11434") + "/v1",
        api_key="unused",
        model=os.getenv("VLLM_MODEL", "granite-3.3-8b-instruct"),
        temperature=0.1,
        max_tokens=1024,
    )


def _get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        base_url=os.getenv("EMBED_URL", "http://localhost:11434") + "/v1",
        api_key="unused",
        model=os.getenv("EMBED_MODEL", "nomic-embed-text"),
    )


def build_rag_chain(collection_name: str = "jadranair_policies"):
    """
    Build a RAG chain for the given Milvus collection.

    Collections available:
      jadranair_policies  — EU261, baggage rules, rebooking terms
      jadranair_faqs      — approved Q&A pairs
      jadranair_bookings  — anonymised booking records
    """
    llm = _get_llm()
    embeddings = _get_embeddings()

    vectorstore = Milvus(
        embedding_function=embeddings,
        collection_name=collection_name,
        connection_args={
            "host": os.getenv("MILVUS_HOST", "localhost"),
            "port": int(os.getenv("MILVUS_PORT", "19530")),
        },
    )
    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4},
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT + "\n\nRelevant context from Jadran Air documents:\n{context}"),
        ("human", "{question}"),
    ])

    def format_docs(docs):
        return "\n\n---\n\n".join(
            f"[Source: {doc.metadata.get('source_file', 'unknown')}]\n{doc.page_content}"
            for doc in docs
        )

    chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    return chain
