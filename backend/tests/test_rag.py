import os
import sys
import unittest

# Ensure backend directory is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.services.vector_service import vector_service

class TestRAGPipeline(unittest.TestCase):
    def setUp(self):
        # We use a clean collection for test
        self.vector_service = vector_service
        self.vector_service.collection_name = "test_lennys_transcripts"
        self.vector_service.reset_collection()

    def test_ingest_and_query(self):
        # Sample document chunks
        ids = ["chunk_1", "chunk_2", "chunk_3"]
        documents = [
            "Lenny's podcast guest Lenny Rachitsky discusses product-led growth (PLG) strategies. Start with a self-serve model.",
            "In this episode, we talk about building APIs and backend architectures using FastAPI and modern Python tools.",
            "How to structure an essay: start with a hook, write bold headers, provide actionable advice, and conclude clearly."
        ]
        metadatas = [
            {"episode_name": "PLG Growth", "chunk_index": 0, "source": "ep1.txt"},
            {"episode_name": "Backend Architectures", "chunk_index": 0, "source": "ep2.txt"},
            {"episode_name": "Writing Essays", "chunk_index": 0, "source": "ep3.txt"}
        ]
        
        # Add to vector DB (using zero-vector embeddings fallback since we don't have active api keys in tests)
        self.vector_service.add_chunks(ids, documents, metadatas)
        
        # Query vector DB
        query = "product-led growth"
        results = self.vector_service.query(query, n_results=1)
        
        self.assertGreater(len(results), 0)
        self.assertIn("content", results[0])
        # Clean up
        self.vector_service.reset_collection()

if __name__ == "__main__":
    unittest.main()
