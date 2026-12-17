"""Deterministic normalization from recognized phrases to core commands."""

import re

from sonivox.commands import Command, CommandType

_ONES: dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
_TENS: dict[str, int] = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_FILLER: frozenset[str] = frozenset({"please", "kindly", "uh", "um", "uhm", "er", "well", "unk"})
_ONES_BY_VALUE: dict[int, str] = {value: word for word, value in _ONES.items() if value > 0}
_TENS_BY_VALUE: dict[int, str] = {value: word for word, value in _TENS.items()}


def number_words(number: int) -> str | None:
    """Return English words for 1-999 (e.g. 23 -> 'twenty three'), else None."""
    if number in _ONES_BY_VALUE:
        return _ONES_BY_VALUE[number]
    if 20 <= number < 100:
        tens, remainder = divmod(number, 10)
        words = _TENS_BY_VALUE[tens * 10]
        return f"{words} {_ONES_BY_VALUE[remainder]}" if remainder else words
    if 100 <= number < 1000:
        hundreds, remainder = divmod(number, 100)
        words = f"{_ONES_BY_VALUE[hundreds]} hundred"
        return f"{words} {number_words(remainder)}" if remainder else words
    return None


def grammar_phrases() -> list[str]:
    """Phrases a grammar-constrained recognizer may output.

    Built from the alias phrases plus every 'page N' form for N in 1-100.
    '[unk]' lets non-command speech be rejected instead of forced into a command.
    The 'prev' aliases are omitted: that word is missing from the small Vosk
    model vocabulary, so the recognizer would ignore those phrases anyway.
    """
    phrases = [
        phrase
        for phrase in CommandParser._ALIASES
        if "prev" not in phrase.split()
    ]
    for page in range(1, 101):
        words = number_words(page)
        assert words is not None
        phrases.extend((f"page {words}", f"go to page {words}", f"go to {words}"))
    # Bare search triggers: the runtime switches to free recognition for the
    # following utterance, which supplies the (unaligned) search text.
    phrases.extend(("find", "search", "search for"))
    phrases.append("[unk]")
    return phrases


def _parse_number_words(tokens: list[str]) -> int | None:
    """Parse a digit token or English number words (e.g. 'twenty three', 'one hundred five')."""
    if not tokens:
        return None
    if len(tokens) == 1 and tokens[0].isdigit():
        return int(tokens[0])

    total = 0
    current = 0
    seen = False
    for token in tokens:
        if token == "and":
            continue
        if token in _ONES:
            current += _ONES[token]
        elif token in _TENS:
            current += _TENS[token]
        elif token == "hundred":
            current = max(current, 1) * 100
        elif token.isdigit():
            current += int(token)
        else:
            return None
        seen = True
    return total + current if seen else None


class CommandParser:
    """Convert common phrase variants into normalized commands."""

    _ALIASES: dict[str, CommandType] = {
        "next": CommandType.NEXT_PAGE,
        "next page": CommandType.NEXT_PAGE,
        "go next": CommandType.NEXT_PAGE,
        "go to next page": CommandType.NEXT_PAGE,
        "forward": CommandType.NEXT_PAGE,
        "go forward": CommandType.NEXT_PAGE,
        "previous": CommandType.PREVIOUS_PAGE,
        "previous page": CommandType.PREVIOUS_PAGE,
        "prev": CommandType.PREVIOUS_PAGE,
        "prev page": CommandType.PREVIOUS_PAGE,
        "go previous": CommandType.PREVIOUS_PAGE,
        "go to previous page": CommandType.PREVIOUS_PAGE,
        "back": CommandType.PREVIOUS_PAGE,
        "go back": CommandType.PREVIOUS_PAGE,
        "zoom in": CommandType.ZOOM_IN,
        "zoom out": CommandType.ZOOM_OUT,
        "scroll up": CommandType.SCROLL_UP,
        "scroll down": CommandType.SCROLL_DOWN,
        "go to top": CommandType.GO_TO_START,
        "go to start": CommandType.GO_TO_START,
        "go to beginning": CommandType.GO_TO_START,
        "top of document": CommandType.GO_TO_START,
        "start of document": CommandType.GO_TO_START,
        "go to bottom": CommandType.GO_TO_END,
        "go to end": CommandType.GO_TO_END,
        "bottom of document": CommandType.GO_TO_END,
        "end of document": CommandType.GO_TO_END,
        "save": CommandType.SAVE_DOCUMENT,
        "save document": CommandType.SAVE_DOCUMENT,
        "save file": CommandType.SAVE_DOCUMENT,
        "undo": CommandType.UNDO,
        "bold": CommandType.BOLD,
        "make it bold": CommandType.BOLD,
        "italic": CommandType.ITALIC,
        "make it italic": CommandType.ITALIC,
    }

    def parse_search_target(self, phrase: str) -> str | None:
        """Normalize a free-recognition utterance into search text."""
        tokens = self._normalize(phrase)
        return " ".join(tokens) or None

    def parse(self, phrase: str) -> Command | None:
        tokens = self._normalize(phrase)
        if not tokens:
            return None

        find_command = self._parse_find(tokens)
        if find_command is not None:
            return find_command

        command_type = self._ALIASES.get(" ".join(tokens))
        if command_type is not None:
            return Command(command_type)

        page_tokens = self._page_number_tokens(tokens)
        if page_tokens is not None:
            page = _parse_number_words(page_tokens)
            return Command(CommandType.GO_TO_PAGE, page) if page and page > 0 else None
        return None

    @staticmethod
    def _normalize(phrase: str) -> list[str]:
        text = re.sub(r"[^\w\s]", " ", phrase.casefold().replace("-", " "))
        return [token for token in text.split() if token not in _FILLER]

    @staticmethod
    def _parse_find(tokens: list[str]) -> Command | None:
        """Parse 'find [text]' / 'search [for] [text]' (bare trigger -> text='')."""
        if tokens[0] == "find":
            rest = tokens[1:]
        elif tokens[0] == "search":
            rest = tokens[2:] if tokens[:2] == ["search", "for"] else tokens[1:]
        else:
            return None
        return Command(CommandType.FIND_TEXT, text=" ".join(rest))

    @staticmethod
    def _page_number_tokens(tokens: list[str]) -> list[str] | None:
        """Return the number tokens from 'page N', 'go to N', or 'go to page N' forms."""
        if tokens[:1] == ["page"] and len(tokens) > 1:
            return tokens[1:]
        if tokens[:3] == ["go", "to", "page"] and len(tokens) > 3:
            return tokens[3:]
        if tokens[:2] == ["go", "to"] and len(tokens) > 2:
            return tokens[2:]
        return None
