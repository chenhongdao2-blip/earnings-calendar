#!/usr/bin/env python3
"""
Chroma vector database manager for earnings data.

Handles:
- Collection creation (sector-sharded)
- Chunk vectorization with Zhipu embeddings
- Querying with metadata filters
"""

import os
from typing import List, Dict, Any, Optional
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

load_dotenv()


class ZhipuEmbeddingFunction:
    """Embedding function using Zhipu AI, compatible with ChromaDB EmbeddingFunction protocol."""

    def __init__(self, zhipu_client):
        self._zhipu_client = zhipu_client

    def name(self) -> str:
        return "zhipu-embedding-3"

    def get_config(self) -> Dict[str, Any]:
        return {"model": "embedding-3"}

    @classmethod
    def build_from_config(cls, config: Dict[str, Any]):
        from zhipuai import ZhipuAI
        api_key = os.getenv("ZHIPUAI_API_KEY")
        zhipu_client = ZhipuAI(api_key=api_key)
        return cls(zhipu_client)

    def __call__(self, input: List[str]) -> List[List[float]]:
        response = self._zhipu_client.embeddings.create(
            model="embedding-3",
            input=input
        )
        return [item.embedding for item in response.data]


class ChromaManager:
    """Manager for Chroma vector database operations"""

    def __init__(self, chroma_path: str = None):
        """
        Initialize Chroma client.

        Args:
            chroma_path: Path to Chroma database (default: .chroma from env)
        """
        self.chroma_path = chroma_path or os.getenv("CHROMA_PATH", ".chroma")
        Path(self.chroma_path).mkdir(parents=True, exist_ok=True)

        # Initialize Chroma client
        self.client = chromadb.PersistentClient(
            path=self.chroma_path,
            settings=Settings(anonymized_telemetry=False)
        )

        # Initialize Zhipu embedding function
        zhipu_api_key = os.getenv("ZHIPUAI_API_KEY")
        if not zhipu_api_key:
            print("Warning: ZHIPUAI_API_KEY not set. Using default embeddings.")
            self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        else:
            from zhipuai import ZhipuAI
            zhipu_client = ZhipuAI(api_key=zhipu_api_key)
            self.embedding_function = ZhipuEmbeddingFunction(zhipu_client)

    def get_or_create_collection(self, collection_name: str) -> chromadb.Collection:
        """
        Get or create a collection.

        Args:
            collection_name: Name (e.g., "healthcare_earnings")

        Returns:
            Chroma collection
        """
        return self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_function,
            metadata={"description": f"Earnings calls for {collection_name.replace('_earnings', '')} sector"}
        )

    def add_chunks(self, collection_name: str, chunks: List[Dict[str, Any]]):
        """
        Add chunks to collection with batching.

        Args:
            collection_name: Target collection
            chunks: List of dicts with keys: id, text, metadata
        """
        collection = self.get_or_create_collection(collection_name)

        # Batch in groups of 1000 to avoid limits
        BATCH_SIZE = 1000
        total_chunks = len(chunks)

        for i in range(0, total_chunks, BATCH_SIZE):
            batch = chunks[i:i + BATCH_SIZE]

            ids = [chunk["id"] for chunk in batch]
            texts = [chunk["text"] for chunk in batch]
            metadatas = [chunk["metadata"] for chunk in batch]

            try:
                collection.add(
                    ids=ids,
                    documents=texts,
                    metadatas=metadatas
                )
            except Exception as e:
                print(f"Warning: Failed to add batch {i // BATCH_SIZE + 1}: {e}")
                # Try individual chunks in this batch
                for chunk in batch:
                    try:
                        collection.add(
                            ids=[chunk["id"]],
                            documents=[chunk["text"]],
                            metadatas=[chunk["metadata"]]
                        )
                    except Exception as chunk_error:
                        print(f"Error adding chunk {chunk['id']}: {chunk_error}")

        print(f"✓ Added {total_chunks} chunks to {collection_name}")

    def query(
        self,
        collection_name: str,
        query_text: str,
        filters: Optional[Dict[str, Any]] = None,
        n_results: int = 10
    ) -> Dict[str, Any]:
        """
        Query collection with semantic search.

        Args:
            collection_name: Collection to query
            query_text: Search query
            filters: Metadata filters (e.g., {"ticker": "1801.HK"})
            n_results: Number of results to return

        Returns:
            Query results with ids, documents, metadatas, distances
        """
        collection = self.get_or_create_collection(collection_name)

        where_clause = filters if filters else None

        results = collection.query(
            query_texts=[query_text],
            n_results=n_results,
            where=where_clause
        )

        # Flatten results (query_texts returns nested lists)
        return {
            "ids": results["ids"][0],
            "documents": results["documents"][0],
            "metadatas": results["metadatas"][0],
            "distances": results["distances"][0]
        }

    def delete_chunks(self, collection_name: str, chunk_ids: List[str]):
        """Delete chunks by ID"""
        collection = self.get_or_create_collection(collection_name)
        collection.delete(ids=chunk_ids)
        print(f"✓ Deleted {len(chunk_ids)} chunks from {collection_name}")

    def list_collections(self) -> List[str]:
        """List all collections"""
        collections = self.client.list_collections()
        return [c.name for c in collections]
