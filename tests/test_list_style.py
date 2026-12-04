import re
import string
import timeit
from typing import Final, List, NamedTuple
import unittest

from djot.common import (
    Range,
    BulletKind,
    CheckboxKind,
    OrdinalKind,
    OrderedListDelimiter,
    TaskListStyle,
    OrderedListStyle,
)

from djot.lex import (
    Cursor,
    ListMarkerToken,
    find,
)
from djot.lex.list import (
    try_parse_ordered,
)



# - [ ]
# - [x]
# - [X]
PATT_TASK_MARKER = re.compile(r'[+*-] \[[Xx ]\]')
PATT_DECIMAL_MARKER = re.compile(r'[(]?[0-9]+[).]')
PATT_DECIMAL = re.compile(r'[0-9]+')
PATT_LOWER_ROMAN_MARKER = re.compile(r'[(]?[ivxlcdm][).]')
PATT_LOWER_ALPHA = re.compile(r'[a-z]+')
PATT_UPPER_ROMAN_MARKER = re.compile(r'[(]?[IVXLCDM][).]')
PATT_UPPER_ALPHA = re.compile(r'[A-Z]+')
PATT_MULTI_LOWER_ROMAN_MARKER = re.compile(r'[(]?[ivxlcdm]+[).]')
PATT_MULTI_UPPER_ROMAN_MARKER = re.compile(r'[(]?[IVXLCDM]+[).]')
PATT_LOWER_ALPHA_MARKER = re.compile(r'[(]?[a-z]+[).]')
PATT_UPPER_ALPHA_MARKER = re.compile(r'[(]?[A-Z]+[).]')

def normalize_list_style(marker: str) -> List[str]:
    """
    Standard list styles are:
    +, -, *
    -X
    (1), 1), 1.
    (i), i), i.
    (a), a), a.
    (A), A), A.
    """
    if marker in '+-*':
        return [marker]

    #  - [ ], - [x], - [X] -> -X
    if PATT_TASK_MARKER.match(marker):
        return [marker[0]+'X']

    # (2), 3) 4. -> (1), 1), 1.
    if PATT_DECIMAL_MARKER.match(marker):
        return [PATT_DECIMAL.sub('1', marker)]

    # (v), v), v. -> (i), i), i. or (a), a), a.
    if PATT_LOWER_ROMAN_MARKER.match(marker):
        return [
            PATT_LOWER_ALPHA.sub('i', marker),
            PATT_LOWER_ALPHA.sub('a', marker)
        ]

    # (V), V), V. -> (I), I), I. or (A), A), A.
    if PATT_UPPER_ROMAN_MARKER.match(marker):
        return [
            PATT_UPPER_ALPHA.sub('I', marker),
            PATT_UPPER_ALPHA.sub('A', marker)
        ]

    # (iv), iv), iv. -> (i), i), i.
    if PATT_MULTI_LOWER_ROMAN_MARKER.match(marker):
        return [
            PATT_LOWER_ALPHA.sub('i', marker),
        ]

    # (IV), IV), IV. -> (I), I), I.
    if PATT_MULTI_UPPER_ROMAN_MARKER.match(marker):
        return [
            PATT_UPPER_ALPHA.sub('I', marker),
        ]

    # (b), b), b. -> (a), a), a.
    if PATT_LOWER_ALPHA_MARKER.match(marker):
        return [
            PATT_LOWER_ALPHA.sub('a', marker)
        ]

    # (B), B), B. -> (A), A), A.
    if PATT_UPPER_ALPHA_MARKER.match(marker):
        return [
            PATT_UPPER_ALPHA.sub('A', marker)
        ]

    return []

PATT_LIST_MARKER = re.compile(
    r'(:?[-*+:]'
    r'|\([0-9]+\)' # (1)
    r'|[0-9]+[.)]' #  1. or 1)
    r'|[ivxlcdmIVXLCDM]+[.)]' # i. or i)
    r'|\([ivxlcdmIVXLCDM]+\)' # (i)
    r'|[a-zA-Z][.)]' # a. or a) or A. or A)
    r'|\([a-zA-Z]\)' # (a) or (A)
    r')'
    r'[ \t\r\n]'
)

PATT_TASK_LIST_MARKER = re.compile(r'[*+-] \[[Xx ]\][ \t\r\n]')

def find_list_marker(cursor: Cursor, pos: int):
    m = find(cursor.src, PATT_LIST_MARKER, pos)
    if m is None:
        return None

    sp = m.start
    ep = m.end
    marker = cursor.src[sp:ep]

    mtask = find(cursor.src, PATT_TASK_LIST_MARKER, pos)
    if mtask is not None:
        marker = cursor.src[mtask.start:mtask.start+5]

    styles = normalize_list_style(marker)

    return Range(sp, ep-1), styles


ROMAN_LOWER: Final = frozenset('ivxlcdm')
ROMAN_UPPER: Final = frozenset('IVXLCDM') 
    
