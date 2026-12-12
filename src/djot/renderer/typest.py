from contextlib import contextmanager
from dataclasses import dataclass, field
from itertools import count
import string
from typing import Dict, Iterable, List, Tuple

from djot.common import (
    Alignment,
)
from djot.logger import logger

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
    AttrPlacement,
    attr_placement,
    verbatim_delim,
    is_indent_or_newline,
    begins_with_whitespace,
    ends_with_whitespace,
    escape_typst,
)
from .renderer import BaseRenderer

# Equivalent to JS regex `\w`, or [A-Za-z0-9_]
WORD_CHARS = frozenset(string.ascii_letters + string.digits + '_')

def default_counter():
    return count(1)

@dataclass(slots=True)
class FootnoteIdGenerator:
    counter: count = field(default_factory=default_counter)
    label_ids: Dict[str, int] = field(default_factory=dict)

    def generate(self, label: str) -> Tuple[str, bool]:
        if label in self.label_ids:
            return f'fn{self.label_ids[label]}', False
        else:
            id_ = next(self.counter)
            self.label_ids[label] = id_
            return f'fn{self.label_ids[label]}', True

@dataclass(slots=True)
class TypeRenderContext:
    footnotes: Dict[str, Footnote]
    references: Dict[str, Reference]

    fn_id_generator: FootnoteIdGenerator = field(default_factory=FootnoteIdGenerator)

    softbreak_disabled: bool = False

    prefixes: List[str] = field(default_factory=list)
    prefix_end_col: int = 0

    # control whether a cr should be added at line end
    is_line_start: bool = True
    # How many characters are written on the current line
    column: int = 0

    needs_blankline: bool = False
    buffer: List[str] = field(default_factory=list)

    @contextmanager
    def disabled_softbreak(self):
        self.softbreak_disabled = True
        try:
            yield
        finally:
            self.softbreak_disabled = False

    def get_reference_dest(self, label: str) -> str | None:
        reference = self.references.get(label, None)
        if reference:
            return reference.destination
        return None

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
        self.lit(escape_typst(s))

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


    def space(self):
        self.lit(' ')

    def soft_break(self):
        if self.softbreak_disabled:
            self.lit(' ')
        else:
            self.newline()

    def hard_break(self):
        self.lit(' \\') # add escape.
        self._add_newline() # add newline and any leading prefixes for next line.
            

    def is_previous_word_char(self) -> bool:
        if not self.buffer:
            return False
        
        s = self.buffer[-1]
        return len(s) > 0 and s[-1] in WORD_CHARS
    

