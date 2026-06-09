"""RAG retrieval and context building."""

import logging

from rag.indexer import RAGIndexer

logger = logging.getLogger("triathlon_coach.rag")


class RAGRetriever:
    def __init__(self, indexer: RAGIndexer) -> None:
        self.indexer = indexer

    async def get_context(self, query: str) -> tuple[str, list[str]]:
        retriever = self.indexer.get_retriever()
        if retriever is None:
            return "", []

        try:
            docs = retriever.invoke(query)
        except Exception:
            logger.exception("RAG retrieval failed")
            return "", []

        if not docs:
            return "", []

        sources: list[str] = []
        parts: list[str] = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "unknown")
            if source not in sources:
                sources.append(source)
            parts.append(f"[Источник: {source}]\n{doc.page_content}")

        context = "\n\n---\n\n".join(parts)
        return context, sources
