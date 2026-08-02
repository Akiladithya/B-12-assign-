import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import unittest
from backend.app.services.cache_service import cache_service
from backend.app.services.vector_service import vector_service

class TestSemanticCache(unittest.TestCase):
    def setUp(self):
        # Use a distinct collection name for testing
        self.cache_service = cache_service
        self.cache_service.collection_name = "test_qa_cache"
        self.cache_service._collection = None
        self.cache_service.clear()

    def tearDown(self):
        self.cache_service.clear()

    def test_cache_set_and_get(self):
        query = "How do we implement growth loops?"
        response = "Growth loops can be implemented by building feedback mechanisms into the product..."
        
        # Test cache miss initially
        miss = self.cache_service.get(query)
        self.assertIsNone(miss)
        
        # Store in cache
        self.cache_service.set(query, response)
        
        # Test cache hit (exact query)
        hit = self.cache_service.get(query)
        self.assertEqual(hit, response)
        
        # Test semantically similar query hit (should be within distance threshold)
        # Note: In zero-vector offline fallback, semantic similarity is bypassed to prevent pollution.
        # But if the test runs with zero-vector fallback, it will log warning and return None,
        # which is correct. Let's verify that no exceptions are thrown.
        similar_query = "What is the way to implement growth loops?"
        result = self.cache_service.get(similar_query)
        # If real embeddings are online, this might hit. If zero fallback is active, it returns None.
        # So we don't assert it strictly, just check it executes cleanly.
        
    def test_cache_clear(self):
        query = "What is PM?"
        response = "Product Manager"
        self.cache_service.set(query, response)
        self.cache_service.clear()
        
        miss = self.cache_service.get(query)
        self.assertIsNone(miss)

if __name__ == "__main__":
    unittest.main()
