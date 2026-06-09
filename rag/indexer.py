"""Document indexing and vector store management."""

import hashlib
import logging
import shutil
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings

from config import CHROMA_DIR, DOCUMENTS_DIR, Settings

logger = logging.getLogger("triathlon_coach.rag")

SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".docx"}


def _file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _load_manifest() -> dict[str, str]:
    manifest_path = CHROMA_DIR / "manifest.txt"
    if not manifest_path.exists():
        return {}
    result: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if "|" in line:
            name, digest = line.split("|", 1)
            result[name] = digest
    return result


def _save_manifest(manifest: dict[str, str]) -> None:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    lines = [f"{name}|{digest}" for name, digest in sorted(manifest.items())]
    (CHROMA_DIR / "manifest.txt").write_text("\n".join(lines), encoding="utf-8")


def _load_document(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return TextLoader(str(path), encoding="utf-8").load()
    if suffix == ".pdf":
        return PyPDFLoader(str(path)).load()
    if suffix == ".docx":
        return Docx2txtLoader(str(path)).load()
    return []


class RAGIndexer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.embeddings = OpenAIEmbeddings(api_key=settings.openai_api_key)
        self.vectorstore: Chroma | None = None
        self.document_count = 0
        self.chunk_count = 0

    def _collect_files(self) -> list[Path]:
        if not DOCUMENTS_DIR.exists():
            DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
            return []
        return sorted(
            p for p in DOCUMENTS_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        )

    def needs_reindex(self) -> bool:
        files = self._collect_files()
        if not files:
            return False
        manifest = _load_manifest()
        if not manifest or not CHROMA_DIR.exists():
            return True
        for path in files:
            if manifest.get(path.name) != _file_hash(path):
                return True
        return False

    def build_index(self, force: bool = False) -> None:
        files = self._collect_files()
        if not files:
            logger.warning("No documents found in %s", DOCUMENTS_DIR)
            self.vectorstore = None
            self.document_count = 0
            self.chunk_count = 0
            return

        manifest = _load_manifest()
        current_hashes = {p.name: _file_hash(p) for p in files}

        if not force and manifest == current_hashes and (CHROMA_DIR / "chroma.sqlite3").exists():
            logger.info("Using existing vector index")
            self.vectorstore = Chroma(
                persist_directory=str(CHROMA_DIR),
                embedding_function=self.embeddings,
            )
            self.document_count = len(files)
            self.chunk_count = self.vectorstore._collection.count()
            return

        if force and CHROMA_DIR.exists():
            shutil.rmtree(CHROMA_DIR)

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

        all_chunks = []
        for path in files:
            try:
                docs = _load_document(path)
                for doc in docs:
                    doc.metadata["source"] = path.name
                chunks = splitter.split_documents(docs)
                all_chunks.extend(chunks)
                logger.info("Loaded %s: %d chunks", path.name, len(chunks))
            except Exception:
                logger.exception("Failed to load %s", path.name)

        if not all_chunks:
            logger.error("No chunks indexed")
            return

        CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        self.vectorstore = Chroma.from_documents(
            documents=all_chunks,
            embedding=self.embeddings,
            persist_directory=str(CHROMA_DIR),
        )
        _save_manifest(current_hashes)
        self.document_count = len(files)
        self.chunk_count = len(all_chunks)
        logger.info("Indexed %d documents, %d chunks", self.document_count, self.chunk_count)

    def get_retriever(self, top_k: int | None = None):
        if self.vectorstore is None:
            self.build_index()
        if self.vectorstore is None:
            return None
        k = top_k or self.settings.rag_top_k
        return self.vectorstore.as_retriever(search_kwargs={"k": k})

    def get_stats(self) -> dict[str, int | str]:
        return {
            "documents": self.document_count,
            "chunks": self.chunk_count,
            "documents_dir": str(DOCUMENTS_DIR),
        }
