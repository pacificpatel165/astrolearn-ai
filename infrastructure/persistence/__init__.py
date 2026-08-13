from .lifecycle import initialize_persistence, shutdown_persistence
from .models import Base, FactModel, FlashcardModel, IdentityModel, QuizModel, RoleModel
from .session import get_session
from .sqlalchemy_fact_repository import SqlAlchemyFactRepository
from .sqlalchemy_flashcard_repository import SqlAlchemyFlashcardRepository
from .sqlalchemy_identity_repository import SqlAlchemyIdentityRepository
from .sqlalchemy_quiz_repository import SqlAlchemyQuizRepository
from .sqlalchemy_role_repository import SqlAlchemyRoleRepository

__all__ = [
    "initialize_persistence",
    "shutdown_persistence",
    "get_session",
    "Base",
    "FactModel",
    "FlashcardModel",
    "IdentityModel",
    "QuizModel",
    "RoleModel",
    "SqlAlchemyFactRepository",
    "SqlAlchemyFlashcardRepository",
    "SqlAlchemyIdentityRepository",
    "SqlAlchemyQuizRepository",
    "SqlAlchemyRoleRepository",
]
