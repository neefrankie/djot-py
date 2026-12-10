from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum, auto
import re
import string
from typing import List

from djot.common import (
    Alignment,
)
from djot.logger import logger

from djot.ast import (
    AstNode,
    HasText,
    HasChildren,
    InlineNode,
    BlockNode,
    Doc,
    Reference,
    Footnote,
    Para,
    Heading,
    ThematicBreak,
    Section,
    Div,
    Caption,
    Figure,
    CodeBlock,
    RawBlock,
    BlockQuote,
    ListItem,
    OrderedList,
    BulletList,
    TaskListItem,
    CheckboxStatus,
    TaskList,
    DefinitionListItem,
    Term,
    Definition,
    DefinitionList,
    Row,
    Cell,
    Table,
    Str,
    SoftBreak,
    HardBreak,
    NonBreakingSpace,
    Symb,
    Verbatim,
    RawInline,
    InlineMath,
    DisplayMath,
    Url,
    Email,
    FootnoteReference,
    SmartPunctuation,
    Emph,
    Strong,
    Link,
    Image,
    Span,
    Mark,
    Superscript,
    Subscript,
    Insert,
    Delete,
    DoubleQuoted,
    SingleQuoted,
    get_string_content,
    Visitor,
)

from .list_number import format_number

PATT_DJOT_PUNCT = re.compile(r"""([~`'"${}\[\]^<>\\*_|]|-(?=-)|!(?=\[)|\.(?=\.))""")
PATT_LEADING_HASH = re.compile(r'^#')

# Equivalent to JS regex `\w`, or [A-Za-z0-9_]
WORD_CHARS = frozenset(string.ascii_letters + string.digits + '_')
SPACE_CR_LF = frozenset(' \r\n')

class AttrPlacement(Enum):
    BEFORE_BLOCK = auto()
    AFTER_INLINE = auto()

def attr_placement(node: AstNode) -> AttrPlacement:
    """按节点类型决定属性放块前还是行内后。"""
    return (
        AttrPlacement.BEFORE_BLOCK
        if isinstance(node, BlockNode)
        else AttrPlacement.AFTER_INLINE
    )


def escape(s: str, starting_new_block: bool) -> str:
    # Add \ to djot puntucations.
    s = PATT_DJOT_PUNCT.sub(r'\\\1', s)
    # If starting a new block, escape leading #
    if starting_new_block:
        s = PATT_LEADING_HASH.sub(r'\\#', s)

    return s

def is_whitespace(node: InlineNode) -> bool:
    return isinstance(node, (SoftBreak, HardBreak))

def begins_with_whitespace[T: InlineNode](node: HasChildren[T]) -> bool:
    first_child = node.first_child()
    return (
        first_child is not None
        and is_whitespace(first_child)
    )

def ends_with_whitespace[T: InlineNode](node: HasChildren[T]) -> bool:
    last_child = node.last_child()
    return (
        last_child is not None
        and is_whitespace(last_child)
    )

PATT_BACKTICK = re.compile(r'(`+)')

def verbatim_delim(node: HasText, minticks: int) -> str:
    """
    Determine verbatim delimiter based on how many
    literal backtick in the enclosed text.

    As the enclosing delimiter should always have
    more backtick chars than thosee encountered in
    the enclosed text, we should find out the each
    consecutive sequence of literal backtick chars
    used in text and ensure the enclosing delimiter
    does not conflict with them.

    For example, if content is '`` var ``', the
    default one backtick is enough to enclose it.
    However, if the content is like '` var `` print ```',
    we have to use four backticks as delimiter.
    """
    backtick_groups: List[str] = PATT_BACKTICK.findall(node.text)

    backtick_group_lens = {
        len(group)
        for group in backtick_groups
    }

    numtick = minticks
    while numtick in backtick_group_lens:
        numtick += 1

    return '`' * numtick

def is_indent_or_newline(s: str) -> bool:
    """Equivalent to /^[ \\r\\n]+$/ in JS implementation"""
    return bool(s) and all(ch in SPACE_CR_LF for ch in s)

def is_wrap_barrier(s: str) -> bool:
    """Equivalent to /^[ \\r\\n]+$/ in JS implementation, plus hard line breaks."""
    if not s:
        return False
    if s == "\\\n":
        return True
    return all(ch in SPACE_CR_LF for ch in s)

