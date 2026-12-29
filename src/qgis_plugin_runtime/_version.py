from __future__ import annotations

import re
from functools import total_ordering
from typing import override

from pydantic import BaseModel, ConfigDict, model_serializer, model_validator
from pydantic_core import PydanticCustomError

_PATTERN = re.compile(r"^(?P<major>\d+)\.(?P<minor>\d+)\.(?P<micro>\d+)$", re.ASCII)


@total_ordering
class Version(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    major: int
    minor: int
    micro: int

    @model_validator(mode="before")
    @classmethod
    def _parse(cls, value: object) -> object:
        if isinstance(value, (dict, cls)):
            return value  # Version(major=4, ...) or an existing Version  # pyright: ignore[reportUnknownVariableType]
        match = _PATTERN.fullmatch(value) if isinstance(value, str) else None
        if match is None:
            raise PydanticCustomError(
                "version",  # noqa: EM101
                'must be a version in quotes, such as "4.4.0"',
            )
        return match.groupdict()

    @model_serializer
    def _serialize(self) -> str:
        return str(self)

    @override
    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.micro}"

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            msg = "Versions can only be compared using another Version object"
            raise TypeError(msg)
        return self._key() < other._key()

    def _key(self) -> tuple[int, int, int]:
        return self.major, self.minor, self.micro

    @override
    def __hash__(self) -> int:
        return hash((self.major, self.minor, self.micro))
