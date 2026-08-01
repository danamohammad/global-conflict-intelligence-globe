"""Shared constants for the integration suite.

A plain module rather than a relative import from conftest: without an
__init__.py these directories are not a package, so `from .conftest import ...`
fails at collection time.
"""

# Every row this suite creates is prefixed with this marker so cleanup can
# remove exactly its own data and nothing else, even when run against a
# development database with real events in it.
TEST_MARKER = "[INTEGRATION-TEST]"
