import re
from typing import Optional

from djot.common import (
    Range,
)
from djot.event import (
    Event,
    InlineContainer,
    InlineLeaf,
)
from djot.lex import (
    parse_autolink,
)
from .matcher import Matcher
from .state import InlineState

_RE_EMAIL = re.compile(r'[^:]@')
_RE_URL = re.compile(r'[a-zA-Z]:/')

def is_email(s: str) -> bool:
    return _RE_EMAIL.search(s) is not None

def is_url(s: str) -> bool:
    return _RE_URL.search(s) is not None

class LessthanMatcher(Matcher):
    """
    A URL or email address that is enclosed in `<...>`
    will hyperlinked. The content between pointy braces
    is treated literally (backbalsh-esacpes may not be used)

    ```
    <https://pandoc.org/lua-filters>
    <me@example.com>
    ```

    The URL or email address may not contain a newline.
    """

    def __call__(self, state: InlineState, pos: int, endpos: int) -> Optional[int]:
        span = parse_autolink(state.cursor, pos, endpos)
        
        if span is None:
            return None

        url = state.cursor.slice_text(span.start+1, span.end)

        if is_email(url):
            state.push_event(
                Event.enter(
                    Range(span.start, span.start),
                    InlineContainer.EMAIL
                )
            ) # <
            state.push_event(
                Event.leaf(
                    Range(span.start+1, span.end-1),
                    InlineLeaf.STR
                )
            ) # email
            state.push_event(
                Event.exit(
                    Range(span.end, span.end), 
                    InlineContainer.EMAIL
                )
            ) # >
            return span.end+1 # after  >
        
        if is_url(url):
            state.push_event(
                Event.enter(
                    Range(span.start, span.start),
                    InlineContainer.URL
                )
            ) # <
            state.push_event(
                Event.leaf(
                    Range(span.start+1, span.end-1),
                    InlineLeaf.STR
                )
            ) # url
            state.push_event(
                Event.exit(
                    Range(span.end, span.end),
                    InlineContainer.URL
                )
            ) # >
            return span.end+1 # after >
        
        return None