@dataclass(slots=True)
class DjotLayoutState:
    # max characters per line. 0 means no wrap.
    wrap_width: int

    # A stack of prefix chars for each new line.
    # Mostly used on wrapping
    # Attributes: ' '
    # Heading: '##... '
    # Blockquote: '> '
    # Ordered list: '   '
    # Bullet list: '   '
    # Task list: '   '
    # Definition list: '   '
    # Caption: '  '
    # Footenote: '  '
    # Reference: '  '
    prefixes: List[str] = field(default_factory=list)
    prefix_end_col: int = 0

    # control whether a cr should be added at line end
    is_line_start: bool = True
    # How many characters are written on the current line
    column: int = 0

    needs_blankline: bool = False
    buffer: List[str] = field(default_factory=list)

    def push_prefix(self, s: str):
        self.prefixes.append(s)

    def pop_prefix(self):
        self.prefixes.pop()

    def reset_prefixes(self):
        self.prefixes = []

    @property
    def is_on_prefix(self) -> bool:
        return self.column == self.prefix_end_col

    def starting_new_block(self) -> bool:
        return (
            self.column == 0
            or self.column == self.prefix_end_col
        )

    def blankline(self, on: bool = True):
        self.needs_blankline = on

    def lit(self, s: str):
        self.buffer.append(s)
        self.column += len(s)
        self.is_line_start = False

    def lit_lines(self, s: str):
        lns = s.splitlines()
        if not lns:
            return
        
        if lns[-1] == '':
            lns.pop()
        for ln in lns:
            self.lit(ln)
            self.cr()

    def out(self, s: str):
        self.lit(escape(s, self.starting_new_block()))

    def cr(self):
        # add \n only not at line start
        if not self.is_line_start:
            self.newline()

    def newline(self):
        # Current line has only prefix, trimm trailing spaces
        # before adding a new \n
        # For example, when adding multiple paragraph in blockquote:
        # Suppose we are at '> '. To add a new line, it should
        # become '>\n'
        if self.is_on_prefix:
            self._trim_trailing_space()
        
        self._add_newline()

    def _trim_trailing_space(self):
        """
        remove spaces after prefix
        This ensure a blanline inside a parent container
        does not have trailing space.
        Typical ussage is inside blockquote:

        > Para1
        >
        > Para2

        _add_newline() method will produce '> '  on second line.
        This will remove the trailing space before turning to the third line.    
        """
        
        while self.buffer:
            last = self.buffer[-1]
            if not last:
                self.buffer.pop()
                continue
            if not last.endswith(' '):
                break
            
            trimmed = last.rstrip(' ')
            if trimmed:
                self.buffer[-1] = trimmed
                break
            
            self.buffer.pop()

    def _add_newline(self):
        self.prefix_end_col = 0
        self.column = 0
        self.buffer.append('\n')

        # Add any prefix to the new line.
        # For example, when inside a blockquote,
        # newline is not absolutely blank.
        # Each newline if prefixed by >
        # It should looks like:
        # 
        # \n
        # >
        if self.prefixes:
            self._add_prefix()

        self.is_line_start = True

    def _add_prefix(self):
        for last in self.prefixes:
            self.buffer.append(last)
            self.column += len(last)
        
        # align prefix_end_col to current column
        # so that next call of newline() could 
        # remove any possible trailing space
        self.prefix_end_col = self.column

    def do_blank_lines(self):
        # This method is called before rendering a node.
        # Only block node turns needs_blankline to True
        # after finishing rendering, which instructs
        # next block to render a blankline before rending itself.
        if self.needs_blankline:
            self.cr() # add \n if not at line start, and any prefix to newline
            self.newline() # add \n again and any prefix to next line.
            self.needs_blankline = False

    def wrap(self):
        if not self._can_wrap():
            return

        break_idx = self._find_wrap_index()
        if break_idx is None:
            return

        self._move_tail_to_next_line(break_idx)

    def _can_wrap(self):
        return (
            self.wrap_width > 0
            and not self.is_line_start
            and bool(self.buffer)
            and self.column > self.wrap_width
        )

    def _find_wrap_index(self) -> int | None:
        last_idx = len(self.buffer) - 1
        for idx in range(last_idx, -1, -1):
            chunk = self.buffer[idx]
            if chunk == ' ':
                # 只有在空格之后确实还有内容时，才需要把尾部搬到下一行
                return idx if idx < last_idx else None

            if is_indent_or_newline(chunk):
                return None

        return None

    def _move_tail_to_next_line(self, break_idx: int) -> None:
        """将 break_idx 之后的片段移到下一行，并吞掉行末的断点空格。"""
        excess_on_line = self.buffer[break_idx + 1 :]
        del self.buffer[break_idx + 1 :]

        if self.buffer and self.buffer[-1] == " ":
            self.buffer.pop()

        self.newline()
        self.is_line_start = True
        for chunk in excess_on_line:
            self.lit(chunk)

    @contextmanager
    def no_wrap(self):
        """
        Disable wrapping temporarily when rending table.
        """
        old_wrap_width = self.wrap_width
        self.wrap_width = -1
        try:
            yield
        finally:
            self.wrap_width = old_wrap_width

    def space(self):
        """
        Try to wrap and add space before each word
        """
        self.wrap()
        self.lit(' ')

    def soft_break(self):
        # If wrap_width > 0,
        if self.wrap_width > 0:
            self.wrap()
            self.lit(' ')
        elif self.wrap_width == 0: # output as is.
            self.newline() # trim trailing spaces if at prefix position, and then add newline.
        else: # newline char is turned to a space.
            self.lit(' ') # wrap_width==-1 will only add space.

    def hard_break(self):
        self.wrap() # try to wrap previous text if possible.
        self.lit('\\') # add escape.
        self._add_newline() # add newline and any leading prefixes for next line.
            

    def is_previous_word_char(self) -> bool:
        if not self.buffer:
            return False
        
        s = self.buffer[-1]
        return len(s) > 0 and s[-1] in WORD_CHARS
    

