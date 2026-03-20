"""
Tests for Chroma vector database manager.
"""
import os
import pytest
from scripts.chroma_manager import ChromaManager, ZhipuEmbeddingFunction


def test_zhipu_embedding_function():
    """Test Zhipu AI embedding function."""
    # Skip if API key not available
    api_key = os.getenv("ZHIPUAI_API_KEY")
    if not api_key:
        pytest.skip("ZHIPUAI_API_KEY not set")

    emb_fn = ZhipuEmbeddingFunction(api_key=api_key)

    # Test single text
    result = emb_fn(["test text"])
    assert len(result) == 1
    assert len(result[0]) > 0  # Vector should have dimensions

    # Test multiple texts
    result = emb_fn(["text 1", "text 2"])
    assert len(result) == 2


def test_chroma_manager_init(tmp_path):
    """Test ChromaManager initialization."""
    persist_dir = str(tmp_path / "chroma_test")

    manager = ChromaManager(persist_directory=persist_dir)
    assert manager.client is not None
    assert manager.persist_directory == persist_dir


def test_get_or_create_collection(tmp_path):
    """Test collection creation and retrieval."""
    persist_dir = str(tmp_path / "chroma_test")
    manager = ChromaManager(persist_directory=persist_dir)

    # Create collection
    collection = manager.get_or_create_collection("test_collection")
    assert collection is not None
    assert collection.name == "test_collection"

    # Get existing collection
    collection2 = manager.get_or_create_collection("test_collection")
    assert collection2.name == "test_collection"


def test_add_chunks(tmp_path):
    """Test adding chunks to collection."""
    persist_dir = str(tmp_path / "chroma_test")
    manager = ChromaManager(persist_directory=persist_dir)

    chunks = [
        {
            "id": "chunk_1",
            "text": "Test content 1",
            "metadata": {"source": "test", "page": 1}
        },
        {
            "id": "chunk_2",
            "text": "Test content 2",
            "metadata": {"source": "test", "page": 2}
        }
    ]

    count = manager.add_chunks("test_collection", chunks)
    assert count == 2

    # Verify chunks were added
    collection = manager.get_or_create_collection("test_collection")
    result = collection.get(ids=["chunk_1", "chunk_2"])
    assert len(result["ids"]) == 2


def test_query_similar(tmp_path):
    """Test similarity search."""
    persist_dir = str(tmp_path / "chroma_test")
    manager = ChromaManager(persist_directory=persist_dir)

    # Add test data
    chunks = [
        {
            "id": "chunk_1",
            "text": "Python programming language",
            "metadata": {"topic": "programming"}
        },
        {
            "id": "chunk_2",
            "text": "JavaScript web development",
            "metadata": {"topic": "web"}
        }
    ]
    manager.add_chunks("test_collection", chunks)

    # Query
    results = manager.query_similar(
        collection_name="test_collection",
        query_text="Python code",
        n_results=1
    )

    assert len(results["ids"][0]) == 1
    assert results["ids"][0][0] == "chunk_1"


def test_delete_collection(tmp_path):
    """Test collection deletion."""
    persist_dir = str(tmp_path / "chroma_test")
    manager = ChromaManager(persist_directory=persist_dir)

    # Create and delete collection
    manager.get_or_create_collection("test_collection")
    manager.delete_collection("test_collection")

    # Verify deletion
    collections = manager.list_collections()
    assert "test_collection" not in collections


def test_list_collections(tmp_path):
    """Test listing collections."""
    persist_dir = str(tmp_path / "chroma_test")
    manager = ChromaManager(persist_directory=persist_dir)

    # Create multiple collections
    manager.get_or_create_collection("collection_1")
    manager.get_or_create_collection("collection_2")

    collections = manager.list_collections()
    assert "collection_1" in collections
    assert "collection_2" in collections
