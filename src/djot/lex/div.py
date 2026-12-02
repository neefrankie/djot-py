from typing import NamedTuple

from djot.common import Range

from .cursor import Cursor

class DivStartToken(NamedTuple):
    colon_span: Range
    colons: str
    name_span: Range | None = None

def parse_opening_div(cursor: Cursor, pos: int) -> DivStartToken | None:
    if pos < 0 or pos >= cursor.length:
        return None

    if cursor.src[pos] != ':':
        return None

    # Equivalent to original regex (::::*)[ \t]*
    colon_len = cursor.count_char(':', pos)
    if colon_len < 3:
        return None

    colon_start = pos

    # After '::: '
    pos += colon_len
    pos += cursor.peek_indent(pos)

    name_start = pos
    name_len = cursor.read_div_name(pos)

    pos += name_len

    if not cursor.is_ahead_blank(pos):
        return None

    colon_span = Range(
        start=colon_start,
        end=colon_start + colon_len - 1, # js implementation includes trailing space. I don't think it was reasonable.
    )

    name_span = Range(
        start=name_start,
        end=name_start+name_len-1
    )

    colons = cursor.span_text(colon_span)

    return DivStartToken(
        colon_span=colon_span,
        colons=colons,
        name_span=name_span
    )

def parse_closing_div(cursor: Cursor, pos: int, borders: str) -> Range | None:
    # (::::*)[ \t]*\r?\n
    if pos < 0 or pos >= cursor.length:
        return None

    if not cursor.src.startswith(borders, pos):
        return None

    end_pos = pos + len(borders) - 1

    # Require strict equal to opener.
    if not cursor.is_ahead_blank(end_pos + 1):
        return None

    return Range(
        start=pos,
        end=end_pos
    )