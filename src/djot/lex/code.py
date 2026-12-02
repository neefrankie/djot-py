from typing import NamedTuple

from djot.common.range import Range
from .cursor import Cursor


class CodeStartToken(NamedTuple):
    border_span: Range
    borders: str
    lang_span: Range | None = None
    is_raw: bool = False

def parse_opening_code(cursor: Cursor, pos: int) -> CodeStartToken | None:
    # (~~~~*|````*)([ \t]*)([^ \t\r\n`]*)[ \t]*\r?\n
    border_char = cursor.char_at(pos)
    if border_char is None or border_char not in '`~':
        return None
    
    border_char = cursor.src[pos]

    border_start = pos
    border_len = cursor.count_char(border_char, pos)

    if border_len < 3:
        return None

    
    pos += border_len
    pos += cursor.peek_indent(pos)

    lang_start = pos
    lang_len = cursor.read_code_lang(pos)

    pos += lang_len

    if not cursor.is_ahead_blank(pos):
        return None

    border_span = Range(
        start=border_start,
        end=border_start + border_len - 1,
    )
    is_raw = cursor.char_at(lang_start) == '='

    token = CodeStartToken(
        border_span=border_span,
        borders=cursor.span_text(border_span),
        lang_span=Range(
            start=lang_start,
            end=lang_start + lang_len - 1
        ) if lang_len > 0 else None,
        is_raw=is_raw,
    )

    return token

def parse_closing_code(cursor: Cursor, pos: int, borders: str) -> Range | None:
    # (~~~~*|````*)[ \t]*\r?\n
    if pos < 0 or pos >= cursor.length:
        return None

    if not cursor.src.startswith(borders, pos):
        return None

    end_pos = pos + len(borders) - 1

    if not cursor.is_ahead_blank(end_pos + 1):
        return None

    return Range(
        start=pos,
        end=end_pos,
    )