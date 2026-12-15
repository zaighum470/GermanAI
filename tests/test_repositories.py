"""Shared repository helper regression tests.

The PostgREST builders return an ``APIResponse`` object with a ``.data`` list.
``execute_one`` must read that list directly: wrapping ``execute()`` (which
already returns a list) in ``row()`` silently produced ``None`` for every
single-record query (profile, preferences, streak, lesson, quiz, ...), which
in turn made first login fail with "We could not load your data".
"""

from __future__ import annotations

from backend.database.repositories.common import execute, execute_one


class FakeResponse:
    def __init__(self, data: object) -> None:
        self.data = data


class FakeBuilder:
    def __init__(self, data: object) -> None:
        self._data = data
        self.calls = 0

    def execute(self) -> FakeResponse:
        self.calls += 1
        return FakeResponse(self._data)


def test_execute_returns_all_rows() -> None:
    assert execute(FakeBuilder([{"id": "a"}, {"id": "b"}])) == [{"id": "a"}, {"id": "b"}]


def test_execute_one_returns_first_row() -> None:
    builder = FakeBuilder([{"id": "abc", "email": "a@example.com"}])
    assert execute_one(builder) == {"id": "abc", "email": "a@example.com"}
    assert builder.calls == 1


def test_execute_one_returns_none_for_empty_result() -> None:
    assert execute_one(FakeBuilder([])) is None


def test_execute_one_accepts_dict_payload() -> None:
    assert execute_one(FakeBuilder({"id": "solo"})) == {"id": "solo"}
