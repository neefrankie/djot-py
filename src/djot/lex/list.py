from dataclasses import dataclass
from typing import List

from djot.common import (
    Range,
    ListStyle,
    OrdinalKind,
)

from .cursor import Cursor

@dataclass(slots=True, frozen=True)
class ListMarkerToken:
    marker_span: Range # '-', '(1)', '1)', '1.'
    styles: List[ListStyle]
    checkbox_span: Range | None = None # [ ], [x], [X]
    checked: bool = False

    @property
    def end_pos(self) -> int:
        # end position moves to the space char after marker.
        if self.checkbox_span:
            return self.checkbox_span.end + 1

        return self.marker_span.end + 1


_BULLET_MARKER = '+-*'
_TASK_CHECKER = {'[ ]', '[x]', '[X]'}
_LOWER_ROMAN = "ivxlcdm"
_UPPER_ROMAN = "IVXLCDM"

def parse_list(cursor: Cursor, pos: int, limit: int) -> ListMarkerToken | None:
        # _PATT_LIST_MARKER = re.compile(
        #     r'(:?[-*+:]'
        #     r'|\([0-9]+\)' # (1)
        #     r'|[0-9]+[.)]' #  1. or 1)
        #     r'|[ivxlcdmIVXLCDM]+[.)]' # i. or i)
        #     r'|\([ivxlcdmIVXLCDM]+\)' # (i)
        #     r'|[a-zA-Z][.)]' # a. or a) or A. or A)
        #     r'|\([a-zA-Z]\)' # (a) or (A)
        #     r')'
        #     r'[ \t\r\n]'
        # )
        # - [ ]
        # r'[*+-] \[[Xx ]\][ \t\r\n]' # - [ ] or - [X]

        # - item
        # * item
        # + item
        first_char = cursor.char_at(pos)
        if first_char is None:
            return None
        
        if first_char in _BULLET_MARKER:
            return _try_parse_bullet(cursor, pos, limit)

        # : term
        if first_char == ':':
            return _try_parse_term_def(cursor, pos, limit)

        # 1. item
        # 1) item
        # (1) item
        # Starting char could be:
        # - (
        # - 0-9
        # - a-zA-Z
        if is_ordered_start(first_char):
            return _try_parse_ordered(cursor, pos, limit)

        return None

def is_ordered_start(ch: str) -> bool:
    return (
        ch == '('
        or '0' <= ch <= '9'
        or 'a' <= ch <= 'z'
        or 'A' <= ch <= 'Z'
    )

def _try_parse_bullet(cursor: Cursor, pos: int, limit: int) -> ListMarkerToken | None:
    start = pos
    first_char = cursor.char_at(pos)
    assert first_char is not None
    
    pos += 1 # eat '*', '+', '-'
    if pos <= limit and not cursor.is_ws(pos):
        return None

    # '- ', '+ ', '* '
    pos += 1
    if pos <= limit and not cursor.is_left_bracket(pos):
        return ListMarkerToken(
            styles=[
                ListStyle.new_bullet(first_char)
            ],
            marker_span=Range(start, start),
        )

    # '- [ ] '
    left_bracket_pos = pos
    pos += 3 # at space after ]

    if pos > limit:
        return None

    if not cursor.is_ws(pos):
        return None

    checkbox_str = cursor.slice_text(left_bracket_pos, pos)
    if checkbox_str in _TASK_CHECKER:
        checker_char = checkbox_str[1]
        right_bracket_pos = pos - 1
        
        return ListMarkerToken(
            styles=[
                ListStyle.new_task(
                    marker=first_char,
                    checker=checker_char,
                )
            ],
            marker_span=Range(start, right_bracket_pos),
            checkbox_span=Range(left_bracket_pos, right_bracket_pos),
            checked=checkbox_str[1] != ' '
        )

    return None

def _try_parse_term_def(cursor: Cursor, pos: int, limit: int) -> ListMarkerToken | None:
    start = pos
    pos += 1
    if pos <= limit and not cursor.is_ws(pos):
        return None
    
    return ListMarkerToken(
        styles=[
            ListStyle.new_defition()
        ],
        marker_span=Range(start, start),
    )

def _try_parse_ordered(cursor: Cursor, pos: int, limit: int) -> ListMarkerToken | None:

    enclose = False

    start_pos = pos
    first_char = cursor.char_at(pos)
    if first_char is None:
        return None
    
    if first_char == '(':
        # (1)
        pos += 1
        content_start = pos
        enclose = True
    else:
        content_start = pos


    num_len = cursor.read_ordered_number(pos, limit)
    if not num_len:
        return None

    pos += num_len

    # If there's ( but not )
    if enclose and cursor.char_at(pos) != ')':
        return None

    if enclose:
        delim = '()'
    else:
        delim = cursor.src[pos] # ) or .

    content_end = pos

    pos += 1
    if not cursor.is_ws(pos):
        return None

    content = cursor.src[content_start:content_end]
    if not content:
        return None

    ordered_styles = classify_ordinal(content)
    if not ordered_styles:
        return None

    return ListMarkerToken(
        styles=[
            ListStyle.new_ordered(
                ordinal=k,
                delimiter=delim,
            )
            for k in ordered_styles
        ],
        marker_span=Range(start_pos, content_end),
    )

def classify_ordinal(ordinal: str) -> List[OrdinalKind]:
    if len(ordinal) == 1:
        if '0' <= ordinal <= '9':
            return [OrdinalKind.DECIMAL]
        
        if ordinal in _LOWER_ROMAN:
            return [
                OrdinalKind.ROMAN_LOWER,
                OrdinalKind.ALPHA_LOWER
            ]

        if ordinal in _UPPER_ROMAN:
            return [
                OrdinalKind.ROMAN_UPPER,
                OrdinalKind.ALPHA_UPPER
            ]

        if 'a' <= ordinal <= 'z':
            return [OrdinalKind.ALPHA_LOWER]
        if 'A' <= ordinal <= 'Z':
            return [OrdinalKind.ALPHA_UPPER]
        return []

    if all(c in _LOWER_ROMAN for c in ordinal):
        return [OrdinalKind.ROMAN_LOWER]

    if all (c in _UPPER_ROMAN for c in ordinal):
        return [OrdinalKind.ROMAN_UPPER]

    if all('a' <= c <= 'z' for c in ordinal):
        return [OrdinalKind.ALPHA_LOWER]

    if all('A' <= c <= 'Z' for c in ordinal):
        return [OrdinalKind.ALPHA_UPPER]

    return []