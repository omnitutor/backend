from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

ID = TypeVar("ID")
T = TypeVar("T")


class IRepository(ABC, Generic[T, ID]):
    """
    Generic async repository interface.

    Concrete implementations live in infrastructure/repositories/.
    Application use-cases depend only on this abstraction (DIP).
    """

    @abstractmethod
    async def get_by_id(self, id: ID) -> T | None:
        """Return entity by primary key, or None if not found."""
        ...

    @abstractmethod
    async def list(self, *, skip: int = 0, limit: int = 100) -> list[T]:
        """Return a page of entities."""
        ...

    @abstractmethod
    async def save(self, entity: T) -> T:
        """Persist a new or updated entity and return it."""
        ...

    @abstractmethod
    async def delete(self, id: ID) -> bool:
        """Delete entity by id. Returns True if deleted, False if not found."""
        ...