def maybe_ordered_list_item(reader: Cursor, pos: int, limit: int) -> ListMarkerToken | None:

    nums = maybe_ol_items(reader, pos, limit)
    if not nums:
        return None

    # If there are multiple numbering style candiates,
    # and they are all valid, their num_len should be the same.
    if len(set([num.num_len for num in nums])) > 1:
        return None

    len_num = nums[0].num_len
    delim = nums[0].delimiter

    length = len_num + len(delim.value)

    start = pos
    pos += length # space

    if is_none_or_whitespace(reader, pos):
        

        return ListMarkerToken(
            style=OrderedListStyle(
                ordinals=[
                    num.ordinal
                    for num in nums
                ],
                delimiter=delim,
            ),
            marker_span=Range(start, pos-1),
        )

    return None

class OrderedNumbering(NamedTuple):
    ordinal: OrdinalKind
    num_len: int
    delimiter: OrderedListDelimiter

def maybe_ol_items(
    reader: Cursor,
    pos: int,
    limit: int
) -> List[OrderedNumbering]:
    first = reader.char_at(pos)

    start_paren = first == '('
    if start_paren:
        pos += 1
        first = reader.char_at(pos)

    if first is None:
        return []

    ordinals = get_ordinal_kinds(first)

    if not ordinals:
        return []

    result = [
        get_ordered_numbering(
            reader, 
            ordinal=ordinal, 
            start_paren=start_paren, 
            pos=pos, 
            limit=limit,
        )
        for ordinal in ordinals
    ]

    return [
        result
        for result in result
        if result is not None
    ]

def get_ordered_numbering(
    reader: Cursor, 
    ordinal: OrdinalKind,
    start_paren: bool,  
    pos: int, 
    limit: int
) -> OrderedNumbering | None:
    len_num = count_ordered_list_digits(reader, ordinal, pos, limit)
    
    pos += len_num
    post_num = reader.char_at(pos)
    if post_num is None:
        return None

    if start_paren:
        if post_num == ')':
            return OrderedNumbering(
                ordinal,
                len_num,
                OrderedListDelimiter.TWO_PARENS
            )
    elif post_num == ')':
        return OrderedNumbering(
            ordinal,
            len_num,
            OrderedListDelimiter.PAREN
        )
    elif post_num == '.':
        return OrderedNumbering(
            ordinal,
            len_num,
            OrderedListDelimiter.PERIOD
        )

    return None

def is_none_or_whitespace(cursor: Cursor, pos: int) -> bool:
    ch = cursor.char_at(pos)
    if ch is None:
        return True

    return ch in cursor.WHITESPACE


def get_ordinal_kinds(ch: str) -> List[OrdinalKind]:
    if ch in string.digits:
        return [OrdinalKind.DECIMAL]
    
    if ch in ROMAN_LOWER:
        return [
            OrdinalKind.ROMAN_LOWER,
            OrdinalKind.ALPHA_LOWER
        ]
    
    if ch in ROMAN_UPPER:
        return [
            OrdinalKind.ROMAN_UPPER,
            OrdinalKind.ALPHA_UPPER
        ]
    
    if ch in string.ascii_lowercase:
        return [OrdinalKind.ALPHA_LOWER]
    
    if ch in string.ascii_uppercase:
        return [OrdinalKind.ALPHA_UPPER]

    return []

def count_ordered_list_digits(reader: Cursor, num_style: OrdinalKind, start: int, end: int) -> int:
    match num_style:
        case OrdinalKind.DECIMAL:
            return count_decimal(reader, start, end)
        case OrdinalKind.ALPHA_LOWER:
            return count_alpha_lower(reader, start, end)
        case OrdinalKind.ALPHA_UPPER:
            return count_alpha_upper(reader, start, end)
        case OrdinalKind.ROMAN_LOWER:
            return count_roman_lower(reader, start, end)
        case OrdinalKind.ROMAN_UPPER:
            return count_roman_upper(reader, start, end)

def count_decimal(reader: Cursor, start: int, end: int) -> int:
    i = start
    while i < end:
        ch = reader.char_at(i)
        if ch is None:
            break
        if ch not in string.digits:
            break
        i += 1

    return i - start

def count_alpha_lower(reader: Cursor, start: int, end: int) -> int:
    i = start
    while i < end:
        ch = reader.char_at(i)
        if ch is None:
            break
        if ch not in string.ascii_lowercase:
            break
        i += 1

    return i - start

def count_alpha_upper(reader: Cursor, start: int, end: int) -> int:
    i = start
    while i < end:
        ch = reader.char_at(i)
        if ch is None:
            break
        if ch not in string.ascii_uppercase:
            break
        i += 1

    return i - start

def count_roman_lower(reader: Cursor, start: int, end: int) -> int:
    i = start
    while i < end:
        ch = reader.char_at(i)
        if ch is None:
            break
        if ch not in ROMAN_LOWER:
            break
        i += 1

    return i - start

def count_roman_upper(reader: Cursor, start: int, end: int) -> int:
    i = start
    while i < end:
        ch = reader.char_at(i)
        if ch is None:
            break
        if ch not in ROMAN_UPPER:
            break
        i += 1

    return i - start

