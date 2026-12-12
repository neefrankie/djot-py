from contextlib import contextmanager
from dataclasses import dataclass, field
from itertools import count
import re
from typing import Dict, List, NamedTuple, Set

from djot.common import (
    OrdinalKind,
    Alignment,
    AttrBuilder,
)
from djot.logger import logger

from djot.ast import (
    AstNode,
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
    CaptionKind,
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
    SmartPunctType,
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
from .utils import (
    escape_html_attribute,
    escape_html_text,
)
from .renderer import (
    BaseRenderer,
)

class NormalElement(NamedTuple):
    open_tag: str
    close_tag: str

def default_counter():
    return count(1)

@dataclass(slots=True)
class HTMLRenderContext:
    loose: bool = True # control whether para should generate p tag when used inside list.
    # Footnote label to unique id mapping.
    # This is used to solve the problem of a foonote definition
    # referenced at multiple places.
    footnote_index: Dict[str, int] = field(default_factory=dict)
    next_footnote_index: count = field(default_factory=default_counter)
    fnref_id_emitted: Set[str] = field(default_factory=set)
    references: Dict[str, Reference] = field(default_factory=dict)

    @contextmanager
    def loose_state(self, new_loose: bool):
        old = self.loose
        self.loose = new_loose
        try:
            yield
        finally:
            self.loose = old

    def get_foonote_id(self, label: str) -> int:
        if label in self.footnote_index:
            return self.footnote_index[label]

        new_id = next(self.next_footnote_index)
        self.footnote_index[label] = new_id
        return new_id

    def footnote_reference_attrs(self, label: str, index: int) -> Dict[str, str]:
        """Attribute on footnote reference."""
        attrs: Dict[str, str] = {}
        # If a footnote reference is first seen,
        # add a unique id so that it could be backlinked;
        # otherwise do not add backlink.
        # <sup id="fnref2" href="#fn2">2</sup>
        # <sup>2</sup>
        # 
        # 2. <p id="fn2">Footnote definition<a href="#fnref2">↩︎</a></p>
        # The second reference should not have backlink
        # since ID is unique.
        if label not in self.fnref_id_emitted:
            # for backlink from footnote definition.
            # The presence of id indicates if it is first seen.
            attrs['id'] = f'fnref{index}' 
            self.fnref_id_emitted.add(label)

        attrs['href'] = f'#fn{index}'
        attrs['role'] = 'doc-noteref'

        return attrs

def render_attributes(
    node: AstNode,
    extra_attrs: Dict[str, str] | None = None
) -> str:
    builder = AttrBuilder()
    if extra_attrs:
        builder.update(extra_attrs)

    if node.attributes:
        builder.update(node.attributes)

    if node.auto_attributes:
        builder.update(node.auto_attributes)

    if node.pos:
        sp = node.pos.start
        ep = node.pos.end
        builder['data-startpos'] = f"{sp.line}:{sp.col}:{sp.offset}"
        builder['data-endpos'] = f"{ep.line}:{ep.col}:{ep.offset}"

    if builder.is_empty:
        return ''
    
    return ' ' + ' '.join(
        f'{k}="{escape_html_attribute(v)}"'
        for k, v in builder.items()
    )

def render_open_tag(
    tag: str, 
    node: AstNode, 
    extra_attrs: Dict[str, str] | None = None
) -> str:
    attributes = ''
    if (
        node.attributes
        or node.auto_attributes
        or extra_attrs
        or node.pos
    ):
        attributes = render_attributes(node, extra_attrs)

    return f'<{tag}{attributes}>'

def render_close_tag(tag: str) -> str:
    return f'</{tag}>'

def render_normal_tag(
    tag: str, 
    node: AstNode, 
    extra_attrs: Dict[str, str] | None = None
) -> NormalElement:
    return NormalElement(
        open_tag=render_open_tag(tag, node, extra_attrs),
        close_tag=render_close_tag(tag),
    )

class HTMLRenderer(BaseRenderer, Visitor[HTMLRenderContext, str]):
    def _add_backlink(self, note: str, ident: int) -> str:
        backlink = f'<a href="#fnref{ident}" role="doc-backlink">\u21A9\uFE0E</a>' # ↩︎ symbol

        note = note.strip()
        # Similar to re.compile(r'</p>([\r\n])*$')
        if note.startswith('<p') and note.endswith('</p>'):
            return note[:-4] + backlink + '</p>'
        else:
            return note + f'<p>{backlink}</p>'

    
    def render_notes(self, notes: Dict[str, Footnote], context: HTMLRenderContext) -> str:
        # Filter
        ordered_footnotes: Dict[int, Footnote] = {
            idx: notes[label]
            for label, idx in context.footnote_index.items()
            if label in notes
        }

        rendered: Dict[int, str] = {
            idx: self.footnote(fn, context)
            for idx, fn in ordered_footnotes.items()
        }

        result = []
        for idx, note in rendered.items():
            note = self._add_backlink(note, idx)
            result.append(f'<li id="fn{idx}">\n{note}</li>\n')

        return f'<section role="doc-endnotes">\n<hr>\n<ol>\n{''.join(result)}</ol>\n</section>\n'

    def in_tags(
        self,
        wrapper: NormalElement,
        node: HasChildren,
        context: HTMLRenderContext,
        newlines: int,
    ):
        after_open_space = '\n' if newlines >= 2 else ''
        after_close_space = '\n' if newlines >= 1 else ''

        children = self.render_children(node, context)
        return f'{wrapper.open_tag}{after_open_space}{children}{wrapper.close_tag}{after_close_space}'

    def render(self, doc: Doc) -> str:
        context = HTMLRenderContext()
        context.references = doc.references
        return self.render_node(doc, context)

    def render_node(self, node: AstNode, context: HTMLRenderContext) -> str:
        return self.visit(node, context)
    
    def render_children(
        self, 
        node: HasChildren, 
        context: HTMLRenderContext
    ) -> str:
        return ''.join(
            self.render_node(child, context)
            for child in node.iter_children()
        )

    

    def doc(self, node: Doc, context: HTMLRenderContext) -> str:
        result = self.render_children(
            node,
            context
        )
        
        if next(context.next_footnote_index) > 1:
            result += self.render_notes(node.footnotes, context)

        return result

    def para(self, node: Para, context: HTMLRenderContext) -> str:
        if context.loose:
            return self.in_tags(
                render_normal_tag('p', node), 
                node, 
                context, 
                1
            )
        else:
            return f'{self.render_children(node, context)}\n'

    def heading(self, node: Heading, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag(f'h{node.level}', node),
            node, 
            context, 
            1
        )

    def thematic_break(self, node: ThematicBreak, context: HTMLRenderContext) -> str:
        return f'{render_open_tag('hr', node)}\n'

    def section(self, node: Section, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('section', node), 
            node, 
            context, 
            2
        )

    def div(self, node: Div, context: HTMLRenderContext) -> str:
        if node.name:
            extra_attrs = {'class': node.name}
        else:
            extra_attrs = None

        return self.in_tags(
            render_normal_tag('div', node, extra_attrs), 
            node,
            context,
            2
        )

    def figure(self, node: Figure, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('figure', node, {'class': 'figure'}), 
            node,
            context,
            2,
        )

    def code_block(self, node: CodeBlock, context: HTMLRenderContext) -> str:
        result: List[str] = []
        result.append(render_open_tag('pre', node))

        lang = ''
        if node.lang:
            lang = f' class="language={escape_html_attribute(node.lang)}"'

        result.append(f'<code{lang}>')
        result.append(escape_html_text(node.text))
        result.append(render_close_tag('code'))
        result.append(render_close_tag('pre'))
        result.append('\n')
        return ''.join(result)

    def raw_block(self, node: RawBlock, context: HTMLRenderContext) -> str:
        if node.format == 'html':
            return node.text
        return ''

    def block_quote(self, node: BlockQuote, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('blockquote', node),
            node,
            context,
            2
        )

    def ordered_list(self, node: OrderedList, context: HTMLRenderContext) -> str:
        extra_attrs = {}
        if node.start and node.start != 1:
            extra_attrs['start'] = str(node.start)

        if node.style.ordinal != OrdinalKind.DECIMAL:
            extra_attrs['type'] = node.style.ordinal.value

        with context.loose_state(node.loose):
            return self.in_tags(
                render_normal_tag('ol', node, extra_attrs), 
                node,
                context,
                2,
            )


    def bullet_list(self, node: BulletList, context: HTMLRenderContext) -> str:
        with context.loose_state(node.loose):
            return self.in_tags(
                render_normal_tag('ul', node), 
                node, 
                context, 
                2
            )

    def task_list(self, node: TaskList, context: HTMLRenderContext) -> str:
        with context.loose_state(node.loose):
            return self.in_tags(
                render_normal_tag('ul', node, {'class': 'task-list'}), 
                node, 
                context, 
                2, 
                
            )

    def definition_list(self, node: DefinitionList, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('dl', node), 
            node, 
            context, 
            2
        )
    
    def table(self, node: Table, context: HTMLRenderContext) -> str:        
        return self.in_tags(
            render_normal_tag('table', node),
            node,
            context,
            2
        )

    def str_(self, node: Str, context: HTMLRenderContext) -> str:
        if node.attributes:
            return f'{render_open_tag("span", node)}{escape_html_text(node.text)}</span>'
        else:
            return escape_html_text(node.text)

    def soft_break(self, node: SoftBreak, context: HTMLRenderContext) -> str:
        return '\n'

    def hard_break(self, node: HardBreak, context: HTMLRenderContext) -> str:
        return '<br>\n'

    def non_breaking_space(self, node: NonBreakingSpace, context: HTMLRenderContext) -> str:
        return '&nbsp;'

    def symb(self, node: Symb, context: HTMLRenderContext):
        return escape_html_text(f':{node.alias}:')

    def verbatim(self, node: Verbatim, context: HTMLRenderContext) -> str:
        return f'{render_open_tag('code', node)}{escape_html_text(node.text)}{render_close_tag('code')}'

    def raw_inline(self, node: RawInline, context: HTMLRenderContext) -> str:
        if node.format == 'html':
            return node.text
        return ''

    def inline_math(self, node: InlineMath, context: HTMLRenderContext) -> str:
        return f'{render_open_tag('span', node, {'class': 'math inline'})}\\({escape_html_text(node.text)}\\){render_close_tag('span')}'

    def display_math(self, node: DisplayMath, context: HTMLRenderContext) -> str:
        return f'{render_open_tag('span', node, {'class': 'math display'})}\\[{escape_html_text(node.text)}\\]{render_close_tag('span')}'

    def url(self, node: Url, context: HTMLRenderContext) -> str:
        return self._url_email(node)

    def email(self, node: Email, context: HTMLRenderContext) -> str:
        return self._url_email(node)

    def _url_email(self, node: Url | Email) -> str:
        extra_attr: Dict[str, str] = {}
        if node.tag == 'email':
            extra_attr['href'] = f'mailto:{node.text}'
        else:
            extra_attr['href'] = node.text

        return f'{render_open_tag('a', node, extra_attr)}{escape_html_text(node.text)}{render_close_tag('a')}'

    def footnote_reference(self, node: FootnoteReference, context: HTMLRenderContext) -> str:
        label = node.text
        index = context.get_foonote_id(label)
        extra_attrs = context.footnote_reference_attrs(label, index)
        
        return f'{render_open_tag('a', node, extra_attrs)}<sup>{escape_html_text(str(index))}</sup></a>'


    def smart_punctuation(self, node: SmartPunctuation, context: HTMLRenderContext) -> str:
        match node.type:
            case SmartPunctType.RIGHT_SINGLE_QUOTE:
                return "’"
            case SmartPunctType.LEFT_SINGLE_QUOTE:
                return "‘"
            case SmartPunctType.RIGHT_DOUBLE_QUOTE:
                return "”"
            case SmartPunctType.LEFT_DOUBLE_QUOTE:
                return "“"
            case SmartPunctType.ELLIPSES:
                return "…"
            case SmartPunctType.EM_DASH:
                return "—"
            case SmartPunctType.EN_DASH:
                return "–"

    def emph(self, node: Emph, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('em', node),
            node,
            context,
            0
        )

    def strong(self, node: Strong, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('strong', node),
            node,
            context,
            0
        )

    def link(self, node: Link, context: HTMLRenderContext) -> str:
        return self._link_image(node, context)

    def image(self, node: Image, context: HTMLRenderContext) -> str:
        return self._link_image(node, context)

    def _link_image(self, node: Link | Image, context: HTMLRenderContext) -> str:
        extra_attr = {}
        dest: str | None = node.destination
        if node.reference:
            ref = context.references.get(node.reference, None)
            if ref:
                dest = ref.destination
                if node.tag == 'image':
                    extra_attr['alt'] = get_string_content(node)
                    extra_attr['src'] = dest
                else:
                    extra_attr['href'] = dest

                if ref.attributes:
                    for k, v in ref.attributes.items():
                        if not node.attributes or k not in node.attributes:
                            extra_attr[k] = v

            else:
                logger.warning(f'Reference: {node.reference} not found')
        else:
            if node.tag == 'image':
                extra_attr['alt'] = get_string_content(node)
                if dest:
                    extra_attr['src'] = dest
            else:
                if dest:
                    extra_attr['href'] = dest

        if node.tag == 'image':
            return render_open_tag('img', node, extra_attr)
        else:
            return self.in_tags(
                render_normal_tag('a', node, extra_attr),
                node,
                context,
                0,
            )

    def span(self, node: Span, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('span', node),
            node,
            context,
            0
        )

    def mark(self, node: Mark, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('mark', node),
            node,
            context,
            0
        )

    def superscript(self, node: Superscript, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('sup', node), 
            node, 
            context,
            0
        )

    def subscript(self, node: Subscript, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('sub', node),
            node,
            context,
            0
        )

    def insert(self, node: Insert, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('ins', node),
            node,
            context,
            0
        )

    def delete(self, node: Delete, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('del', node),
            node,
            context,
            0
        )

    def double_quoted(self, node: DoubleQuoted, context: HTMLRenderContext) -> str:
        result = "“"
        result += self.render_children(node, context)
        result += "”"
        return result

    def single_quoted(self, node: SingleQuoted, context: HTMLRenderContext) -> str:
        result = "‘"
        result += self.render_children(node, context)
        result += "’"
        return result

    def list_item(self, node: ListItem, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('li', node),
            node, 
            context, 
            2
        )

    def task_list_item(self, node: TaskListItem, context: HTMLRenderContext) -> str:
        result = '<li>\n'
        if node.checkbox == CheckboxStatus.CHECKED:
            result += '<input disabled="" type="checkbox" checked=""/>\n'
        else:
            result += '<input disabled="" type="checkbox">'

        result += self.render_children(node, context)
        result += render_close_tag('li')
        result += '\n'
        return result

    def definition_list_item(self, node: DefinitionListItem, context: HTMLRenderContext) -> str:
        result = self.render_node(node.term, context)
        result += self.render_node(node.definition, context)
        return result

    def term(self, node: Term, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('dt', node), 
            node, 
            context, 
            2
        )
    
    def definition(self, node: Definition, context: HTMLRenderContext):
        return self.in_tags(
            render_normal_tag('dd', node), 
            node, 
            context, 
            2
        )

    def row(self, node: Row, context: HTMLRenderContext) -> str:
        return self.in_tags(
            render_normal_tag('tr', node), 
            node, 
            context, 
            2
        )

    def cell(self, node: Cell, context: HTMLRenderContext):
        cell_attr: Dict[str, str] = {}
        if node.align != Alignment.DEFAULT:
            cell_attr['style'] = f'text-align: {node.align.value}'

        tag = 'th' if node.head else 'td'
        return self.in_tags(
            render_normal_tag(tag, node,  cell_attr), 
            node,
            context,
            1,
        )

    def caption(self, node: Caption, context: HTMLRenderContext) -> str:
        result = ''
        match node.kind:
            case CaptionKind.FIGURE:
                result += self.in_tags(
                    render_normal_tag('figcaption', node), 
                    node,
                    context, 
                    2
                )
            case CaptionKind.TABLE:
                result += self.in_tags(
                    render_normal_tag('caption', node),
                    node, 
                    context, 
                    1
                )
        return result

    def footnote(self, node: Footnote, context: HTMLRenderContext) -> str:
        return self.render_children(node, context)

    def reference(self, node: Reference, context: HTMLRenderContext) -> str:
        return ''

    def fallback(self, node: AstNode, context: HTMLRenderContext) -> str:
        return ''
        

def render_html(ast: Doc) -> str:
    renderer = HTMLRenderer()
    return renderer.render(ast)
