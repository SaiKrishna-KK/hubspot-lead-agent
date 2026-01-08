"""RAG retrieval system using FAISS and sentence transformers."""

import json
import os
import pickle
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class ServiceRetriever:
    """Retrieves relevant service offerings using vector similarity search."""

    def __init__(self) -> None:
        """Initialize the retriever with embeddings model and vector store."""
        self.model = SentenceTransformer(settings.embeddings_model)
        self.index: Any = None
        self.documents: list[dict[str, Any]] = []
        self.embeddings: Any = None

        # Load or build vector store
        self._initialize_vector_store()

    def _initialize_vector_store(self) -> None:
        """Load existing vector store or build from service offerings."""
        vector_db_path = Path(settings.vector_db_path)
        index_path = vector_db_path / "faiss.index"
        docs_path = vector_db_path / "documents.pkl"

        if index_path.exists() and docs_path.exists():
            # Load existing vector store
            logger.info("loading_existing_vector_store", path=str(vector_db_path))
            self.index = faiss.read_index(str(index_path))
            with open(docs_path, "rb") as f:
                self.documents = pickle.load(f)
            logger.info(
                "vector_store_loaded",
                num_documents=len(self.documents),
            )
        else:
            # Build new vector store
            logger.info("building_new_vector_store")
            self._build_vector_store()

    def _build_vector_store(self) -> None:
        """Build vector store from service offerings JSON file."""
        # Load service offerings
        services_path = Path(__file__).parent.parent.parent / "data" / "service_offerings.json"

        if not services_path.exists():
            logger.error("service_offerings_not_found", path=str(services_path))
            raise FileNotFoundError(f"Service offerings file not found: {services_path}")

        with open(services_path, "r") as f:
            services = json.load(f)

        # Create documents for indexing
        self.documents = []
        texts_to_embed = []

        for service in services:
            # Combine title, description, and keywords for embedding
            combined_text = (
                f"{service['title']}. {service['description']} "
                f"Keywords: {', '.join(service['keywords'])}"
            )

            doc = {
                "id": service["id"],
                "title": service["title"],
                "description": service["description"],
                "keywords": service["keywords"],
                "text": combined_text,
            }

            self.documents.append(doc)
            texts_to_embed.append(combined_text)

        # Generate embeddings
        logger.info("generating_embeddings", num_documents=len(texts_to_embed))
        embeddings = self.model.encode(
            texts_to_embed,
            show_progress_bar=False,
            convert_to_numpy=True,
        )

        # Build FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings.astype("float32"))

        logger.info(
            "vector_store_built",
            num_documents=len(self.documents),
            dimension=dimension,
        )

        # Save vector store
        self._save_vector_store()

    def _save_vector_store(self) -> None:
        """Save vector store to disk."""
        vector_db_path = Path(settings.vector_db_path)
        vector_db_path.mkdir(parents=True, exist_ok=True)

        index_path = vector_db_path / "faiss.index"
        docs_path = vector_db_path / "documents.pkl"

        faiss.write_index(self.index, str(index_path))

        with open(docs_path, "wb") as f:
            pickle.dump(self.documents, f)

        logger.info("vector_store_saved", path=str(vector_db_path))

    def retrieve(self, query: str, top_k: int = 3) -> str:
        """Retrieve relevant service offerings for a query.

        Args:
            query: Search query (e.g., lead message or extracted keywords)
            top_k: Number of results to return

        Returns:
            Formatted context string with relevant services
        """
        if not self.index or not self.documents:
            logger.warning("vector_store_not_initialized")
            return "No service context available."

        # Generate query embedding
        query_embedding = self.model.encode(
            [query],
            show_progress_bar=False,
            convert_to_numpy=True,
        )

        # Search FAISS index
        distances, indices = self.index.search(
            query_embedding.astype("float32"), top_k
        )

        # Format results
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(self.documents):
                doc = self.documents[idx]
                results.append(
                    f"**{doc['title']}**: {doc['description']}"
                )

        logger.info(
            "services_retrieved",
            query_length=len(query),
            num_results=len(results),
            top_distance=float(distances[0][0]) if len(distances[0]) > 0 else None,
        )

        if not results:
            return "No relevant services found."

        context = "Relevant services we offer:\n\n" + "\n\n".join(results)
        return context

    def rebuild_index(self) -> None:
        """Rebuild the vector store from scratch."""
        logger.info("rebuilding_vector_store")
        self._build_vector_store()
