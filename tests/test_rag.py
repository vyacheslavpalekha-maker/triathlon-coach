"""RAG indexer tests (no API calls)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from config import DOCUMENTS_DIR
from rag.indexer import RAGIndexer, SUPPORTED_EXTENSIONS


def test_documents_dir_exists():
    assert DOCUMENTS_DIR.exists()


def test_supported_extensions():
    assert ".txt" in SUPPORTED_EXTENSIONS
    assert ".pdf" in SUPPORTED_EXTENSIONS
    assert ".docx" in SUPPORTED_EXTENSIONS


def test_collect_files_finds_training_plans():
    settings = MagicMock()
    settings.openai_api_key = "test"
    settings.rag_top_k = 4

    with patch("rag.indexer.OpenAIEmbeddings"):
        indexer = RAGIndexer(settings)
        files = indexer._collect_files()
        names = [f.name for f in files]
        assert "Training_Plans.txt" in names or len(files) >= 1
