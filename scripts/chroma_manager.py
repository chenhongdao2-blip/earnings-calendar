"""
Chroma vector database manager for earnings documents.

This module provides a simple interface to ChromaDB with Zhipu AI embeddings
for storing and retrieving document chunks.
"""
import os
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions


class ZhipuEmbeddingFunction:
    """Custom embedding function using Zhipu AI."""

    def __init__(self, api_key: str):
        """
        Initialize Zhipu AI embedding function.

        Args:
            api_key: Zhipu AI API key
        """
        from zhipuai import ZhipuAI
        self.client = ZhipuAI(api_key=api_key)

    def __call__(self, input: List[str]) -> List[List[float]]:
        """
        Generate embeddings for input texts.

        Args:
            input: List of text strings to embed

        Returns:
            List of embedding vectors
        """
        response = self.client.embeddings.create(
            model="embedding-3",
            input=input
        )
        return [item.embedding for item in response.data]


class ChromaManager:
    """Manager for Chroma vector database operations."""

    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        Initialize ChromaDB client.

        Args:
            persist_directory: Directory to persist the database
        """
        self.persist_directory = persist_directory

        # Initialize Chroma client with persistence
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Setup embedding function
        api_key = os.getenv("ZHIPUAI_API_KEY")
        if api_key:
            self.embedding_function = ZhipuEmbeddingFunction(api_key=api_key)
        else:
            # Fallback to default embedding function
            self.embedding_function = embedding_functions.DefaultEmbeddingFunction()

    def get_or_create_collection(self, collection_name: str):
        """
        Get or create a collection.

        Args:
            collection_name: Name of the collection

        Returns:
            Collection object
        """
        collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_function
        )
        return collection

    def add_chunks(
        self,
        collection_name: str,
        chunks: List[Dict[str, Any]]
    ) -> int:
        """
        Add document chunks to a collection.

        Args:
            collection_name: Name of the collection
            chunks: List of chunks, each containing:
                - id: Unique identifier
                - text: Text content
                - metadata: Optional metadata dict

        Returns:
            Number of chunks added
        """
        collection = self.get_or_create_collection(collection_name)

        ids = [chunk["id"] for chunk in chunks]
        documents = [chunk["text"] for chunk in chunks]
        metadatas = [chunk.get("metadata", {}) for chunk in chunks]

        collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

        return len(chunks)

    def query_similar(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query for similar chunks.

        Args:
            collection_name: Name of the collection
            query_text: Query text
            n_results: Number of results to return
            where: Optional metadata filter

        Returns:
            Query results containing ids, documents, metadatas, and distances
        """
        collection = self.get_or_create_collection(collection_name)

        results = collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where
        )

        return results

    def delete_collection(self, collection_name: str) -> None:
        """
        Delete a collection.

        Args:
            collection_name: Name of the collection to delete
        """
        self.client.delete_collection(name=collection_name)

    def list_collections(self) -> List[str]:
        """
        List all collections.

        Returns:
            List of collection names
        """
        collections = self.client.list_collections()
        return [col.name for col in collections]


def main():
    """CLI interface for ChromaManager."""
    import sys
    from dotenv import load_dotenv

    load_dotenv()

    if len(sys.argv) < 2:
        print("Usage: python chroma_manager.py <command> [args]")
        print("\nCommands:")
        print("  list                     - List all collections")
        print("  create <name>            - Create a collection")
        print("  delete <name>            - Delete a collection")
        print("  add <collection> <text>  - Add text to collection")
        print("  query <collection> <text> - Query collection")
        sys.exit(1)

    manager = ChromaManager()
    command = sys.argv[1]

    if command == "list":
        collections = manager.list_collections()
        print(f"Collections ({len(collections)}):")
        for col in collections:
            print(f"  - {col}")

    elif command == "create":
        if len(sys.argv) < 3:
            print("Error: collection name required")
            sys.exit(1)
        name = sys.argv[2]
        manager.get_or_create_collection(name)
        print(f"Created collection: {name}")

    elif command == "delete":
        if len(sys.argv) < 3:
            print("Error: collection name required")
            sys.exit(1)
        name = sys.argv[2]
        manager.delete_collection(name)
        print(f"Deleted collection: {name}")

    elif command == "add":
        if len(sys.argv) < 4:
            print("Error: collection name and text required")
            sys.exit(1)
        collection = sys.argv[2]
        text = sys.argv[3]
        chunk_id = f"chunk_{hash(text)}"
        manager.add_chunks(collection, [{"id": chunk_id, "text": text, "metadata": {"source": "cli"}}])
        print(f"Added chunk to {collection}")

    elif command == "query":
        if len(sys.argv) < 4:
            print("Error: collection name and query text required")
            sys.exit(1)
        collection = sys.argv[2]
        query = sys.argv[3]
        results = manager.query_similar(collection, query, n_results=3)
        print(f"\nTop 3 results from {collection}:")
        for i, (doc, dist) in enumerate(zip(results["documents"][0], results["distances"][0])):
            print(f"\n{i+1}. Distance: {dist:.4f}")
            print(f"   {doc[:200]}...")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
