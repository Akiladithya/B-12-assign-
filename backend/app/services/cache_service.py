import logging
import uuid
from typing import Optional, Dict, Any
from backend.app.services.vector_service import vector_service
from backend.app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

class SemanticCacheService:
    def __init__(self):
        self.collection_name = "qa_cache"
        self._collection = None

    @property
    def collection(self):
        """
        Dynamically fetch/create the cache collection.
        """
        if self._collection is None:
            try:
                self._collection = vector_service.client.get_or_create_collection(
                    name=self.collection_name
                )
            except Exception as e:
                logger.error(f"Failed to initialize semantic cache collection: {e}")
        return self._collection

    def get(self, query: str, model: str = None) -> Optional[str]:
        """
        Queries the semantic cache for a match.
        If a semantically similar query exists within the distance threshold,
        returns the cached response text. Otherwise returns None.
        """
        coll = self.collection
        if not coll:
            return None
            
        try:
            # Generate embedding for the incoming query
            query_emb = embedding_service.get_embedding(query, model=model)
            
            # Check if this is a real embedding (not zero fallback)
            is_real = any(v != 0.0 for v in query_emb)
            if not is_real:
                # If embedding is offline (zero fallback), we only allow exact string matches
                logger.warning("Embedding service is offline. Skipping semantic cache search.")
                return None
                
            # Query for the single most similar cached item
            results = coll.query(
                query_embeddings=[query_emb],
                n_results=1
            )
            
            if results and "documents" in results and results["documents"] and results["documents"][0]:
                doc = results["documents"][0][0]
                meta = results["metadatas"][0][0] if "metadatas" in results else {}
                dist = results["distances"][0][0] if "distances" in results else 999.0
                
                # ChromaDB default metric is L2 distance.
                # A distance < 0.15 represents a nearly identical or extremely close query.
                logger.info(f"Semantic Cache check: nearest query: '{doc}' with distance: {dist:.4f}")
                if dist < 0.15:
                    logger.info(f"Semantic Cache HIT for query: '{query}'")
                    return meta.get("response")
                    
        except Exception as e:
            logger.error(f"Error querying semantic cache: {e}")
            
        return None

    def set(self, query: str, response: str, model: str = None):
        """
        Stores a query and its generated response into the semantic cache.
        """
        coll = self.collection
        if not coll or not query.strip() or not response.strip():
            return
            
        try:
            query_emb = embedding_service.get_embedding(query, model=model)
            
            # Do not cache using zero vectors to prevent cache pollution
            is_real = any(v != 0.0 for v in query_emb)
            if not is_real:
                return
                
            cache_id = str(uuid.uuid4())
            coll.add(
                ids=[cache_id],
                embeddings=[query_emb],
                documents=[query],
                metadatas=[{"response": response}]
            )
            logger.info(f"Stored response in semantic cache for query: '{query}'")
        except Exception as e:
            logger.error(f"Error writing to semantic cache: {e}")

    def clear(self):
        """
        Resets the semantic cache.
        """
        try:
            vector_service.client.delete_collection(self.collection_name)
            self._collection = None
            logger.info("Semantic cache collection cleared successfully.")
        except Exception as e:
            logger.warning(f"Could not clear semantic cache collection: {e}")

cache_service = SemanticCacheService()
