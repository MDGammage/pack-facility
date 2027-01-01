"""Tests on made-up rooms. Importing this package puts the pack's python/ folder on the path."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "python"))
