import sys
from pathlib import Path
import unittest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from nexus.core.http_pool import get_http_client


class TestHttpPool(unittest.TestCase):
    def test_get_http_client_is_singleton_pool(self):
        c1 = get_http_client()
        c2 = get_http_client()
        self.assertIs(c1, c2)
        self.assertFalse(c1.is_closed)


if __name__ == "__main__":
    unittest.main()
