import os
import sys
from pathlib import Path

# Use a throwaway database for tests, never the demo or Neon database
_TEST_DB_URL = "sqlite:///" + str(Path(__file__).resolve().parent / "test_vigil.db")
os.environ["DATABASE_URL"] = _TEST_DB_URL
os.environ["VIGIL_DB_URL"] = _TEST_DB_URL
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
