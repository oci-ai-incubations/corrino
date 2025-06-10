"""
Django test settings configuration.

This file imports the main test settings and configures Django to properly
discover tests in the new centralized tests directory.
"""

# Import all settings from our main test settings
from tests.settings.test_settings import *

# Ensure Django can discover tests in our new structure
import os
import sys

# Add the project root to Python path so tests can import from anywhere
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Configure test discovery
TEST_DISCOVERY_ROOT = os.path.join(project_root, 'tests')

# Optional: Configure specific test runner if needed
# TEST_RUNNER = 'django.test.runner.DiscoverRunner' 