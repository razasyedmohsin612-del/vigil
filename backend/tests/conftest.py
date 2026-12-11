import os
import sys
from pathlib import Path

# Use a throwaway database for tests, never the demo database
os.environ["VIGIL_DB_URL"] = "sqlite:///" + str(Path(__file__).resolve().parent / "test_vigil.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
