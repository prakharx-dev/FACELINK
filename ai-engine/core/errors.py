"""Domain errors raised by the AI pipeline."""


class AIEngineError(RuntimeError):
    """Base class for expected engine failures."""


class ModelLoadError(AIEngineError):
    """A required model could not be loaded."""


class InvalidMediaError(AIEngineError):
    """Input media is missing, corrupt, or unsupported."""


class NoFaceDetectedError(AIEngineError):
    """No usable face was found in the supplied media."""


class LowQualityFaceError(AIEngineError):
    """A face is too small or blurred for safe recognition."""


class IndexUnavailableError(AIEngineError):
    """The vector index is not available for a search."""
