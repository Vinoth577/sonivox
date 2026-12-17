"""Shared command types passed from speech providers to app plugins."""

from dataclasses import dataclass
from enum import StrEnum


class CommandType(StrEnum):
    NEXT_PAGE = "next_page"
    PREVIOUS_PAGE = "previous_page"
    GO_TO_PAGE = "go_to_page"
    GO_TO_START = "go_to_start"
    GO_TO_END = "go_to_end"
    SCROLL_UP = "scroll_up"
    SCROLL_DOWN = "scroll_down"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    SAVE_DOCUMENT = "save_document"
    UNDO = "undo"
    BOLD = "bold"
    ITALIC = "italic"
    FIND_TEXT = "find_text"


@dataclass(frozen=True, slots=True)
class Command:
    type: CommandType
    page: int | None = None
    # Search text for FIND_TEXT. The empty string is a sentinel meaning
    # "find was spoken, now listen for the search text" (see runtime).
    text: str | None = None

    def __post_init__(self) -> None:
        if (self.type is CommandType.GO_TO_PAGE) != (self.page is not None):
            raise ValueError("Only go_to_page commands must include a page number")
        if self.page is not None and self.page < 1:
            raise ValueError("Page number must be positive")
        if self.type is CommandType.FIND_TEXT:
            if self.text is None:
                raise ValueError("find_text commands must include search text")
        elif self.text is not None:
            raise ValueError("Only find_text commands must include search text")
