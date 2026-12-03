import copy
from typing import Optional

from djot.common import (
    Range,
)
from djot.lex import (
    parse_symbol,
)
from djot.event import (
    Event,
    InlineLeaf,
)
from .matcher import Matcher
from .state import InlineState

class ColonMatcher(Matcher):

    def __call__(self, state: InlineState, pos: int, endpos: int) -> Optional[int]:
        """Symbol
    
        Surrounding a word with `:` signs creates a "symbol," which by
        default is just rendered literally but may be treated specially
        by a filter.

        My reaction is :+1: :smiley:.
        """
        
        sym_span = parse_symbol(state.cursor, pos, endpos)
        if sym_span:
            state.events.append(
                Event.leaf(
                    copy.copy(sym_span), # :sym:
                    InlineLeaf.SYMBOL
                )
            ) 
            return sym_span.end + 1 # after closing :
        
        state.events.append(
            Event.leaf(
                Range(pos, pos),
                InlineLeaf.STR
            )
        ) # : is plain text.
        return pos+1