import sys
from pathlib import Path


# Ensure the repository root is importable (so `import ingestion`, `import backend.core`, etc. work).
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
