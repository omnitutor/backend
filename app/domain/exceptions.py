from __future__ import annotations


class DomainError(Exception):
    """Base class for all domain errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class EntityNotFoundError(DomainError):
    """Raised when a requested entity does not exist."""

    def __init__(self, entity: str, identifier: str | int) -> None:
        super().__init__(f"{entity} with id '{identifier}' was not found.")
        self.entity = entity
        self.identifier = identifier


class EntityAlreadyExistsError(DomainError):
    """Raised when attempting to create a duplicate entity."""

    def __init__(self, entity: str, field: str, value: str) -> None:
        super().__init__(f"{entity} with {field}='{value}' already exists.")
        self.entity = entity
        self.field = field
        self.value = value


class ValidationError(DomainError):
    """Raised when a domain invariant is violated."""


class UnauthorizedError(DomainError):
    """Raised when an action is not permitted for the caller."""
