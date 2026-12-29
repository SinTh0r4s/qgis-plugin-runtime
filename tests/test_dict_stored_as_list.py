from __future__ import annotations

from typing import override

import pytest
from pydantic import BaseModel, ValidationError

from qgis_plugin_runtime._dict_stored_as_list import DictStoredAsList, HasPrimaryKey


class Fruit(BaseModel, HasPrimaryKey):
    name: str
    color: str

    @property
    @override
    def primary_key(self) -> str:
        return self.name


class Basket(BaseModel):
    fruits: DictStoredAsList[str, Fruit]


APPLE = {"name": "apple", "color": "red"}
BANANA = {"name": "banana", "color": "yellow"}


def test_loads_list_as_dict() -> None:
    basket = Basket.model_validate({"fruits": [APPLE, BANANA]})

    assert basket.fruits == {"apple": Fruit(name="apple", color="red"), "banana": Fruit(name="banana", color="yellow")}


def test_accepts_dict() -> None:
    fruits = {"apple": Fruit(name="apple", color="red")}

    assert Basket(fruits=fruits).fruits == fruits


def test_dumps_dict_as_list() -> None:
    basket = Basket.model_validate({"fruits": [APPLE, BANANA]})

    assert basket.model_dump() == {"fruits": [APPLE, BANANA]}


def test_survives_json_round_trip() -> None:
    basket = Basket.model_validate({"fruits": [APPLE, BANANA]})

    assert Basket.model_validate_json(basket.model_dump_json()) == basket


def test_rejects_invalid_item() -> None:
    with pytest.raises(ValidationError, match="color"):
        Basket.model_validate({"fruits": [{"name": "apple"}]})


def test_reports_only_duplicate_keys() -> None:
    with pytest.raises(ValidationError) as error:
        Basket.model_validate({"fruits": [APPLE, BANANA, APPLE, APPLE]})

    message = str(error.value)
    assert "Found 1 duplicate primary key(s)" in message
    assert "'apple' used 3 times" in message
    assert "'banana' used" not in message
