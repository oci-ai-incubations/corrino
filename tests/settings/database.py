"""
Database configuration for testing.

Handles PostgreSQL detection and fallback to SQLite for tests.
"""

import os


def can_connect_to_postgres():
    """Test if we can connect to PostgreSQL"""
    try:
        import psycopg2
        # Try to connect with the test configuration
        host = os.getenv('POSTGRES_HOST', 'localhost')
        port = os.getenv('POSTGRES_PORT', 5432)
        user = os.getenv('POSTGRES_USER', 'postgres')
        password = os.getenv('POSTGRES_PASSWORD', 'postgres')
        
        # Try to connect to the postgres database first
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='postgres'  # Connect to default postgres database
        )
        conn.close()
        return True
    except (ImportError, Exception):
        return False


def setup_test_database():
    """
    Configure the test database.
    
    Returns a tuple of (DATABASES config dict, SUPPORTS_JSON_FIELD_OPERATIONS bool)
    """
    if can_connect_to_postgres():
        # PostgreSQL is available and accessible
        databases = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'HOST': os.getenv('POSTGRES_HOST', 'localhost'),
                'PORT': os.getenv('POSTGRES_PORT', 5432),
                'NAME': os.getenv('POSTGRES_DB', 'test_corrino'),
                'USER': os.getenv('POSTGRES_USER', 'postgres'),
                'PASSWORD': os.getenv('POSTGRES_PASSWORD', 'postgres'),
                'TEST': {
                    'NAME': 'test_corrino_test',
                },
            }
        }
        supports_json_ops = True
    else:
        # Fall back to SQLite for basic testing
        databases = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',  # Use in-memory database for tests
            }
        }
        supports_json_ops = False
        
    return databases, supports_json_ops 