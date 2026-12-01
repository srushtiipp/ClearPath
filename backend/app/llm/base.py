"""Provider interface: the app never talks to a specific AI vendor directly."""
from typing import Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMProvider:
    name = "base"

    def structured(self, system: str, user: str, schema: Type[T]) -> tuple[T, int]:
        raise NotImplementedError

    def text(self, system: str, user: str) -> tuple[str, int]:
        raise NotImplementedError
