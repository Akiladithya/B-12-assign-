import os
import logging
from typing import List, Dict, Any, Optional
import chromadb
from backend.app.core.config import settings
from backend.app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

class VectorService:
    def __init__(self):
        self.client = None
        self.collection_name = "lennys_transcripts"
        self._init_client()
        
    def _init_client(self):
        """
        Initialize ChromaDB Client. Tries HttpClient (Docker/Service) first,
        and falls back to PersistentClient (local file system) if Docker is offline.
        """
        try:
            # Try to connect to the Docker container first
            if settings.CHROMADB_HOST:
                logger.info(f"Connecting to ChromaDB at Http://{settings.CHROMADB_HOST}:{settings.CHROMADB_PORT}...")
                self.client = chromadb.HttpClient(
                    host=settings.CHROMADB_HOST,
                    port=settings.CHROMADB_PORT
                )
                # Verify connection
                self.client.heartbeat()
                logger.info("Successfully connected to external ChromaDB service.")
                return
        except Exception as e:
            logger.warning(f"Failed to connect to external ChromaDB: {e}. Falling back to local PersistentClient.")
            
        try:
            # Fallback to local PersistentClient
            db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../chroma_local"))
            os.makedirs(db_path, exist_ok=True)
            logger.info(f"Initializing local persistent ChromaDB at {db_path}...")
            self.client = chromadb.PersistentClient(path=db_path)
            logger.info("Successfully initialized local persistent ChromaDB.")
        except Exception as ex:
            logger.error(f"Failed to initialize local persistent ChromaDB: {ex}")
            # In-memory client as absolute last resort
            self.client = chromadb.EphemeralClient()
            logger.warning("Using ephemeral in-memory ChromaDB client. Data will not persist!")

    def get_or_create_collection(self):
        """
        Returns the collection for transcript chunks.
        """
        if not self.client:
            self._init_client()
        return self.client.get_or_create_collection(name=self.collection_name)

    def get_shard_collection_name(self, episode_name: str) -> str:
        """
        Determines the shard collection name based on the first letter of the episode name.
        """
        if not episode_name:
            return f"{self.collection_name}_shard_a"
        first_char = episode_name.strip()[0].upper()
        if 'A' <= first_char <= 'M':
            return f"{self.collection_name}_shard_a"
        else:
            return f"{self.collection_name}_shard_b"

    def add_chunks(self, ids: List[str], documents: List[str], metadatas: List[Dict[str, Any]], embeddings: Optional[List[List[float]]] = None, model: str = None):
        """
        Add chunks to ChromaDB. If embeddings are not provided, they are generated.
        Chunks are distributed into shards based on their episode name.
        """
        # If no embeddings, generate them
        if not embeddings:
            logger.info(f"Generating embeddings for {len(documents)} chunks...")
            embeddings = embedding_service.get_embeddings(documents, model=model)
            
        # Group chunks by shard collection name
        from collections import defaultdict
        shard_groups = defaultdict(list)
        
        for idx, meta in enumerate(metadatas):
            ep_name = meta.get("episode_name", "")
            coll_name = self.get_shard_collection_name(ep_name)
            shard_groups[coll_name].append(idx)
            
        for coll_name, indices in shard_groups.items():
            collection = self.client.get_or_create_collection(name=coll_name)
            batch_ids = [ids[i] for i in indices]
            batch_docs = [documents[i] for i in indices]
            batch_metas = [metadatas[i] for i in indices]
            batch_embs = [embeddings[i] for i in indices]
            
            collection.add(
                ids=batch_ids,
                documents=batch_docs,
                metadatas=batch_metas,
                embeddings=batch_embs
            )
            logger.info(f"Successfully added {len(indices)} chunks to sharded collection '{coll_name}'.")

    def query(self, query_text: str, n_results: int = 5, where: Optional[Dict[str, Any]] = None, model: str = None) -> List[Dict[str, Any]]:
        """
        Query all sharded collections in ChromaDB and merge the results.
        """
        query_embedding = embedding_service.get_embedding(query_text, model=model)
        
        shards = [f"{self.collection_name}_shard_a", f"{self.collection_name}_shard_b"]
        all_results = []
        
        for coll_name in shards:
            try:
                collection = self.client.get_or_create_collection(name=coll_name)
                results = collection.query(
                    query_embeddings=[query_embedding],
                    n_results=n_results,
                    where=where
                )
                
                if results and "documents" in results and results["documents"]:
                    docs = results["documents"][0]
                    metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
                    ids = results["ids"][0]
                    distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)
                    
                    for doc, meta, id_, dist in zip(docs, metas, ids, distances):
                        all_results.append({
                            "id": id_,
                            "content": doc,
                            "metadata": meta,
                            "distance": dist,
                            "collection": coll_name
                        })
            except Exception as e:
                logger.warning(f"Error querying shard '{coll_name}': {e}")
                
        # Sort merged results by distance ascending (closer matches first)
        all_results.sort(key=lambda x: x["distance"])
        return all_results[:n_results]

    def reset_collection(self):
        """
        Delete all sharded collections to start fresh.
        """
        if not self.client:
            self._init_client()
        shards = [f"{self.collection_name}_shard_a", f"{self.collection_name}_shard_b"]
        for coll_name in shards:
            try:
                self.client.delete_collection(coll_name)
                logger.info(f"Deleted sharded collection {coll_name}")
            except Exception as e:
                logger.warning(f"Could not delete collection {coll_name}: {e}")

vector_service = VectorService()
