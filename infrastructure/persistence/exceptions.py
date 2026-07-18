class PersistenceException(Exception):
    """Base exception for persistence capability."""


class DatabaseInitializationError(PersistenceException):
    """Raised when the database engine cannot be initialized."""


class SessionCreationError(PersistenceException):
    """Raised when a database session cannot be created."""
