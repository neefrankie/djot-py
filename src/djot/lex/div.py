from typing import NamedTuple

from djot.common import Range

from .cursor import Cursor

class DivStartToken(NamedTuple):
    colon_span: Range
    colons: str
    name: str | None = None

def parse_opening_div(cursor: Cursor, pos: int) -> DivStartToken | None:
    if pos < 0 or pos >= cursor.length:
        return None

    if cursor.src[pos] != ':':
        return None

    # Equivalent to original regex (::::*)[ \t]*
    n_colons = cursor.count_char(':', pos)
    if n_colons < 3:
        return None

    colon_start = pos

    # After '::: '
    pos += n_colons
    pos += cursor.skip_space(pos)
    
    name_len = cursor.read_div_name(pos)
    name_start = pos

    pos += name_len

    if not cursor.is_ahead_blank(pos):
        return None

    colon_span = Range(
        start=colon_start,
        end=name_start-1
    )

    colons = cursor.span_text(colon_span).strip()
    name = cursor.src[name_start:name_start+name_len]

    return DivStartToken(
        colon_span=colon_span,
        colons=colons,
        name=name if name else None,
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