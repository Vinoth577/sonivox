"""Shared command types passed from speech providers to app plugins."""

from dataclasses import dataclass
from enum import StrEnum


class CommandType(StrEnum):
    NEXT_PAGE = "next_page"
    PREVIOUS_PAGE = "previous_page"
    GO_TO_PAGE = "go_to_page"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"


@dataclass(frozen=True, slots=True)
class Command:
    type: CommandType
    page: int | None = None

    def __post_init__(self) -> None:
        if (self.type is CommandType.GO_TO_PAGE) != (self.page is not None):
            raise ValueError("Only go_to_page commands must include a page number")
        if self.page is not None and self.page < 1:
            raise ValueError("Page number must be positive")
