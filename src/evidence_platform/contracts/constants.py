from enum import StrEnum
VERSION = '0.2.3'
VERSIONS = {name: f'{name}_v{VERSION}' for name in (
    'schema', 'dataset', 'generator', 'template', 'truth', 'access', 'index', 'metric', 'verifier')}
SCALES = (1000, 10000, 100000, 1000000, 10000000)
class Status(StrEnum):
    COMPLETED = 'completed'
    BUDGET = 'budget_exhausted'
    RESOURCE = 'resource_limit'
    TIMEOUT = 'timeout'
    CRASH = 'crash'
    ILLEGAL = 'illegal_access'
class ProtocolError(ValueError):
    """Machine-readable code precedes the human-readable details."""

MAX_MESSAGE_BYTES = 65536
CLEANUP_GRACE_MS = 250

