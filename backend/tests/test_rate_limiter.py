import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import unittest
from fastapi import HTTPException
from backend.app.core.rate_limiter import SlidingWindowRateLimiter

class TestRateLimiter(unittest.TestCase):
    def test_rate_limiting_enforced(self):
        # Create a limiter with a low limit for quick testing (e.g. 3 requests per 5 seconds)
        limiter = SlidingWindowRateLimiter(limit=3, window_seconds=5)
        client_id = "test_client_ip"
        
        # First 3 requests should succeed without exceptions
        try:
            limiter.check_limit(client_id)
            limiter.check_limit(client_id)
            limiter.check_limit(client_id)
        except HTTPException:
            self.fail("check_limit raised HTTPException prematurely.")
            
        # The 4th request must exceed the limit and raise HTTP 429
        with self.assertRaises(HTTPException) as context:
            limiter.check_limit(client_id)
            
        self.assertEqual(context.exception.status_code, 429)
        self.assertIn("Rate limit exceeded", context.exception.detail)

if __name__ == "__main__":
    unittest.main()
