from __future__ import annotations

from contextlib import contextmanager
from typing import Generator


def ask(question: str) -> str:
    answer = input(question + " ")
    return answer.strip()


def print_line() -> None:
    print("#################################################")


@contextmanager
def print_section() -> Generator[None, None, None]:
    print_line()
    try:
        yield
    finally:
        print_line()


def is_not_empty(text: str) -> bool:
    return bool(text.strip())
