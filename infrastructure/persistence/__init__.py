from .lifecycle import initialize_persistence, shutdown_persistence
from .models import (
    ApodCacheModel,
    Base,
    CachedFlashcardFrontModel,
    CachedQuizQuestionModel,
    ChunkModel,
    ConversationModel,
    DocumentModel,
    FactModel,
    FlashcardModel,
    IdentityModel,
    MessageModel,
    QuizAttemptModel,
    QuizModel,
    RoleModel,
)
from .session import get_session
from .sqlalchemy_apod_cache_repository import SqlAlchemyApodCacheRepository
from .sqlalchemy_cached_flashcard_front_repository import (
    SqlAlchemyCachedFlashcardFrontRepository,
)
from .sqlalchemy_cached_quiz_question_repository import (
    SqlAlchemyCachedQuizQuestionRepository,
)
from .sqlalchemy_chunk_repository import SqlAlchemyChunkRepository
from .sqlalchemy_conversation_repository import SqlAlchemyConversationRepository
from .sqlalchemy_document_repository import SqlAlchemyDocumentRepository
from .sqlalchemy_fact_repository import SqlAlchemyFactRepository
from .sqlalchemy_flashcard_repository import SqlAlchemyFlashcardRepository
from .sqlalchemy_identity_repository import SqlAlchemyIdentityRepository
from .sqlalchemy_message_repository import SqlAlchemyMessageRepository
from .sqlalchemy_quiz_attempt_repository import SqlAlchemyQuizAttemptRepository
from .sqlalchemy_quiz_repository import SqlAlchemyQuizRepository
from .sqlalchemy_role_repository import SqlAlchemyRoleRepository

__all__ = [
    "ApodCacheModel",
    "Base",
    "CachedFlashcardFrontModel",
    "CachedQuizQuestionModel",
    "ChunkModel",
    "ConversationModel",
    "DocumentModel",
    "FactModel",
    "FlashcardModel",
    "IdentityModel",
    "MessageModel",
    "QuizAttemptModel",
    "QuizModel",
    "RoleModel",
    "SqlAlchemyApodCacheRepository",
    "SqlAlchemyCachedFlashcardFrontRepository",
    "SqlAlchemyCachedQuizQuestionRepository",
    "SqlAlchemyChunkRepository",
    "SqlAlchemyConversationRepository",
    "SqlAlchemyDocumentRepository",
    "SqlAlchemyFactRepository",
    "SqlAlchemyFlashcardRepository",
    "SqlAlchemyIdentityRepository",
    "SqlAlchemyMessageRepository",
    "SqlAlchemyQuizAttemptRepository",
    "SqlAlchemyQuizRepository",
    "SqlAlchemyRoleRepository",
    "get_session",
    "initialize_persistence",
    "shutdown_persistence",
]
