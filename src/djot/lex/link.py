from djot.common import (
    Range,
)

from .cursor import Cursor

def parse_autolink(cursor: Cursor, pos: int, endpos: int) -> Range | None:

    # <([^<>\s]+)>
    # <https://pandoc.org/lua-filters>
    # <me@example.com>
    if pos < 0 or endpos >= cursor.length or pos > endpos:
        return None

    if cursor.char_at(pos) != '<':
        return None

    start = pos
    pos += 1 # consume '<'
    url_len = cursor.read_link(pos, endpos) # between '<' and '>'

    if not url_len:
        return None

    return Range(start, start + url_len + 1)