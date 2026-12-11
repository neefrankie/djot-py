from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from enum import Enum, auto
import re
import string
from typing import Iterator, List, Sequence

from djot.common import (
    Alignment,
)
from djot.logger import logger

from djot.ast import (
    AstNode,
    HasText,
    HasChildren,
    Inline,
    Block,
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
class MarkdownRenderContext:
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
    is_in_heading: bool = False

    # control whether a cr should be added at line end
    is_line_start: bool = True
    # How many characters are written on the current line
    column: int = 0

    needs_blankline: bool = False
    buffer: List[str] = field(default_factory=list)

    @contextmanager
    def in_heading(self):
        self.is_in_heading = True
        try:
            yield
        finally:
            self.is_in_heading = False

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
            for prefix in self.prefixes:
                self.buffer.append(prefix)
                self.column += len(prefix)
            
            # align prefix_end_col to current column
            # so that next call of newline() could 
            # remove any possible trailing space
            self.prefix_end_col = self.column

        self.is_line_start = True

    def do_blank_lines(self):
        # This method is called before rendering a node.
        # Only block node turns needs_blankline to True
        # after finishing rendering, which instructs
        # next block to render a blankline before rending itself.
        if self.needs_blankline:
            self.cr() # add \n if not at line start, and any prefix to newline
            self.newline() # add \n again and any prefix to next line.
            self.needs_blankline = False

    def space(self):
        """
        Try to wrap and add space before each word
        """
        self.lit(' ')

    def hard_break(self):
        self.lit('\\') # add escape.
        self._add_newline() # add newline and any leading prefixes for next line.
    

class MarkdownRenderer(Visitor[MarkdownRenderContext, None]):


    def _render_attributes(self, node: AstNode, ctx: MarkdownRenderContext):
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

    def _render_verbatim_node(self, node: HasText, ctx: MarkdownRenderContext):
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
        context: MarkdownRenderContext,
        delim: str,
    ):
        
        context.lit(delim)
        self.render_children(
            node,
            context
        )
        context.lit(delim)

    def _render_separator(self, head_row: Row, ctx: MarkdownRenderContext):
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
        ctx = MarkdownRenderContext()
        self.render_node(doc, ctx)
        return ''.join(ctx.buffer)

    def render_children(self, node: HasChildren[AstNode], ctx: MarkdownRenderContext):
        for child in node.iter_children():
            self.render_node(child, ctx)

    def render_node(self, node: AstNode, ctx: MarkdownRenderContext):
        ctx.do_blank_lines()

        if node.attributes and attr_placement(node) == AttrPlacement.BEFORE_BLOCK:
            self._render_attributes(node, ctx)
            ctx.cr()

        self.visit(node, ctx)

        if node.attributes and attr_placement(node) == AttrPlacement.AFTER_INLINE:
            self._render_attributes(node, ctx)


    def fallback(self, node: AstNode, context: MarkdownRenderContext) -> None:
        raise Exception(f'No renderer defined  for node type {node.tag}')

    def doc(self, node: Doc, context: MarkdownRenderContext) -> None:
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

    def para(self, node: Para, context: MarkdownRenderContext) -> None:
        self.render_children(node, context)
        context.blankline()

    def heading(self, node: Heading, context: MarkdownRenderContext) -> None:
        hashes = '#' * node.level
        context.lit(hashes + ' ')
        context.push_prefix(hashes + ' ')
        with context.in_heading():
            self.render_children(node, context)
        context.pop_prefix()
        context.blankline()

    def thematic_break(self, node: ThematicBreak, context: MarkdownRenderContext) -> None:
        context.lit('* * * * *')
        context.blankline()

    def section(self, node: Section, context: MarkdownRenderContext) -> None:
        self.render_children(node, context)

    
    def div(self, node: Div, context: MarkdownRenderContext) -> None:
        context.lit(':::')
        if node.name:
            context.lit(' ' + node.name)
        context.cr()
        self.render_children(node, context)
        context.cr()
        context.lit(':::')
        context.blankline()

    def figure(self, node: Figure, context: MarkdownRenderContext) -> None:
        context.lit(':::')
        context.lit(' figure')
        context.cr()
        self.render_children(node, context)
        context.cr()
        context.lit(':::')
        context.blankline()

    def code_block(self, node: CodeBlock, context: MarkdownRenderContext) -> None:
        ticks = verbatim_delim(node, 3)
        context.lit(ticks)
        if node.lang:
            context.lit(' ' + node.lang)

        context.cr()
        context.lit_lines(node.text)
        context.cr()
        context.lit(ticks)
        context.blankline()

    def raw_block(self, node: RawBlock, context: MarkdownRenderContext) -> None:
        ticks = verbatim_delim(node, 3)
        context.lit_lines(ticks)
        context.lit(' =' + node.format)
        context.cr()
        context.lit_lines(node.text)
        context.cr()
        context.lit(ticks)
        context.blankline()

    def block_quote(self, node: BlockQuote, context: MarkdownRenderContext) -> None:
        context.push_prefix('> ')
        context.lit('> ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()


    def ordered_list(self, node: OrderedList, context: MarkdownRenderContext) -> None:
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

    def bullet_list(self, node: BulletList, context: MarkdownRenderContext) -> None:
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

    def task_list(self, node: TaskList, context: MarkdownRenderContext) -> None:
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
    
    def definition_list(self, node: DefinitionList, context: MarkdownRenderContext) -> None:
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


    def table(self, node: Table, context: MarkdownRenderContext) -> None:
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

    def str_(self, node: Str, context: MarkdownRenderContext) -> None:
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
        context.out(text)

    def soft_break(self, node: SoftBreak, context: MarkdownRenderContext) -> None:
        if context.is_in_heading:
            context.lit(' ')
        else:
            context.newline()

    def hard_break(self, node: HardBreak, context: MarkdownRenderContext) -> None:
        if context.is_in_heading:
            context.lit(' ')
        else:
            context.hard_break()

    def non_breaking_space(self, node: NonBreakingSpace, context: MarkdownRenderContext) -> None:
        context.lit('\\ ')

    def symb(self, node: Symb, context: MarkdownRenderContext) -> None:
        context.lit(f':{node.alias}:')

    def verbatim(self, node: Verbatim, context: MarkdownRenderContext) -> None:
        self._render_verbatim_node(node, context)

    def raw_inline(self, node: RawInline, context: MarkdownRenderContext) -> None:
        self._render_verbatim_node(node, context)
        context.lit('{=' + node.format + '}')

    def inline_math(self, node: InlineMath, context: MarkdownRenderContext) -> None:
        context.lit(f'${node.text}$')

    def display_math(self, node: DisplayMath, context: MarkdownRenderContext) -> None:
        context.lit(f'$$\n{node.text}\n$$')

    def url(self, node: Url, context: MarkdownRenderContext) -> None:
        context.lit(f'<{node.text}>')

    def email(self, node: Email, context: MarkdownRenderContext) -> None:
        context.lit(f'<{node.text}>')

    def footnote_reference(self, node: FootnoteReference, context: MarkdownRenderContext) -> None:
        context.lit(f'[^{node.text}]')

    def smart_punctuation(self, node: SmartPunctuation, context: MarkdownRenderContext) -> None:
        context.lit(node.text)

    def emph(self, node: Emph, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '_')

    def strong(self, node: Strong, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '**')

    def link(self, node: Link, context: MarkdownRenderContext) -> None:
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

    def image(self, node: Image, context: MarkdownRenderContext) -> None:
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

    def span(self, node: Span, context: MarkdownRenderContext) -> None:
        context.lit('[')
        self.render_children(node, context)
        context.lit(']')

    def mark(self, node: Mark, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '=')

    def superscript(self, node: Superscript, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '^')

    def subscript(self, node: Subscript, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '~')

    def insert(self, node: Insert, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '+')

    def delete(self, node: Delete, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '-')

    def double_quoted(self, node: DoubleQuoted, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '"')

    def single_quoted(self, node: SingleQuoted, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, "'")

    def list_item(self, node: ListItem, context: MarkdownRenderContext) -> None:
        pass

    def task_list_item(self, node: TaskListItem, context: MarkdownRenderContext) -> None:
        pass

    def definition_list_item(self, node: DefinitionListItem, context: MarkdownRenderContext) -> None:
        pass

    def term(self, node: Term, context: MarkdownRenderContext) -> None:
        self.render_children(node, context)
        context.blankline() # after Term, add a newline before rendering definition.

    def definition(self, node: Definition, context: MarkdownRenderContext) -> None:
        self.render_children(node, context)

    def row(self, node: Row, context: MarkdownRenderContext) -> None:
        pass

    def cell(self, node: Cell, context: MarkdownRenderContext) -> None:
        pass

    def caption(self, node: Caption, context: MarkdownRenderContext) -> None:
        context.lit('^ ')
        context.blankline(False)
        context.push_prefix('  ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()

    def footnote(self, node: Footnote, context: MarkdownRenderContext) -> None:
        context.lit('[^' + node.label + ']:')
        context.space()
        context.blankline(False)
        context.push_prefix('  ')
        self.render_children(node, context)
        context.pop_prefix()
        context.blankline()

    def reference(self, node: Reference, context: MarkdownRenderContext) -> None:
        # [foo bar]: http://example.com
        context.lit('[')
        context.lit(node.label)
        context.lit(']:')
        context.push_prefix('  ')
        context.space()
        context.lit(node.destination)
        context.pop_prefix()
        context.blankline()


def render_markdown(
    doc: Doc,
) -> str:
    return MarkdownRenderer().render(doc)
    
