from dataclasses import dataclass, field
import re
import string
from typing import Final, Iterator, List, NamedTuple, Optional

from djot.common import Range

@dataclass(slots=True, frozen=True)
class MatchedRange:
    start: int
    end: int
    captures: List[str] = field(default_factory=list)

    
# The TS version `find` is is a hack of JS regular expression,
# which is already implemented by Python re.Pattern.search.
def find(
    subject: str, 
    patt: re.Pattern, 
    startpos: int, 
    endpos: int | None = None
) -> MatchedRange | None:
    """
    In djot.js, the find function is implemented by JS regular expression.

    It first creates new RegExp(patt, 'yd'), which means that match must start at the RegExp.lastIndex property.
    When you can `find`, it will set `patt.lastIndex = startpos` to enfore a `^` behavior.
    In Python, it is equivalent to `match` rather than `search`.
    """
    if endpos is not None:
        m = patt.match(subject, startpos, endpos + 1)
    else:
        m = patt.match(subject, startpos)

    if m:
        return MatchedRange(
            start=m.start(), # start of whole match.
            end=m.end()-1, # the last char of whole match.
            captures=list(m.groups()) # Match.groups() returns a tuple containing string or None.
        )

class LineContext(NamedTuple):
    start: int = 0 # current line start position in global text.
    end: int = 0

    def __repr__(self) -> str:
        return f'Line(start={self.start}, end={self.end})'

def normalize_text(text: str) -> str:
    text = text.replace('\r\n', '\n')
    if text and text[-1] != '\n':
        text += '\n'

    return text

