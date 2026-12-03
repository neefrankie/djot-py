from djot.common import Range

from .cursor import Cursor

def parse_raw_attribute(cursor: Cursor, pos: int, limit: int) -> Range | None:
    # re.compile(r'\{=[^\s{}`]+\}', flags=re.ASCII)
    # {=FORMAT}
    if pos < 0 or limit >= cursor.length or pos >= limit:
        return None

    if cursor.src[pos] != '{':
        return None

    start = pos

    pos += 1
    if cursor.char_at(pos) != '=':
        return None

    pos += 1
    fmt_start = pos

    fmt_len = cursor.read_raw_format(pos, limit)
    if not fmt_len:
        return None

    pos += fmt_len # to '}'

    if cursor.char_at(pos) != '}':
        return None

    return Range(
        start=start, # {
        end=pos, # }
    )