import sys
from pathlib import Path

# Lets the tests import the project's "core" package when you run:  pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))