class Cursor:

    # Match the whole line:
    # A pipe, followed by anything but new line, ended with a pipe.
    _PATT_TABLE_ROW = re.compile(r'(\|[^\r\n]*\|)[ \t]*\r?\n')
    # Match optional :, followed by at least one or more -,
    # followed by optional :, followed by optinal space/tab,
    # followed by pipe, followed by optional space.
    _PATT_ROW_SEP = re.compile(r'(:?)--*(:?)([ \t]*\|[ \t]*)')
    _PATT_NEXT_BAR_OR_TICK = re.compile(r'[^`|\r\n]*(?:[|]|`+)')
    _PATT_WORD = re.compile(r'\w+\s')

    # Inline
    _RE_SPECIAL = re.compile(
        r'''[\r\n"'()*+.:<=\[\\\]^_`${}~-]'''
    )
    # {=FORMAT}
    _FORMAT_EXCLUDES = ' \t\r\n\v\f{}`'
    _ANGLE_BRACKETS = '<>'
    _SYMBOL_CHARS: Final = frozenset(string.ascii_letters + string.digits + "_+-")
    _DELIMITERS = '_*~^+=\'"-'
    _WHITESPACE = ' \t\r\n'
    _SPACE_TAB = ' \t'
    _DIV_NAME_CHARS: Final = frozenset(string.ascii_letters + string.digits + "-")
    _DOT_PAREN = ').'
    
    def __init__(self, src: str) -> None:
        self.src = normalize_text(src)
        
        self.length = len(self.src)

        # Current line context
        self._pos = -1
        # Indentation from line start to a block's first non-space character
        self._indent = 0
        self._line_start = -1

        self._line_ctx = LineContext(
            start=0,
            end=0
        )
        self._next_line_start: int = 0

    def __repr__(self) -> str:
        return f'Cursor(line={self._line_ctx}, indent={self.indent})'

    @property
    def current_line(self) -> LineContext:
        return self._line_ctx

    @property
    def line_start(self) -> int:
        return self._line_ctx.start

    @property
    def line_end(self) -> int:
        return self._line_ctx.end

    @property
    def indent(self) -> int:
        return self._indent

    @property
    def is_eol_reached(self) -> bool:
        return self._pos == self.line_end

    @property
    def pos(self) -> int:
        return self._pos

    def new_span(self, start: int, end: int) -> Range:
        return Range(
            start=min(start, self.length-1),
            end=min(end, self.length-1)
        )

    def span_text(self, span: Range) -> str:
        return self.src[span.start:span.end+1]

    def line_text(self, line: LineContext) -> str:
        return self.src[line.start:line.end+1]

    def slice_text(self, start: int, end: int) -> str:
        return self.src[start:end]

    def char_at(self, pos: int) -> Optional[str]:
        if pos >= self.length:
            return None

        return self.src[pos]

    # === Line cursor ===
    def next_line(self) -> bool:
        """
        Move to next line
        """
        if self.length == 0:
            return False

        if self._next_line_start >= self.length:
            self._next_line_start += 1
            return False

        next_end = self.src.find('\n', self._next_line_start)

        if next_end == -1:
            # _next_line_start < self._length
            # but no newline if found,
            # it indicates the last line.
            next_end = self.length - 1
        
        next_start = self._next_line_start
        self._line_ctx = LineContext(
            start=next_start,
            end=next_end
        )

        self._pos = next_start
        self._next_line_start = next_end + 1

        self._indent = 0

        return True

    def iter_lines(self) -> Iterator[LineContext]:
        if self.length == 0:
            return

        start = 0
        end = self.src.find('\n', start)
        while end > -1:
            yield LineContext(
                start=start,
                end=end,
            )
            start = end+1
            end = self.src.find('\n', start)

        # In case the last line is not ended with newline
        if start < self.length:
            yield LineContext(
                start=start,
                end=self.length-1,
            )

    def advance_pos(self, newpos: int):
        if newpos >= self.length:
            raise Exception('Cursor.advance_pos: newpos is out of range')

        if newpos < self._pos:
            # Ensure monotony
            raise Exception('Cursor.advance_pos: newpos is less than current pos')

        if newpos == self._pos:
            return

        # Move each line forward until newpos
        # is within current line.
        while newpos > self._next_line_start:
            self.next_line()

        self._pos = newpos


    def skip_frame_space(self):
        """
        This is not what is usually considered as skipping leading spaces.
        It is actually skipping leading space of current node.
        For example:

        ```
        > - item 1
        0123456789
        ```

        When a bockquote rule opened, skip space to
        position 2.
        When a list item rule opened, skip space to
        position 5.
        So the indent is not actaully whitespace indentation.
        It might be more properly described as the 
        column position of first non-space character of a node.

        Why do we we record such information?
        Because indent is local to the lifecycle of a node itself.
        For example, `>   # Heading`.
        To determine a heading, you only need to know how many spaces
        before # and after >, not how many leading spaces there are in this line.
        """
        newpos = self.pos

        while newpos < self.length and self.src[newpos] in self._SPACE_TAB:
            newpos += 1

        self._indent = newpos - self._line_ctx.start
        self._pos = newpos

    def peek_indent(self, start: int) -> int:
        if start >= self.length:
            return 0

        if self.src[start] not in self._SPACE_TAB:
            return 0
        
        newpos = start

        while newpos < self.length:
            ch = self.src[newpos]
            if ch not in self._SPACE_TAB:
                break
            newpos += 1

        return newpos - start

    def skip_space_tab(self, pos: int) -> int:
        while pos < self.length and self.src[pos] in self._SPACE_TAB:
            pos += 1

        return pos


    # === Whitespace ===

    def is_space_char(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        
        return self.src[pos] == ' '

    def is_space_or_tab(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        
        return self.src[pos] in self._SPACE_TAB

    def is_ahead_blank(self, start: int) -> bool:
        """
        Find out if a line is blank from start to next newline.
        It deals with two cases:
        1. A plain blank line if start points to the start of a line.
        2. The rest of line is blank if start is in the middle of a line.
        """
        while start < self.length:
            c = self.src[start]
            if c in self._SPACE_TAB:
                start += 1
            elif c == '\n':
                return True
            else:
                return False # non-space

        return False # EOF without newline.

    def is_trailing_blank(self, start: int, end: int) -> bool:
        # Replace re.compile(r'[ \t]*\r?\n') in djot.js
        if end >= self.length or self.src[end] != '\n':
            return False

        # not "" == True
        return not self.src[start:end].strip(' \t')

    def is_ws(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        
        return self.src[pos] in self._WHITESPACE

    def is_whitespace(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return True
        return self.src[pos] in self._WHITESPACE

    def is_not_whitespace(self, pos: int) -> bool:
        """
        Minics the regex "[^ \t\r\n]".
        JS versions uses new RegExp(patt, 'yd') to build a regex,
        and then use patt.lastIndex to set search start position.
        lastIndex is a non-negative integer, 
        and should be less than the length of the string,
        otherwise no match will be found.
        Therefore for out of range pos, we return false.
        """
        if pos < 0 or pos >= self.length:
            return False

        return self.src[pos] not in self._WHITESPACE

    def has_space(self, start: int, line_end: int) -> bool:
        # [^ \t\r\n]+
        line_slice = self.src[start:line_end]
        if not line_slice:
            return True
        
        if ' ' in line_slice or '\t' in line_slice:
            return True

        return False

    def right_find_space_tab(self, span: Range) -> int:
        """Find out trailing space starting position
        
        Returns:
            int: the position of first non-space char from backward
        """
        start = span.start
        end = span.end

        while end >= start and self.src[end] in self._SPACE_TAB:
            end = end - 1

        return end
    
    def right_find_space_char(self, span: Range) -> int:
        start = span.start
        end = span.end
        while end >= start and self.src[end] == ' ':
            end = end - 1

        return end

    def compensate_verbatim_start(self, indent: Optional[int]) -> int:
        """
        Step cursor backward for verbatim.
        When handling verbatim content, the cursor might already
        moved forward. We have to compensate the cursor movement.
        """
        if indent is None:
            return self.pos
        if self.indent <= indent:
            return self.pos

        return self.pos - self.indent + indent
    

    # === Repeated delimiters

    # Replace these regex:
    # re.compile(r'`*')
    # re.compile(r'`+')
    def count_char(self, ch: str, pos: int) -> int:
        """Count consecutive chars"""        
        if self.src[pos] != ch:
            return 0
        
        i = pos
        
        while i < self.length and self.src[i] == ch:
            i += 1
        
        return i - pos

    def read_div_name(self, pos: int) -> int:
        # re.compile(r'([\w_-]*)[ \t]*\r?\n', flags=re.ASCII)
        # [\w_-] is equivalent to [a-zA-Z0-9_] plus -.
        newpos = pos
        while newpos < self.length:
            ch = self.src[newpos]
            if ch not in self._DIV_NAME_CHARS:
                break
            newpos += 1

        return newpos - pos

    def read_code_lang(self, pos: int) -> int:
        newpos = pos
        while newpos < self.length:
            ch = self.src[newpos]
            if ch in self._WHITESPACE:
                break
            newpos += 1

        return newpos - pos

    def read_symbol(self, pos: int, stop_pos: int) -> int | None:
        start = pos
        while pos <= stop_pos:
            ch = self.src[pos]
            if ch == ':':
                return pos - start
            
            if ch in self._SYMBOL_CHARS:
                pos += 1
                continue

            break

        return None

    def read_bracketed_label(self, pos: int, stop_pos: int) -> int | None:
        start = pos
        while pos <= stop_pos:
            ch = self.src[pos]
            if ch == ']':
                return pos - start

            pos += 1

        return None

    def read_link(self, pos: int, stop_pos: int) -> int | None:
        start = pos
        while pos <= stop_pos:
            ch = self.src[pos]
            if ch in self._WHITESPACE or ch == '<':
                return None
    
            if ch == '>':
                return pos - start
    
            pos += 1

        return None

    def read_non_whitespace(self, pos: int, stop_pos: int) -> int:
        start = pos
        while pos <= stop_pos:
            ch = self.src[pos]
            if ch in self._WHITESPACE:
                return pos - start
            pos += 1

        return pos - start

    def read_raw_format(self, pos: int, stop_pos: int) -> int | None:
        start = pos

        while pos <= stop_pos:
            ch = self.src[pos]
            if ch == '}':
                return pos - start
            if ch in self._FORMAT_EXCLUDES:
                return None
            pos += 1

        return None

    def read_ordered_number(self, pos: int, stop_pos: int) -> int | None:
        start = pos
        while pos <= stop_pos:
            ch = self.src[pos]
            if ch == '(' or ch in self._WHITESPACE:
                return None
            
            if ch in self._DOT_PAREN:
                return pos - start
    
            pos += 1

        return None


    def find_special(self, start: int, end: int) -> Optional[int]:
        """Find special characters
        
        This functions tries to follow the behavior in of 
        findSpecial in djot.js, which includes endpos based on
        if (result && result.index <= endpos).
        Python Pattern.search, however, does not include endpos.
        Here's the doc:
        The optional parameter endpos limits how far the string will be searched; it will be as if the string is endpos characters long, so only the characters from pos to endpos - 1 will be searched for a match. 
        """
        m = self._RE_SPECIAL.search(self.src, start, end+1)

        if m:
            return m.start()

        return None

    # === Char predicates ===

    def is_newline(self, pos: int) -> bool:
        if pos >= self.length:
            return False
        
        return self.src[pos] == '\n'

    def is_word(self, pos: int) -> bool:
        return find(self.src, self._PATT_WORD, pos) is not None

    # re.compile(r'[>][ \t\r\n]')
    def is_blockquote(self, pos: int) -> bool:
        if pos < 0 or pos + 1 >= self.length:
            return False

        return self.src[self.pos] == '>' and self.src[self.pos+1] in self._WHITESPACE

    def is_left_brace(self, pos: int) -> bool:
        if pos < 0 or pos + 1 >= self.length:
            return False
        
        return self.src[pos] == '{'

    def is_right_brace(self, pos: int) -> bool:
        if pos < 0 or pos + 1 >= self.length:
            return False
        
        return self.src[pos] == '}'

    def has_brace(self, i: int) -> bool:
        if 1 <= i < self.length and self.src[i-1] == '{':
            return True

        if 0 <= i < self.length - 1 and self.src[i+1] == '}':
            return True

        return False
    
    
    # re.compile(r'''['!"#%&\\'()*+,\-./:;<=>?@\[\]^`{|}~']''')
    def is_ascii_punct(self, pos: int) -> bool:
        if pos >= self.length:
            return False

        return self.src[pos] in string.punctuation

    # re.compile(r'\$\$')
    def has_double_dollars(self, pos: int) -> bool:
        if pos < 0 or pos+1 >= self.length:
            return False
        
        return self.src[pos] == '$' and self.src[pos+1] == '$'

    # re.compile(r'\$')
    def has_single_dollar(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '$' and self.src[pos+1] != '$'

    # re.compile(r'\.\.')
    def has_two_period(self, pos: int, endpos: int) -> bool:
        limit = min(self.length-1, endpos)
        if pos < 0 or pos >= limit:
            return False

        return self.src[pos] == '.' and self.src[pos+1] == '.'


    # re.compile(r'\\')
    def is_backslash(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        
        return self.src[pos] == '\\'

    # re.compile(r'''[_*~^+='"-]''')
    def is_delimiter(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False

        return self.src[pos] in self._DELIMITERS

    def is_bang(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '!'

    def is_left_bracket(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '['

    def is_left_paren(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '('

    def is_hat(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '^'

    def is_dash(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '-'

    def is_pipe(self, pos: int) -> bool:
        if pos < 0 or pos >= self.length:
            return False
        return self.src[pos] == '|'


    def find_table_row(self, start: Optional[int] = None):
        if start is None:
            start = self.pos
        return find(self.src, self._PATT_TABLE_ROW, start)

    def find_table_sep_cell(self, start: int):
        # :-: |
        # :- |
        # -: |
        # - |
        return find(self.src, self._PATT_ROW_SEP, start)

    def find_next_bar_or_tick(self):
        return find(self.src, self._PATT_NEXT_BAR_OR_TICK, self.pos)

    def can_open_single_quote(self, pos: int) -> bool:
        """Checks if char at pos can be followed by single quote.

        - ` '`
        - `\t'`
        - `\r'`
        - `\n'`
        - `"'`
        - `''`
        - `-'`
        - `('`
        - `['`
        """
        if pos <= 0:
            return True

        return self.src[pos-1] in ' \t\r\n"\'-(['    

