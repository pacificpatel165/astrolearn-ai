from .lifecycle import initialize_persistence, shutdown_persistence
from .models import (
    Base,
    CachedFlashcardFrontModel,
    CachedQuizQuestionModel,
    ChunkModel,
    DocumentModel,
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
from .sqlalchemy_chunk_repository import SqlAlchemyChunkRepository
from .sqlalchemy_document_repository import SqlAlchemyDocumentRepository
from .sqlalchemy_fact_repository import SqlAlchemyFactRepository
from .sqlalchemy_flashcard_repository import SqlAlchemyFlashcardRepository
from .sqlalchemy_identity_repository import SqlAlchemyIdentityRepository
from .sqlalchemy_quiz_attempt_repository import SqlAlchemyQuizAttemptRepository
from .sqlalchemy_quiz_repository import SqlAlchemyQuizRepository
from .sqlalchemy_role_repository import SqlAlchemyRoleRepository

__all__ = [
    "Base",
    "CachedFlashcardFrontModel",
    "CachedQuizQuestionModel",
    "ChunkModel",
    "DocumentModel",
    "FactModel",
    "FlashcardModel",
    "IdentityModel",
    "QuizAttemptModel",
    "QuizModel",
    "RoleModel",
    "SqlAlchemyCachedFlashcardFrontRepository",
    "SqlAlchemyCachedQuizQuestionRepository",
    "SqlAlchemyChunkRepository",
    "SqlAlchemyDocumentRepository",
    "SqlAlchemyFactRepository",
    "SqlAlchemyFlashcardRepository",
    "SqlAlchemyIdentityRepository",
    "SqlAlchemyQuizAttemptRepository",
    "SqlAlchemyQuizRepository",
    "SqlAlchemyRoleRepository",
    "get_session",
    "initialize_persistence",
    "shutdown_persistence",
]