def alpha_to_number(s: str) -> int:
    d0 = ord('a') if s.islower() else ord('A')
    result = 0
    for i, ch in enumerate(reversed(s)):
        digit = ord(ch) - d0 + 1   # A=1, B=2, ..., Z=26
        result += digit * (26 ** i)
    return result

def roman_to_digit(d: str) -> int:
    match d:
        case 'i' | 'I':
            return 1
        case 'v' | 'V':
            return 5
        case 'x' | 'X':
            return 10
        case 'l' | 'L':
            return 50
        case 'c' | 'C':
            return 100
        case 'd' | 'D':
            return 500
        case 'm' | 'M':
            return 1000
        case _:
            raise ValueError(f'Invalid Roman numeral character: {d}')

def roman_to_number(s: str) -> int:
    prev = 0
    sum = 0
    for d in reversed(s):
        v = roman_to_digit(d)
        if v < prev:
            sum -= v
        else:
            sum += v
        prev = v

    return sum

def parse_ordered_number(numbering: OrdinalKind, n: str) -> int:
    match numbering:
        case OrdinalKind.DECIMAL:
            return int(n)
        case OrdinalKind.ALPHA_LOWER | OrdinalKind.ALPHA_UPPER:
            return alpha_to_number(n)
        case OrdinalKind.ROMAN_LOWER | OrdinalKind.ROMAN_UPPER:
            return roman_to_number(n)

class TestPerf(unittest.TestCase):
    def test_maybe(self):
        cursor = Cursor('v. ')
        t = timeit.timeit(lambda: maybe_ordered_list_item(cursor, 0, 3), number=1000)
        print(f'mybe_ordered_list_item perf: {t}')

    def test_parse_ordered(self):
        cursor = Cursor('v. ')
        t = timeit.timeit(lambda: try_parse_ordered(cursor, 0, 3), number=1000)
        print(f'try_parse_ordered perf: {t}')

    def test_norm(self):
        cursor = Cursor('v. ')
        t = timeit.timeit(lambda: find_list_marker(cursor, 0), number=1000)
        print(f'normalize_list_style perf: {t}')

class TestParseOL(unittest.TestCase):
    def test_roman(self):
        cases = [
            (
                'i. ',
                #012
                [
                    OrderedNumbering(
                        ordinal=OrdinalKind.ROMAN_LOWER, 
                        num_len=1, delimiter=OrderedListDelimiter.PERIOD,
                    ),
                    OrderedNumbering(
                        ordinal=OrdinalKind.ALPHA_LOWER,
                        num_len=1,
                        delimiter=OrderedListDelimiter.PERIOD
                    )
                ]
            ),
            (
                'iv. ',
                #012
                [
                    OrderedNumbering(
                        ordinal=OrdinalKind.ROMAN_LOWER, 
                        num_len=2, delimiter=OrderedListDelimiter.PERIOD,
                    ),
                    OrderedNumbering(
                        ordinal=OrdinalKind.ALPHA_LOWER,
                        num_len=2,
                        delimiter=OrderedListDelimiter.PERIOD
                    )
                ]
            ),
            (
                'ia. ',
                #012
                [
                    OrderedNumbering(
                        ordinal=OrdinalKind.ALPHA_LOWER,
                        num_len=2,
                        delimiter=OrderedListDelimiter.PERIOD
                    )
                ]
            )
        ]

        for text, expected in cases:
            cursor = Cursor(text)
            numerings = maybe_ol_items(cursor, 0, len(text))
            self.assertEqual(numerings, expected)



class TestNormalize(unittest.TestCase):
    def test_normalize(self):
        cases = [
            (
                'v.',
                [
                    'i.',
                    'a.'
                ]
            ),
            (
                '(iv)',
                [
                    '(i)'
                ]
            ),
            (
                'bb)',
                [
                    'a)'
                ]
            )
        ]

        for text, expected in cases:
            with self.subTest(text):
                actual = normalize_list_style(text)
                self.assertEqual(actual, expected)

class TestListStyles(unittest.TestCase):

    def test_task(self):
        current = TaskListStyle(
                bullet=BulletKind.PLUS,
                checkbox=CheckboxKind.LOWER_X
            )
    
        incoming = TaskListStyle(
            bullet=BulletKind.PLUS,
            checkbox=CheckboxKind.EMPTY
        )

        ok = current.intersect(incoming)
        self.assertTrue(ok)

    def test_ordered(self):
        current = OrderedListStyle(
            ordinals=[OrdinalKind.ROMAN_LOWER, OrdinalKind.ALPHA_LOWER],
            delimiter=OrderedListDelimiter.PERIOD
        )

        incoming = OrderedListStyle(
            ordinals=[OrdinalKind.ALPHA_LOWER],
            delimiter=OrderedListDelimiter.PERIOD
        )

        ok = current.intersect(incoming)

        self.assertTrue(ok)
        self.assertEqual(
            current,
            OrderedListStyle(
                ordinals=[OrdinalKind.ALPHA_LOWER],
                delimiter=OrderedListDelimiter.PERIOD
            )
        )


    

if __name__ == '__main__':
    unittest.main()