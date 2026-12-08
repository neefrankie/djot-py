from djot.ast import OLStyle
from djot.common import (
    OrderedListDelimiter,
    OrdinalKind,
)

def format_number(num: int, style: OLStyle) -> str:
    num_str = number_to_str(num, style.ordinal)

    match style.delimiter:
        case OrderedListDelimiter.PAREN:
            return f'{num_str})'
        case OrderedListDelimiter.PERIOD:
            return f'{num_str}.'
        case OrderedListDelimiter.TWO_PARENS:
            return f'({num_str})'

def number_to_str(num: int, kind: OrdinalKind) -> str:
    match kind:
        case OrdinalKind.DECIMAL:
            return str(num)
        case OrdinalKind.ALPHA_LOWER:
            return number_to_alpha(num, 'a')
        case OrdinalKind.ALPHA_UPPER:
            return number_to_alpha(num, 'A')
        case OrdinalKind.ROMAN_LOWER:
            return number_to_roman(num).lower()
        case OrdinalKind.ROMAN_UPPER:
            return number_to_roman(num).upper()

def number_to_alpha(num: int, style: str) -> str:

    d0 = ord('a') if style.islower() else ord('A') # 97 for a, 65 for A

    num_str = []

    while num > 0:
        num, rem = divmod(num - 1, 26)
        num_str.append(chr(d0 + rem))

    return ''.join(reversed(num_str))

def number_to_roman(x: int) -> str:
    if x < 0 or x >= 4000:
        return "?"

    rom = ""
    while x > 0:
        if x >= 1000:
            rom += 'M'
            x -= 1000
        elif x >= 900:
            rom += 'CM'
            x -= 900
        elif x >= 500:
            rom += 'D'
            x -= 500
        elif x >= 400:
            rom += 'CD'
            x -= 400
        elif x >= 100:
            rom += 'C'
            x -= 100
        elif x >= 90:
            rom += 'XC'
            x -= 90
        elif x >= 50:
            rom += 'L'
            x -= 50
        elif x >= 40:
            rom += 'XL'
            x -= 40
        elif x >= 10:
            rom += 'X'
            x -= 10
        elif x == 9:
            rom += 'IX'
            x -= 9
        elif x >= 5:
            rom += 'V'
            x -= 5
        elif x == 4:
            rom += 'IV'
            x -= 4
        elif x >= 1:
            rom += 'I'
            x -= 1
    return rom