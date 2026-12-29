from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Hashable, Iterable
from typing import TYPE_CHECKING, Annotated, Any, cast, get_args

from pydantic_core import CoreSchema, core_schema

if TYPE_CHECKING:
    from pydantic import GetCoreSchemaHandler


def _index_by_key[T, K: Hashable](items: Iterable[T], key: Callable[[T], K]) -> dict[K, T]:
    """Index items by primary key. Raises ValueError listing all duplicate keys."""
    result: dict[K, T] = {}
    duplicates: dict[K, list[T]] = {}

    for item in items:
        k = key(item)
        if k in result:
            duplicates.setdefault(k, [result[k]]).append(item)
        else:
            result[k] = item

    if duplicates:
        details = "\n".join(
            f"  {k!r} used {len(dupes)} times:\n" + "\n".join(f"    - {d!r}" for d in dupes)
            for k, dupes in duplicates.items()
        )
        msg = f"Found {len(duplicates)} duplicate primary key(s):\n{details}"
        raise ValueError(msg)

    return result


class HasPrimaryKey(ABC):
    @property
    @abstractmethod
    def primary_key(self) -> Hashable: ...


def _drop_keys(items: object) -> object:
    """Let Python code pass a dict. The keys are always rebuilt from the primary keys."""
    return list(cast("dict[object, object]", items).values()) if isinstance(items, dict) else items


def _index(items: list[HasPrimaryKey]) -> dict[Hashable, HasPrimaryKey]:
    return _index_by_key(items, key=lambda item: item.primary_key)


def _values(items: dict[Hashable, HasPrimaryKey]) -> list[HasPrimaryKey]:
    return list(items.values())


class _StoredAsList:
    def __get_pydantic_core_schema__(
        self,
        source: Any,  # noqa: ANN401
        handler: GetCoreSchemaHandler,
    ) -> CoreSchema:
        _, item_type = get_args(source)  # source is dict[K, T]
        list_schema = core_schema.list_schema(handler.generate_schema(item_type))
        return core_schema.no_info_after_validator_function(
            _index,
            core_schema.no_info_before_validator_function(_drop_keys, list_schema),
            serialization=core_schema.plain_serializer_function_ser_schema(_values, return_schema=list_schema),
        )


type DictStoredAsList[K, T] = Annotated[dict[K, T], _StoredAsList()]
