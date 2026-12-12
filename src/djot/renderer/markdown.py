from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Dict, List

from djot.common import (
    Alignment,
    AttrBuilder,
)

from djot.ast import (
    AstNode,
    HasText,
    HasChildren,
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
from .utils import (
    escape_djot,
    escape_html_attribute,
    verbatim_delim,
    attr_placement,
    AttrPlacement,
)
from .renderer import BaseRenderer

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
        self.lit(escape_djot(s, self.starting_new_block()))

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

def render_attributes(node: AstNode) -> str:
    if not node .attributes:
        return ''

    attr = node.attributes

    result = ['{']

    is_first = True

    for key, val in attr.items():
        if not is_first:
            result.append(' ')

        match key:
            case 'id':
                result.append(f'#{val}')
            case 'class':
                classes = val.split()
                for i, v in enumerate(classes):
                    if i > 0:
                        result.append(' ')
                    result.append(f'.{v}')
            case _:
                result.append(f'{key}="{escape_djot(val, False)}"')

        is_first = False

    result.append('}')
    return ''.join(result)

def html_attributes(
    node: AstNode,
    extra_attrs: Dict[str, str] | None = None
) -> str:
    builder = AttrBuilder()
    if extra_attrs:
        builder.update(extra_attrs)

    if node.attributes:
        builder.update(node.attributes)
    
    if builder.is_empty:
        return ''

    return ' ' + ' '.join(
        f'{k}="{escape_html_attribute(v)}"'
        for k, v in builder.items()
    )

def html_open_tag(
    tag: str, 
    node: AstNode,
    extra_attrs: Dict[str, str] | None = None
) -> str:
    attributes = ''
    if (
        node.attributes
        or extra_attrs
    ):
        attributes = html_attributes(node, extra_attrs)

    return f'<{tag}{attributes}>'

def html_close_tag(tag: str) -> str:
    return f'</{tag}>'

def render_verbatim_node(node: HasText):
    ticks = verbatim_delim(node, 1)
    result = [ticks]
    if node.text.startswith('`'):
        result.append(' ')
    result.append(node.text)
    if node.text.endswith('`'):
        result.append(' ')
    result.append(ticks)
    return ''.join(result)

def table_separator_row(head_row: Row) -> str:
    result = []
    for j, cell in enumerate(head_row.children):
        if j == 0:
            result.append('|')

        match cell.align:
            case Alignment.LEFT:
                result.append(':--')
            case Alignment.RIGHT:
                result.append('--:')
            case Alignment.CENTER:
                result.append(':-:')
            case _:
                result.append('---')

        result.append('|')

    return ''.join(result)

class MarkdownRenderer(BaseRenderer, Visitor[MarkdownRenderContext, None]):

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

    def render(self, doc: Doc) -> str:
        ctx = MarkdownRenderContext()
        self.render_node(doc, ctx)
        return ''.join(ctx.buffer)

    def render_node(self, node: AstNode, ctx: MarkdownRenderContext):
        ctx.do_blank_lines()

        if node.attributes and attr_placement(node) == AttrPlacement.BEFORE_BLOCK:
            attr = render_attributes(node)
            ctx.lit(attr)
            ctx.cr()

        self.visit(node, ctx)

        if node.attributes and attr_placement(node) == AttrPlacement.AFTER_INLINE:
            attr = render_attributes(node)
            ctx.lit(attr)

    def render_children(self, node: HasChildren, ctx: MarkdownRenderContext):
        for child in node.iter_children():
            self.render_node(child, ctx)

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
        with context.in_heading():
            self.render_children(node, context)
        context.blankline()

    def thematic_break(self, node: ThematicBreak, context: MarkdownRenderContext) -> None:
        context.lit('* * * * *')
        context.blankline()

    def section(self, node: Section, context: MarkdownRenderContext) -> None:
        self.render_children(node, context)

    
    def div(self, node: Div, context: MarkdownRenderContext) -> None:
        if node.name:
            extra_attrs = {'class': node.name}
        else:
            extra_attrs = None

        div = html_open_tag('div', node, extra_attrs)
        context.lit(div)
        context.cr()
        context.newline()
        self.render_children(node, context)
        context.cr()
        context.newline()
        context.lit('</div>')
        context.blankline()

    def figure(self, node: Figure, context: MarkdownRenderContext) -> None:
        figure = html_open_tag('figure', node, {'class': 'figure'})
        context.lit(figure)
        context.cr()
        context.newline()
        self.render_children(node, context)
        context.cr()
        context.newline()
        context.lit('</figure>')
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
        context.lit('{' + f'={node.format}' + '}')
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
                context.lit(table_separator_row(rows[i-1]))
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
            table_separator_row(rows[-1])
            context.cr()

        if caption and caption.children:
            context.newline()
            self.render_node(caption, context)

        context.blankline()

    def str_(self, node: Str, context: MarkdownRenderContext) -> None:
        context.out(node.text)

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
        context.lit(render_verbatim_node(node))

    def raw_inline(self, node: RawInline, context: MarkdownRenderContext) -> None:
        s = render_verbatim_node(node)
        context.lit(s + '{=' + node.format + '}')

    def inline_math(self, node: InlineMath, context: MarkdownRenderContext) -> None:
        context.lit(f'${node.text}$')

    def display_math(self, node: DisplayMath, context: MarkdownRenderContext) -> None:
        context.cr()
        context.newline()
        context.lit(f'$$\n{node.text}\n$$')
        context.blankline()

    def url(self, node: Url, context: MarkdownRenderContext) -> None:
        context.lit(f'<{node.text}>')

    def email(self, node: Email, context: MarkdownRenderContext) -> None:
        context.lit(f'<{node.text}>')

    def footnote_reference(self, node: FootnoteReference, context: MarkdownRenderContext) -> None:
        context.lit(f'[^{node.text}]')

    def smart_punctuation(self, node: SmartPunctuation, context: MarkdownRenderContext) -> None:
        context.lit(node.text)

    def emph(self, node: Emph, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '*')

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
        self._render_inline_container(node, context, '==')

    def superscript(self, node: Superscript, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '^')

    def subscript(self, node: Subscript, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '~')

    def insert(self, node: Insert, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '^^')

    def delete(self, node: Delete, context: MarkdownRenderContext) -> None:
        self._render_inline_container(node, context, '~~')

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
    