class DjotRenderer(Visitor[DjotLayoutState, None]):
    

    def __init__(
        self,
        wrap_width: int = 0
    ):
        self.wrap_width = wrap_width
        """
        0 means no wrap but soft_breaks are breaks.
        -1 means no wrap and soft_breaks are spaces.
        >0 means wrap to width, with soft_breaks as spaces.
        """

    def _needs_braces(self, node: HasChildren, ctx: DjotLayoutState) -> bool:
        return (
            # Does the first two cases exist?
            begins_with_whitespace(node) # *\nStrong*
            or ends_with_whitespace(node) # *Strong\n*
            or ctx.is_previous_word_char() # H~2~O, H is word char before inline markup.
        )

    def _render_attributes(self, node: AstNode, ctx: DjotLayoutState):
        if not node .attributes:
            return

        attr = node.attributes

        ctx.lit('{')

        is_first = True
        is_before_block = (attr_placement(node) == AttrPlacement.BEFORE_BLOCK)

        # If block attributes needs to wrap,
        # it should have a space at line start.
        if is_before_block:
            ctx.push_prefix(' ')

        for key, val in attr.items():
            if not is_first:
                ctx.space()

            match key:
                case 'id':
                    ctx.lit('#')
                    ctx.lit(val)
                case 'class':
                    classes = val.split()
                    for i, v in enumerate(classes):
                        if i > 0:
                            ctx.space()
                        ctx.lit('.')
                        ctx.lit(v)
                case _:
                    ctx.lit(key)
                    ctx.lit('="')
                    ctx.out(val)
                    ctx.lit('"')

            is_first = False

        if is_before_block:
            ctx.pop_prefix()

        ctx.lit('}')

    def _render_verbatim_node(self, node: HasText, ctx: DjotLayoutState):
        ticks = verbatim_delim(node, 1)
        ctx.lit(ticks)
        if node.text.startswith('`'):
            ctx.lit(' ')
        ctx.lit(node.text)
        if node.text.endswith('`'):
            ctx.lit(' ')
        ctx.lit(ticks)

    def _render_inline_container(
        self,
        node: HasChildren,
        context: DjotLayoutState,
        delim: str,
        needs_braces: bool | None = None
    ):
        needs_braces = needs_braces or self._needs_braces(node, context)
        if needs_braces:
            context.lit('{')
        
        context.lit(delim)
        self.render_children(
            node,
            context
        )
        context.lit(delim)
        
        if needs_braces:
            context.lit('}')

    def _render_separator(self, head_row: Row, ctx: DjotLayoutState):
        for j, cell in enumerate(head_row.children):
            if j == 0:
                ctx.lit('|')

            match cell.align:
                case Alignment.LEFT:
                    ctx.lit(':--')
                case Alignment.RIGHT:
                    ctx.lit('--:')
                case Alignment.CENTER:
                    ctx.lit(':-:')
                case _:
                    ctx.lit('---')

            ctx.lit('|')

    def render(self, doc: Doc) -> str:
        ctx = DjotLayoutState(wrap_width=self.wrap_width)
        self.render_node(doc, ctx)
        return ''.join(ctx.buffer)

    def render_children(self, node: HasChildren[AstNode], ctx: DjotLayoutState):
        for child in node.iter_children():
            self.render_node(child, ctx)

        # Wrap HasChildren[InlineNode]
        # For Table, it's first child is caption. Should wrapping allowed?
        # For Figure, if it's first child is Caption, it is meaningless
        # to wrap figcaption itself. However, Caption's children should
        # allow wrapping.

        # A problem with original implementation is it will wrap long text in link text,
        # producing results like:
        # 
        # [Sed ut perspiciatis unde
        # omnis iste natus error sit
        # voluptatem accusantium
        # doloremque laudantium, totam
        # rem aperiam, eaque ipsa quae
        # ab illo inventore veritatis
        # superlongunbreakablewordthatwontfitononeline.](url)

        # first_child = node.first_child()
        # if first_child and not is_block(first_child):
        if node.can_wrap_children():
            # Table elements won't trigger this because
            # wrapping is temporarily disabled for table.
            ctx.wrap()

    def render_node(self, node: AstNode, ctx: DjotLayoutState):
        ctx.do_blank_lines()

        if node.attributes and attr_placement(node) == AttrPlacement.BEFORE_BLOCK:
            self._render_attributes(node, ctx)
            ctx.cr()

        self.visit(node, ctx)

        if node.attributes and attr_placement(node) == AttrPlacement.AFTER_INLINE:
            self._render_attributes(node, ctx)


    def fallback(self, node: AstNode, context: DjotLayoutState) -> None:
        raise Exception(f'No renderer defined  for node type {node.tag}')

    def doc(self, node: Doc, context: DjotLayoutState) -> None:
        self.render_children(node, context)
        
        context.reset_prefixes()
        # add newline at EOF.
        # However, if there's already a newline char at end,
        # no newline will be added.
        context.cr() 

        if node.references:
            context.cr()
            context.newline()

        for ref in node.references.values():
            self.render_node(ref, context)

        # Here we don't need to manually set cr and newline,
        # since if footnote exists, there should be some block
        # in the doc, which will leave needs_blankline to True.
        for footnote in node.footnotes.values():
            self.render_node(footnote, context)

        context.reset_prefixes()
        context.cr()

    def para(self, node: Para, context: DjotLayoutState) -> None:
        self.render_children(node, context)
        context.blankline()

    def heading(self, node: Heading, context: DjotLayoutState) -> None:
        hashes = '#' * node.level
        context.lit(hashes + ' ')
        context.push_prefix(hashes + ' ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()

    def thematic_break(self, node: ThematicBreak, context: DjotLayoutState) -> None:
        context.lit('* * * * *')
        context.blankline()

    def section(self, node: Section, context: DjotLayoutState) -> None:
        self.render_children(node, context)

    
    def div(self, node: Div, context: DjotLayoutState) -> None:
        context.lit(':::')
        if node.name:
            context.lit(' ' + node.name)
        context.cr()
        self.render_children(node, context)
        context.cr()
        context.lit(':::')
        context.blankline()

    def figure(self, node: Figure, context: DjotLayoutState) -> None:
        context.lit(':::')
        context.lit(' figure')
        context.cr()
        self.render_children(node, context)
        context.cr()
        context.lit(':::')
        context.blankline()

    def code_block(self, node: CodeBlock, context: DjotLayoutState) -> None:
        ticks = verbatim_delim(node, 3)
        context.lit(ticks)
        if node.lang:
            context.lit(' ' + node.lang)

        context.cr()
        context.lit_lines(node.text)
        context.cr()
        context.lit(ticks)
        context.blankline()

    def raw_block(self, node: RawBlock, context: DjotLayoutState) -> None:
        ticks = verbatim_delim(node, 3)
        context.lit_lines(ticks)
        context.lit(' =' + node.format)
        context.cr()
        context.lit_lines(node.text)
        context.cr()
        context.lit(ticks)
        context.blankline()

    def block_quote(self, node: BlockQuote, context: DjotLayoutState) -> None:
        context.push_prefix('> ')
        context.lit('> ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()


    def ordered_list(self, node: OrderedList, context: DjotLayoutState) -> None:
        style = node.style
        start = node.start
        items = node.children
        loose = node.loose

        for i, item in enumerate(items):
            if i > 0:
                context.cr()
                if loose:
                    context.newline()

            marker = format_number(start + i, style)
            context.lit(marker)
            context.blankline(False)
            context.space()
            # 1) first line
            #    second line
            context.push_prefix(' ' * (len(marker) + 1))
            self.render_children(item, context)
            context.pop_prefix()

        if not loose:
            context.blankline()

    def bullet_list(self, node: BulletList, context: DjotLayoutState) -> None:
        items = node.children
        loose = node.loose

        for i, item in enumerate(items):
            if i > 0:
                context.cr()
                if loose:
                    context.newline()

            marker = node.style.value
            context.lit(marker)
            context.blankline(False)
            context.space()
            context.push_prefix(' ' * (len(marker) + 1))
            self.render_children(item, context)
            context.pop_prefix()

        if not loose:
            context.blankline()

    def task_list(self, node: TaskList, context: DjotLayoutState) -> None:
        items = node.children
        loose = node.loose

        for i, item in enumerate(items):
            if i > 0:
                context.cr()
                if loose:
                    context.newline()

            context.blankline(False)
            check_marker = 'X' if item.checkbox == CheckboxStatus.CHECKED else ' '
            context.lit(f'- [{check_marker}]')
            context.space()
            context.push_prefix(' ' * 6)
            self.render_children(item, context)
            context.pop_prefix()

        if not loose:
            context.blankline()
    
    def definition_list(self, node: DefinitionList, context: DjotLayoutState) -> None:
        items = node.children
        for i, item in enumerate(items):
            if i > 0:
                context.newline()
            context.lit(':')
            context.blankline(False) # ensure Term is rendered on the same line as :
            context.space()
            context.push_prefix(' ' * 2)
            self.render_children(item, context)
            context.pop_prefix()


    def table(self, node: Table, context: DjotLayoutState) -> None:
        caption = node.caption
        rows = node.children

        for i, row in enumerate(rows):
            # If current row is not head but previous row is head,
            # insert a separator row.
            if not row.head and i > 0 and rows[i-1].head:
                # Use cell's alignment info fo head row's.
                self._render_separator(rows[i-1], context)
                context.cr()

            for j, cell in enumerate(row.children):
                if j == 0:
                    # starting pipe
                    context.lit('|')

                # Render cell's inline element
                with context.no_wrap():
                    self.render_children(cell, context)
                
                context.lit('|')

            # Newline at row end.
            context.cr()

        # In case the last row is head.
        if rows and rows[-1].head:
            self._render_separator(rows[-1], context)
            context.cr()

        if caption and caption.children:
            context.newline()
            self.render_node(caption, context)

        context.blankline()

    def str_(self, node: Str, context: DjotLayoutState) -> None:
        """
        Problems using str.split() here.
        Take the text for example:
        
        'rendering the light markup format '

        `str.split` will produce: 
        ['rendering', 'the', 'light', 'markup', 'format']

        while the original implementation using regex,
        which should be `re.split(r'  *', node.text)` in Python,
        should produce:

        ['rendering', 'the', 'light', 'markup', 'format', '']

        The latter result will keep the trailing space in output.
        """
        text = node.text

        # Reserve leading and trailing spaces.
        lead = text[: len(text) - len(text.lstrip())]
        trail = text[len(text.rstrip()):]

        if lead:
            context.out(lead)

        for i, s in enumerate(node.text.split()):
            # After first word, try to wrap and then insert a space.
            # Wrapping is checked before inserting a new word.
            if i > 0:
                context.space()
                
            context.out(s)
            

        if trail:
            context.out(trail)

    def soft_break(self, node: SoftBreak, context: DjotLayoutState) -> None:
        context.soft_break()

    def hard_break(self, node: HardBreak, context: DjotLayoutState) -> None:
        context.hard_break()

    def non_breaking_space(self, node: NonBreakingSpace, context: DjotLayoutState) -> None:
        context.lit('\\ ')

    def symb(self, node: Symb, context: DjotLayoutState) -> None:
        context.lit(f':{node.alias}:')

    def verbatim(self, node: Verbatim, context: DjotLayoutState) -> None:
        self._render_verbatim_node(node, context)

    def raw_inline(self, node: RawInline, context: DjotLayoutState) -> None:
        self._render_verbatim_node(node, context)
        context.lit('{=' + node.format + '}')

    def inline_math(self, node: InlineMath, context: DjotLayoutState) -> None:
        context.lit('$')
        self._render_verbatim_node(node, context)

    def display_math(self, node: DisplayMath, context: DjotLayoutState) -> None:
        context.lit('$$')
        self._render_verbatim_node(node, context)

    def url(self, node: Url, context: DjotLayoutState) -> None:
        context.lit(f'<{node.text}>')

    def email(self, node: Email, context: DjotLayoutState) -> None:
        context.lit(f'<{node.text}>')

    def footnote_reference(self, node: FootnoteReference, context: DjotLayoutState) -> None:
        context.lit(f'[^{node.text}]')

    def smart_punctuation(self, node: SmartPunctuation, context: DjotLayoutState) -> None:
        context.lit(node.text)

    def emph(self, node: Emph, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '_')

    def strong(self, node: Strong, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '*')

    def link(self, node: Link, context: DjotLayoutState) -> None:
        """
        Render link.

        Problems here: if link text is very long and wrap_width enabled,
        the link text might be wrapped. Even if you temporarily disabled
        wrapping here, following rendering method might trigger wrapping
        and find a break point inside the link text unless you could
        push the whole link as a single unit into buffer.
        A solution could use a in_link_text flag, and lit() save text fragments
        into a temporary buffer when in_link_text is true, and push the temporary
        buffer into global buffer upon exiting.
        """
        context.lit('[')
        self.render_children(node, context)
        context.lit(']')
        # [My link text][foo bar]
        if node.reference:
            context.lit('[')
            if node.reference != get_string_content(node):
                context.lit(node.reference)
            context.lit(']')
        elif node.destination:
            # [My link text](http://example.com)
            context.lit('(')
            context.lit(node.destination)
            context.lit(')')
        else: # should not happen
            context.lit('()')

    def image(self, node: Image, context: DjotLayoutState) -> None:
        context.lit('![')
        self.render_children(node, context)
        context.lit(']')
        if node.reference:
            context.lit('[')

            if node.reference != get_string_content(node):
                context.lit(node.reference)

            context.lit(']')

        elif node.destination:
            context.lit('(')
            context.lit(node.destination)
            context.lit(')')
        else: # should not happen
            context.lit('()')

    def span(self, node: Span, context: DjotLayoutState) -> None:
        context.lit('[')
        self.render_children(node, context)
        context.lit(']')

    def mark(self, node: Mark, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '=', True)

    def superscript(self, node: Superscript, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '^')

    def subscript(self, node: Subscript, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '~')

    def insert(self, node: Insert, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '+', True)

    def delete(self, node: Delete, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '-', True)

    def double_quoted(self, node: DoubleQuoted, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, '"')

    def single_quoted(self, node: SingleQuoted, context: DjotLayoutState) -> None:
        self._render_inline_container(node, context, "'")

    def list_item(self, node: ListItem, context: DjotLayoutState) -> None:
        pass

    def task_list_item(self, node: TaskListItem, context: DjotLayoutState) -> None:
        pass

    def definition_list_item(self, node: DefinitionListItem, context: DjotLayoutState) -> None:
        pass

    def term(self, node: Term, context: DjotLayoutState) -> None:
        self.render_children(node, context)
        context.blankline() # after Term, add a newline before rendering definition.

    def definition(self, node: Definition, context: DjotLayoutState) -> None:
        self.render_children(node, context)

    def row(self, node: Row, context: DjotLayoutState) -> None:
        pass

    def cell(self, node: Cell, context: DjotLayoutState) -> None:
        pass

    def caption(self, node: Caption, context: DjotLayoutState) -> None:
        context.lit('^ ')
        context.blankline(False)
        context.push_prefix('  ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()

    def footnote(self, node: Footnote, context: DjotLayoutState) -> None:
        context.lit('[^' + node.label + ']:')
        context.space()
        context.blankline(False)
        context.push_prefix('  ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()

    def reference(self, node: Reference, context: DjotLayoutState) -> None:
        # [foo bar]: http://example.com
        context.lit('[')
        context.lit(node.label)
        context.lit(']:')
        context.push_prefix('  ')
        context.space()
        context.lit(node.destination)
        context.wrap()
        context.pop_prefix()
        context.blankline()


def render_djot(
    doc: Doc,
    *,
    wrap_width: int = 0
) -> str:
    return DjotRenderer(wrap_width=wrap_width).render(doc)
    
