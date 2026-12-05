"""Sandbox runner: add the owned test directory to Python's import path."""
import os
import runpy
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
runpy.run_path(os.path.join(here, 'test_migration_handoff.py'), run_name='__main__')
