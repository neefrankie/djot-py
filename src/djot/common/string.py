import re
import string
from typing import Final

# In Python, str.isalnum() includes isalpha(), isdecimal(), isdigit().
# They are not exactly identifical to regex defined in djot.js:
# r'[a-zA-Z0-9_:-]'
# For isalpha, 'µ'.isalpha() since non-ASCII characters can be considered alphabetical too
# For isdecimal and isdigit, number in other language is also true
# This actually equals string.ascii_letters + string.digits + '_:-'
# Here's a strict version of ASCII char set permitted in key, bare value, id/class value.
# Corresponds to regex r'[a-zA-Z0-9_:-]'
ASCII_NAME_CHARS: Final = frozenset(string.ascii_letters + string.digits + "_:-")

ASCII_WHITESPACE = ' \t\n\r\x0c'

# Equivalent to JS regex `\w`, or [A-Za-z0-9_]
WORD_CHARS: Final = frozenset(string.ascii_letters + string.digits + '_')

PATT_WHITESPACE = re.compile(r'[ \t\r\n]+')

def normalize_whitespace(s: str) -> str:
    return PATT_WHITESPACE.sub(' ', s.strip())

def newline_to_space(s: str) -> str:
    return s.replace('\r', ' ').replace('\n', ' ')

def drop_newline(s: str) -> str:
    return s.replace('\r', '').replace('\n', '')

def is_name_char(c: str) -> bool:
    return c in ASCII_NAME_CHARS

def is_word_char_at_end(s: str) -> bool:
    return len(s) > 0 and s[-1] in WORD_CHARS

def is_ascii_punctuation(c: str) -> bool:
    """
    Checks if the value is an ASCII punctuation character.
    
    Implement Rust char::is_ascii_punctuation()
    """
    return c in string.punctuation

def is_ascii_whitespace(c: str) -> bool:
    """
    Checks if the value is an ASCII whitespace character:
    U+0020 SPACE, 
    U+0009 HORIZONTAL TAB, \t, 
    U+000A LINE FEED, \n,
    U+000C FORM FEED, \f, or 
    U+000D CARRIAGE RETURN \r
    
    Implement Rust char::is_ascii_whitespace()
    Matches: space, tab, linefeed, carriage return and formfeed.
    """
    return c in ASCII_WHITESPACE

def is_lower_alpha(c: str) -> bool:
    return 'a' <= c <= 'z'

def is_upper_alpha(c: str) -> bool:
    return 'A' <= c <= 'Z'

def is_digit(c: str) -> bool:
    return '0' <= c <= '9'

def is_alnum(ch: str) -> bool:
    return (
        '0' <= ch <= '9'
        or 'a' <= ch <= 'z'
        or 'A' <= ch <= 'Z'
    )


def unescape_djot(s: str) -> str:
    """
    Turn Djot-escaped string to plain text
    
    Used when rendering to convert Djot-escaped value in attributes list back to plain string.
    
    Examples:
        >>> unescape_djot('foo\\"bar')
        'foo"bar'
        >>> unescape_djot('foo\\\\bar')
        'foo\\bar'
        >>> unescape_djot('foo\\*bar')
        'foo*bar'
    """
    return ''.join(attribute_value_parts(s))


def attribute_value_parts(s: str):
    """
    Yields parts of unescaped string.
    """
    start = 0 # start of current slice
    i = 0 # start of find index.

    while i < len(s):
        j = s.find('\\', i) # find next backslash
        if j == -1:
            # No more backslashes
            yield s[start:]
            break

        # char after backslash
        if j + 1 < len(s):
            if s[j + 1] == '\\':
                # Unescape backslash
                yield s[i:j + 1]
                start = j + 2
                i = j + 2
            elif is_ascii_punctuation(s[j + 1]):
                # Unscape punctuation
                yield s[start:j]
                start = j + 1
                i = j + 1
            else:
                i = j + 1
        else:
            yield s[start:]
            break