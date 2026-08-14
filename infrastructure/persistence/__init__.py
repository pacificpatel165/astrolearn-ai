from .lifecycle import initialize_persistence, shutdown_persistence
from .models import (
    Base,
    CachedFlashcardFrontModel,
    CachedQuizQuestionModel,
    FactModel,
    FlashcardModel,
    IdentityModel,
    QuizAttemptModel,
    QuizModel,
    RoleModel,
)
from .session import get_session
from .sqlalchemy_cached_flashcard_front_repository import (
    SqlAlchemyCachedFlashcardFrontRepository,
)
from .sqlalchemy_cached_quiz_question_repository import (
    SqlAlchemyCachedQuizQuestionRepository,
)
from .sqlalchemy_fact_repository import SqlAlchemyFactRepository
from .sqlalchemy_flashcard_repository import SqlAlchemyFlashcardRepository
from .sqlalchemy_identity_repository import SqlAlchemyIdentityRepository
from .sqlalchemy_quiz_attempt_repository import SqlAlchemyQuizAttemptRepository
from .sqlalchemy_quiz_repository import SqlAlchemyQuizRepository
from .sqlalchemy_role_repository import SqlAlchemyRoleRepository

__all__ = [
    "initialize_persistence",
    "shutdown_persistence",
    "get_session",
    "Base",
    "CachedFlashcardFrontModel",
    "CachedQuizQuestionModel",
    "FactModel",
    "FlashcardModel",
    "IdentityModel",
    "QuizAttemptModel",
    "QuizModel",
    "RoleModel",
    "SqlAlchemyCachedFlashcardFrontRepository",
    "SqlAlchemyCachedQuizQuestionRepository",
    "SqlAlchemyFactRepository",
    "SqlAlchemyFlashcardRepository",
    "SqlAlchemyIdentityRepository",
    "SqlAlchemyQuizAttemptRepository",
    "SqlAlchemyQuizRepository",
    "SqlAlchemyRoleRepository",
]
