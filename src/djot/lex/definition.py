from typing import NamedTuple

from djot.common import Range

from .cursor import Cursor

class FnDefToken(NamedTuple):
    label_span: Range
    end_pos: int

class RefDefToken(NamedTuple):
    label_span: Range
    label: str
    value_span: Range | None = None

def parse_footnote_definition(cursor: Cursor, pos: int, endpos: int) -> FnDefToken | None:
    # \[\^([^\]]+)\]:[ \t\r\n]
    # '[^foo]: '
    if pos < 0 or endpos >= cursor.length or pos >= endpos:
        return None

    # After [, there should be at least a ^, and a label char.
    if pos + 2 > endpos:
        return None
    
    if cursor.char_at(pos) != '[':
        return None

    pos += 1
    if cursor.char_at(pos) != '^':
        return None

    pos += 1 # after ^
    label_start = pos

    label_len = cursor.read_bracketed_label(pos, endpos) # between [^ and ]
    if not label_len:
        return None

    pos += label_len # to ]
    right_bracket = pos

    if cursor.char_at(right_bracket) != ']':
        return None

    pos += 1 # at :

    if cursor.char_at(pos) != ':':
        return None

    pos += 1 # space after :
    if not cursor.is_ws(pos):
        return None

    return FnDefToken(
        label_span=Range(label_start, right_bracket-1), # foo
        end_pos=pos # space aftr :
    )


def parse_reference_definition(cursor: Cursor, pos: int, endpos: int):
    # \[([^\]\r\n]*)\]:([ \t]+[^ \t\r\n]*|)[\r\n]
    # The pipe in [ \t]+[^ \t\r\n]*| means the first part is optional.
    # [google]: https://google.com
    if pos < 0 or endpos >= cursor.length or pos >= endpos:
        return None

    if cursor.char_at(pos) != '[':
        return None

    start = pos
    pos += 1

    label_len = cursor.read_bracketed_label(pos, endpos)
    if not label_len:
        return None

    pos += label_len # to ]
    right_bracket = pos # ]

    if cursor.char_at(pos) != ']':
        return None

    pos += 1

    if cursor.char_at(pos) != ':':
        return None

    pos += 1 # space or newline after :
    if not cursor.is_ws(pos):
        return None

    label_span = Range(start, right_bracket) # includs the []
    label = cursor.slice_text(start+1, right_bracket)

    if cursor.is_newline(pos): # [foo]:\n
        return RefDefToken(label_span, label, None)

    # Value should start at first char after ': '.
    pos += cursor.peek_indent(pos)

    # Skip any leading space.
    val_start = pos

    val_len = cursor.read_non_whitespace(pos, endpos)

    pos += val_len # whitespace
    if not cursor.is_newline(pos):
        return None

    val_span = Range(val_start, pos-1) if pos > val_start else None

    return RefDefToken(label_span, label, val_span)