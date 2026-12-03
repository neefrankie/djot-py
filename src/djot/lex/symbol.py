from djot.common import (
    Range,
)
from .cursor import Cursor

def parse_symbol(cursor: Cursor, pos: int, limit: int) -> Range | None:
    # :smiley:
    # re.compile(r':[\w_+-]+:', flags=re.ASCII)
    if pos < 0 or limit >= cursor.length or pos > limit:
        return None
    
    if cursor.char_at(pos) != ':':
        return None

    start = pos

    pos += 1
    sym_len = cursor.read_symbol(pos, limit)
    if not sym_len:
        return None

    return Range(start, start + sym_len + 1)