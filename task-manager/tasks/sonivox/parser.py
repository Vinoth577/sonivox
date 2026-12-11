"""Deterministic normalization from recognized phrases to core commands."""

import re

from sonivox.commands import Command, CommandType


class CommandParser:
    """Convert common phrase variants into normalized commands."""

    _ALIASES: dict[str, CommandType] = {
        "next": CommandType.NEXT_PAGE,
        "next page": CommandType.NEXT_PAGE,
        "go next": CommandType.NEXT_PAGE,
        "go to next page": CommandType.NEXT_PAGE,
        "previous": CommandType.PREVIOUS_PAGE,
        "previous page": CommandType.PREVIOUS_PAGE,
        "go previous": CommandType.PREVIOUS_PAGE,
        "go to previous page": CommandType.PREVIOUS_PAGE,
        "zoom in": CommandType.ZOOM_IN,
        "zoom out": CommandType.ZOOM_OUT,
    }
    _PAGE_PATTERNS = (
        re.compile(r"^(?:go to )?page (\d+)$"),
        re.compile(r"^go to (\d+)$"),
    )

    def parse(self, phrase: str) -> Command | None:
        normalized = " ".join(phrase.casefold().strip().split())
        if not normalized:
            return None

        command_type = self._ALIASES.get(normalized)
        if command_type is not None:
            return Command(command_type)

        for pattern in self._PAGE_PATTERNS:
            match = pattern.fullmatch(normalized)
            if match:
                page = int(match.group(1))
                return Command(CommandType.GO_TO_PAGE, page) if page > 0 else None
        return None
