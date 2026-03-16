class OmniTutorError(Exception):
    """Base exception for all domain errors."""
    pass


class SessionError(OmniTutorError):
    """Errors related to session state transitions or connectivity."""
    pass


class GeminiError(OmniTutorError):
    """Errors raised during interaction with the Gemini Live API."""
    pass


class VisionError(OmniTutorError):
    """Errors encountered while analyzing frames via Gemini Vision."""
    pass


class ValidationError(OmniTutorError):
    """Business logic validation errors."""
    pass