class TypestRenderer(BaseRenderer, Visitor[TypeRenderContext, None]):
    """
    TypestRenderer renders AST to Typst document.

    Since Typst does not support LaTeX nativaly,
    we use Mitex to wrap LaTeX math.
    You have to include Mitex in your final output:

    #import "@preview/mitex:0.2.8": *
    """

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

    def _render_verbatim_node(self, node: HasText, ctx: TypeRenderContext):
        ticks = verbatim_delim(node, 1)
        ctx.lit(ticks)
        if node.text.startswith('`'):
            ctx.lit(' ')
        ctx.lit(node.text)
        if node.text.endswith('`'):
            ctx.lit(' ')
        ctx.lit(ticks)


    def render(self, doc: Doc) -> str:
        ctx = TypeRenderContext(
            footnotes=doc.footnotes,
            references=doc.references,
        )

        self.render_node(doc, ctx)
        return ''.join(ctx.buffer)

    def render_node(self, node: AstNode, ctx: TypeRenderContext):
        ctx.do_blank_lines()

        self.visit(node, ctx)

    def render_children2(self, children: Iterable[AstNode], ctx: TypeRenderContext):
        for child in children:
            self.render_node(child, ctx)

    def fallback(self, node: AstNode, context: TypeRenderContext) -> None:
        raise Exception(f'No renderer defined  for node type {node.tag}')

    def doc(self, node: Doc, context: TypeRenderContext) -> None:
        self.render_children2(node.children, context)
        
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

    def para(self, node: Para, context: TypeRenderContext) -> None:
        self.render_children2(node.children, context)
        context.blankline()

    def heading(self, node: Heading, context: TypeRenderContext) -> None:
        equals = '=' * node.level
        context.lit(equals + ' ')
        with context.disabled_softbreak():
            self.render_children2(node.children, context)
        context.blankline()

    def thematic_break(self, node: ThematicBreak, context: TypeRenderContext) -> None:
        context.lit(f'#divider()')
        context.blankline()

    def section(self, node: Section, context: TypeRenderContext) -> None:
        self.render_children2(node.children, context)

    
    def div(self, node: Div, context: TypeRenderContext) -> None:
        self.render_children2(node.children, context)
        context.blankline()

    def figure(self, node: Figure, context: TypeRenderContext) -> None:
        context.lit('#figure(')
        
        context.push_prefix('  ')
        if node.children:
            context.cr()
            self.render_children2(node.children, context)
            context.lit(',')
        if node.caption:
            context.cr()
            context.lit('caption: ')
            self.render_children2(node.caption.children, context)
            context.lit(',')
        context.pop_prefix()
        context.cr()
        context.lit(')')
        context.blankline()

    def code_block(self, node: CodeBlock, context: TypeRenderContext) -> None:
        ticks = verbatim_delim(node, 3)
        context.lit(ticks)
        if node.lang:
            context.lit(node.lang)

        context.cr()
        context.lit_lines(node.text)
        context.cr()
        context.lit(ticks)
        context.blankline()

    def raw_block(self, node: RawBlock, context: TypeRenderContext) -> None:
        ticks = verbatim_delim(node, 3)
        context.lit_lines(ticks)
        context.lit(node.format)
        context.cr()
        context.lit_lines(node.text)
        context.cr()
        context.lit(ticks)
        context.blankline()

    def block_quote(self, node: BlockQuote, context: TypeRenderContext) -> None:
        context.lit('#quote()[')
        context.cr()
        self.render_children2(node.children, context)
        context.lit(']')
        context.blankline()


    def ordered_list(self, node: OrderedList, context: TypeRenderContext) -> None:
        items = node.children

        for i, item in enumerate(items):
            if i > 0:
                context.cr()

            context.lit('+')
            context.blankline(False)
            context.space()
            context.push_prefix('  ')
            self.render_children2(item.children, context)
            context.pop_prefix()

        context.blankline()

    def bullet_list(self, node: BulletList, context: TypeRenderContext) -> None:
        items = node.children

        for i, item in enumerate(items):
            if i > 0:
                context.cr()

            context.lit('-')
            context.blankline(False)
            context.space()
            context.push_prefix('  ')
            self.render_children2(item.children, context)
            context.pop_prefix()

        context.blankline()

    def task_list(self, node: TaskList, context: TypeRenderContext) -> None:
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
            self.render_children2(item.children, context)
            context.pop_prefix()

        if not loose:
            context.blankline()
    
    def definition_list(self, node: DefinitionList, context: TypeRenderContext) -> None:
        items = node.children
        for i, item in enumerate(items):
            if i > 0:
                context.newline()
            context.lit('/')
            context.blankline(False)
            context.space()
            self.term(item.term, context)
            context.lit(':')
            context.space()
            self.definition(item.definition, context)


    def table(self, node: Table, context: TypeRenderContext) -> None:
        caption = node.caption
        rows = node.children

        if caption:
            context.lit('#figure(')
            context.push_prefix('  ')
            context.cr()

        context.lit('#table(')
        context.push_prefix('  ')
        context.cr()

        col = 0
        if rows:
            col = len(rows[0].children)
        context.lit(f'columns: {col},')

        for row in rows:
            if row.head:
                context.lit('table.header(')

            for j, cell in enumerate(row.children):
                if j != 0:
                    context.space()

                if cell.align != Alignment.DEFAULT:
                    context.lit(f'table.cell({cell.align.value})')
                context.lit('[')
                self.render_children2(cell.children, context)
                context.lit('],')

            if row.head:
                context.lit('),')

            # Newline at row end.
            context.cr()

        if caption and caption.children:
            context.newline()
            self.render_node(caption, context)

        context.pop_prefix()
        context.lit(')')

        if caption:
            context.lit(',')
            context.cr()
            self.caption(caption, context)
            context.pop_prefix()
        
        context.blankline()

    def str_(self, node: Str, context: TypeRenderContext) -> None:
        context.out(node.text)
        

    def soft_break(self, node: SoftBreak, context: TypeRenderContext) -> None:
        context.soft_break()

    def hard_break(self, node: HardBreak, context: TypeRenderContext) -> None:
        context.hard_break()

    def non_breaking_space(self, node: NonBreakingSpace, context: TypeRenderContext) -> None:
        context.space()

    def symb(self, node: Symb, context: TypeRenderContext) -> None:
        context.lit(f':{node.alias}:')

    def verbatim(self, node: Verbatim, context: TypeRenderContext) -> None:
        self._render_verbatim_node(node, context)

    def raw_inline(self, node: RawInline, context: TypeRenderContext) -> None:
        self._render_verbatim_node(node, context)

    def inline_math(self, node: InlineMath, context: TypeRenderContext) -> None:
        # Use mitex to wrap latex since typst math
        # is not latex math.
        context.lit('#mi"')
        context.lit(node.text)
        context.lit('")')

    def display_math(self, node: DisplayMath, context: TypeRenderContext) -> None:
        context.lit('#mitex(`')
        context.cr()
        context.lit(node.text)
        context.cr()
        context.lit('`)')
        context.blankline()

    def url(self, node: Url, context: TypeRenderContext) -> None:
        # https://example.com
        # #link("https://example.com")
        context.lit(f'#link("{node.text}")')

    def email(self, node: Email, context: TypeRenderContext) -> None:
        context.lit(f'#link("{node.text}")[]')

    def footnote_reference(self, node: FootnoteReference, context: TypeRenderContext) -> None:
        # #footnote[https://typst.app/app] <fn>
        # @fn or #footnote(<fn>)
        label = node.text
        fnref, has_seen = context.fn_id_generator.generate(label)
        if has_seen:
            context.lit(f'@{fnref}')
        else:
            context.lit('#footnote[')
            fn = context.footnotes.get(label, None)
            if fn:
                self.footnote(fn, context)
            context.lit(f']')
            context.space()
            context.lit(f'<{fnref}>')

    def smart_punctuation(self, node: SmartPunctuation, context: TypeRenderContext) -> None:
        context.lit(node.text)

    def emph(self, node: Emph, context: TypeRenderContext) -> None:
        context.lit('_')
        self.render_children2(node.children, context)
        context.lit('_')

    def strong(self, node: Strong, context: TypeRenderContext) -> None:
        context.lit('*')
        self.render_children2(node.children, context)
        context.lit('*')

    def link(self, node: Link, context: TypeRenderContext) -> None:
        # #link("https://example.com")
        # #link("https://example.com")[
        #   See example.com
        # ]
        context.lit('#link(')

        if node.reference:
            dest = context.get_reference_dest(node.reference)
            if dest:
                context.lit(f'"{dest}"')
            else:
                logger.warning(f'Reference {node.reference} not found')
        elif node.destination:
            context.lit(node.destination)
        context.lit(')')
        context.lit('[')
        self.render_children2(node.children, context)
        context.lit(']')

    def image(self, node: Image, context: TypeRenderContext) -> None:
        context.lit('image(')
        if node.reference:
            dest = context.get_reference_dest(node.reference)
            if dest:
                context.lit(f'"{dest}"')
            else:
                logger.warning(f'Reference {node.reference} not found')
        elif node.destination:
            context.lit(f'"{node.destination}"')

        context.lit(')')

    def span(self, node: Span, context: TypeRenderContext) -> None:
        context.lit('[')
        self.render_children2(node.children, context)
        context.lit(']')

    def mark(self, node: Mark, context: TypeRenderContext) -> None:
        context.lit('#highlighted[')
        self.render_children2(node.children, context)
        context.lit(']')

    def superscript(self, node: Superscript, context: TypeRenderContext) -> None:
        context.lit('#sup[')
        self.render_children2(node.children, context)
        context.lit(']')

    def subscript(self, node: Subscript, context: TypeRenderContext) -> None:
        context.lit('#sub[')
        self.render_children2(node.children, context)
        context.lit(']')

    def insert(self, node: Insert, context: TypeRenderContext) -> None:
        context.lit('#underline[')
        self.render_children2(node.children, context)
        context.lit(']')

    def delete(self, node: Delete, context: TypeRenderContext) -> None:
        context.lit('#strike[')
        self.render_children2(node.children, context)
        context.lit(']')

    def double_quoted(self, node: DoubleQuoted, context: TypeRenderContext) -> None:
        context.lit('"')
        self.render_children2(node.children, context)
        context.lit('"')

    def single_quoted(self, node: SingleQuoted, context: TypeRenderContext) -> None:
        context.lit("'")
        self.render_children2(node.children, context)
        context.lit("'")


    def list_item(self, node: ListItem, context: TypeRenderContext) -> None:
        pass

    def task_list_item(self, node: TaskListItem, context: TypeRenderContext) -> None:
        pass

    def definition_list_item(self, node: DefinitionListItem, context: TypeRenderContext) -> None:
        pass

    def term(self, node: Term, context: TypeRenderContext) -> None:
        self.render_children2(node.children, context)

    def definition(self, node: Definition, context: TypeRenderContext) -> None:
        self.render_children2(node.children, context)

    def row(self, node: Row, context: TypeRenderContext) -> None:
        pass

    def cell(self, node: Cell, context: TypeRenderContext) -> None:
        pass

    def caption(self, node: Caption, context: TypeRenderContext) -> None:
        context.lit('caption: [')
        self.render_children2(node.children, context)
        context.lit('],')

    def footnote(self, node: Footnote, context: TypeRenderContext) -> None:
        context.blankline(False)
        self.render_children2(node.children, context)

    def reference(self, node: Reference, context: TypeRenderContext) -> None:
        pass


def render_djot(
    doc: Doc,
    *,
    wrap_width: int = 0
) -> str:
    return TypestRenderer(wrap_width=wrap_width).render(doc)
    
