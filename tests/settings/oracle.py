"""
Oracle Database mocking utilities.

Contains mock classes and setup functions for Oracle Database connections.
"""

import sys
from unittest.mock import MagicMock


def setup_oracledb_mocks():
    """Set up Oracle DB mocking"""
    
    # Mock Oracle DB
    oracledb_mock = MagicMock()
    oracledb_mock.connect = MagicMock()
    sys.modules['oracledb'] = oracledb_mock
    
    return oracledb_mock 