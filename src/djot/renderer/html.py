from dataclasses import dataclass, field
from itertools import count
import re
from typing import Dict, Sequence, Set, Tuple

from djot.common import (
    OrdinalKind,
    Alignment,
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
    get_string_content
)

    

@dataclass(slots=True)
class HTMLRenderContext:
    footnote_index: Dict[str, int] = field(default_factory=dict)
    next_footnote_index: count = field(default_factory=count)

class HTMLRenderer:
    RE_NEEDS_ESCAPE = re.compile(r'[&<>]')
    RE_NEEDS_ESCAPE_ATTR = re.compile(r'[&<>"]')
    RE_END_P = re.compile(r'</p>([\r\n])*$')

    def __init__(self):
        self.tight = False
        # Footnote label to unique id mapping.
        # This is used to solve the problem of a foonote definition
        # referenced at multiple places.
        self.footnote_index: Dict[str, int] = {}
        self.next_footnote_index = count(1)
        self.fnref_id_emitted: Set[str] = set()

        self.references: Dict[str, Reference] = {}

    def get_foonote_id(self, label: str) -> int:
        if label in self.footnote_index:
            return self.footnote_index[label]

        new_id = next(self.next_footnote_index)
        self.footnote_index[label] = new_id
        return new_id

    def create_fnref_attrs(self, label: str) -> Tuple[Dict[str, str], int]:
        index = self.get_foonote_id(label)
        attrs: Dict[str, str] = {}
        if label not in self.fnref_id_emitted:
            attrs['id'] = f'fnref{index}' # for backlink from footnote definition.
            self.fnref_id_emitted.add(label)

        attrs['href'] = f'#fn{index}'
        attrs['role'] = 'doc-noteref'

        return attrs, index

    def escape(self, s: str) -> str:
        if self.RE_NEEDS_ESCAPE.search(s):
            return (
                s.replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
            )
        else:
            return s

    def escape_attribute(self, s: str) -> str:
        if self.RE_NEEDS_ESCAPE_ATTR.search(s):
            return (
                s.replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;')
            )
        else:
            return s

    def render_attributes(
        self,
        node: AstNode,
        extra_attrs: Dict[str, str] | None = None
    ) -> str:
        result = ''
        if extra_attrs:
            for k, v in extra_attrs.items():
                if k == 'class':
                    if node.attributes and 'class' in node.attributes:
                        v = f'{v} {node.attributes["class"]}'
                    result += f' {k}="{self.escape_attribute(v)}"'
                else:
                    result += f' {k}="{self.escape_attribute(v)}"'

        attributes  = node.attributes or {}

        if attributes:
            for k, v in attributes.items():
                if not (k == 'class' and extra_attrs and 'class' in extra_attrs):
                    result += f' {k}="{self.escape_attribute(v)}"'

        if node.pos:
            sp = node.pos.start
            ep = node.pos.end
            result += f' data-startpos="{sp.line}:{sp.col}:{sp.offset}" data-endpos="{ep.line}:{ep.col}:{ep.offset}"'

        return result

    def render_tag(
        self, 
        tag: str, 
        node: AstNode, 
        extra_attrs: Dict[str, str] | None = None
    ) -> str:
        attributes = ''
        if node.attributes or extra_attrs or node.pos:
            attributes = self.render_attributes(node, extra_attrs)

        return f'<{tag}{attributes}>'

    def render_close_tag(self, tag: str) -> str:
        return f'</{tag}>'

    def in_tags[T: AstNode](
        self, 
        tag: str, 
        node: HasChildren[T],
        newlines: int, # 0 none, 1 after close, 3 both after open and close
        extra_attrs: Dict[str, str] | None = None
    ) -> str:
        """
        Render a node with children.
        This is why the AST tries to squeeze all children into children field.
        This way you can handle all children elements in one shot.
        However, if you want to have more fields to represent various
        aspects of a container element, this approach won't work.
        For example, if you put caption and rows of table into separator fields,
        you cannot use this function to render all children.
        """
        after_open_space = '\n' if newlines >= 2 else ''
        after_close_space = '\n' if newlines >= 1 else ''

        open_tag = self.render_tag(tag, node, extra_attrs)
        children = self.render_children(node.children)
        return f'{open_tag}{after_open_space}{children}</{tag}>{after_close_space}'

    def add_backlink(self, note: str, ident: int) -> str:
        backlink = f'<a href="#fnref{ident}" role="doc-backlink">\u21A9\uFE0E</a>'

        if self.RE_END_P.search(note):
            return self.RE_END_P.sub(f'{backlink}</p>\1', note)
        else:
            return note + f'<p>{backlink}</p>'

    
    def render_notes(self, notes: Dict[str, Footnote]) -> str:
        result = ''
        rendered_notes: Dict[str, str] = {} # label to rendered note

        for label, fn in notes.items():
            rendered_notes[label] = self.render_children(fn.children)

        ordered_footnotes: Dict[int, str] = {
            idx: rendered_notes[label]
            for label, idx in self.footnote_index.items()
            if label in rendered_notes
        }

        result = '<section role="doc-endnotes">\n<hr>\n<ol>\n'
        for idx, note in ordered_footnotes.items():
            result += f'<li id="fn{idx}">\n'
            result += self.add_backlink(note, idx)
            result += f'</li>\n'

        result += '</ol>\n</section>\n'
        return result

    def render_children[T: AstNode](self, children: Sequence[T]) -> str:
        result = ''
        old_tight = self.tight
        if hasattr(children, 'loose'):
            self.tight = not getattr(children, 'loose', False)

        for child in children:
            result += self.render_node(child)

        if hasattr(children, 'loose'):
            self.tight = old_tight

        return result

    def render(self, doc: Doc) -> str:
        self.references = doc.references
        return self.render_node(doc)

    def render_node(self, node: AstNode) -> str:
        match node:
            case Doc():
                return self.doc(node)
            case Para():
                return self.para(node)
            case BlockQuote():
                return self.block_quote(node)
            case Div():
                return self.div(node)
            case Section():
                return self.section(node)
            case Figure():
                return self.figure(node)
            case ListItem():
                return self.list_item(node)
            case TaskListItem():
                return self.task_list_item(node)
            case DefinitionList():
                return self.definition_list(node)
            case Definition():
                return self.definition(node)
            case BulletList():
                return self.bullet_list(node)
            case TaskList():
                return self.task_list(node)
            case OrderedList():
                return self.ordered_list(node)
            case Heading():
                return self.heading(node)
            case FootnoteReference():
                return self.footnote_reference(node)
            case Table():
                return self.table(node)
            case Caption():
                return self.caption(node)
            case Row():
                return self.row(node)
            case Cell():
                return self.cell(node)
            case ThematicBreak():
                return self.thematic_break(node)
            case CodeBlock():
                return self.code_block(node)
            case RawBlock():
                return self.raw_block(node)
            case Str():
                return self.str_(node)
            case SmartPunctuation():
                return self.smart_punctuation(node)
            case DoubleQuoted():
                return self.double_quoted(node)
            case SingleQuoted():
                return self.single_quoted(node)
            case Symb():
                return self.symb(node)
            case InlineMath():
                return self.inline_math(node)
            case DisplayMath():
                return self.display_math(node)
            case Verbatim():
                return self.verbatim(node)
            case RawInline():
                return self.raw_inline(node)
            case SoftBreak():
                return self.soft_break(node)
            case HardBreak():
                return self.hard_break(node)
            case NonBreakingSpace():
                return self.non_breaking_space(node)
            case Link() | Image():
                return self.link_image(node)
            case Url() | Email():
                return self.url_email(node)
            case Strong():
                return self.strong(node)
            case Emph():
                return self.emph(node)
            case Span():
                return self.span(node)
            case Mark():
                return self.mark(node)
            case Insert():
                return self.insert(node)
            case Delete():
                return self.delete(node)
            case Superscript():
                return self.superscript(node)
            case Subscript():
                return self.subscript(node)
            case _:
                return ''

    def doc(self, node: Doc) -> str:
        result = self.render_children(node.children)
        if next(self.next_footnote_index) > 1:
            result += self.render_notes(node.footnotes)

        return result

    def para(self, node: Para) -> str:
        if self.tight:
            return f'{self.render_children(node.children)}\n'
        else:
            return self.in_tags('p', node, 1)

    def block_quote(self, node: BlockQuote) -> str:
        return self.in_tags('blockquote', node, 2)

    def div(self, node: Div) -> str:
        if node.name:
            extra_attrs = {'class': node.name}
        else:
            extra_attrs = None

        return self.in_tags('div', node, 2, extra_attrs)

    def section(self, node: Section) -> str:
        return self.in_tags('section', node, 2)

    def figure(self, node: Figure) -> str:
        return self.in_tags('figure', node, 2, {'class': 'figure'})

    def caption(self, node: Caption) -> str:
        result = ''
        match node.kind:
            case CaptionKind.FIGURE:
                result += self.in_tags('figcaption', node, 2)
            case CaptionKind.TABLE:
                result += self.in_tags('caption', node, 1)
        return result

    def list_item(self, node: ListItem) -> str:
        return self.in_tags('li', node, 2)

    def task_list_item(self, node: TaskListItem) -> str:
        result = '<li>\n'
        if node.checkbox == CheckboxStatus.CHECKED:
            result += '<input disabled="" type="checkbox" checked=""/>\n'
        else:
            result += '<input disabled="" type="checkbox">'

        result += self.render_children(node.children)
        result += self.render_close_tag('li')
        result += '\n'
        return result

    def definition_list_item(self, node: DefinitionListItem) -> str:
        result = self.render_node(node.term)
        result += self.render_node(node.definition)
        return result

    def definition(self, node: Definition):
        return self.in_tags('dd', node, 2)

    def term(self, node: Term) -> str:
        return self.in_tags('dt', node, 2)

    def definition_list(self, node: DefinitionList) -> str:
        return self.in_tags('dl', node, 2)

    def bullet_list(self, node: BulletList) -> str:
        return self.in_tags('ul', node, 2)

    def task_list(self, node: TaskList) -> str:
        return self.in_tags('ul', node, 2, {'class': 'task-list'})

    def ordered_list(self, node: OrderedList) -> str:
        extra_attrs = {}
        if node.start and node.start != 1:
            extra_attrs['start'] = str(node.start)

        if node.style.ordinal != OrdinalKind.DECIMAL:
            extra_attrs['type'] = node.style.ordinal.value

        return self.in_tags('ol', node, 2, extra_attrs)

    def heading(self, node: Heading) -> str:
        return self.in_tags(f'h{node.level}', node, 1)

    def footnote_reference(self, node: FootnoteReference) -> str:
        result = ''
        label = node.text
        extra_attrs, index = self.create_fnref_attrs(label)
        result += self.render_tag('a', node, extra_attrs)
        result += '<sup>'
        result += self.escape(str(index))
        result += '</sup></a>'

        return result

    def table(self, node: Table) -> str:
        result = self.render_tag('table', node) + '\n'
        if node.caption:
            result += self.caption(node.caption) + '\n'

        result += self.render_children(node.children) + '\n'

        result += self.render_close_tag('table') + '\n'
        
        return result


    def row(self, node: Row) -> str:
        return self.in_tags('tr', node, 2)

    def cell(self, node: Cell):
        cell_attr: Dict[str, str] = {}
        if node.align != Alignment.DEFAULT:
            cell_attr['style'] = f'text-align: {node.align.value}'

        tag = 'th' if node.head else 'td'
        return self.in_tags(tag, node, 1, cell_attr)

    def thematic_break(self, node: ThematicBreak) -> str:
        result = ''
        result += self.render_tag('hr', node)
        result += '\n'
        return result

    def code_block(self, node: CodeBlock) -> str:
        result = ''
        result += self.render_tag('pre', node)
        result += '<code'
        if node.lang:
            result += f' class="language={self.escape_attribute(node.lang)}"'

        result += '>'
        result += self.escape(node.text)
        result += self.render_close_tag('code')
        result += self.render_close_tag('pre')
        result += '\n'
        return result

    def raw_block(self, node: RawBlock) -> str:
        result = ''
        result += self.render_tag('pre', node)
        if node.format == 'html':
            result += node.text
        return result

    def str_(self, node: Str) -> str:
        if node.attributes:
            return f'{self.render_tag("span", node)}{self.escape(node.text)}</span>'
        else:
            return self.escape(node.text)

    def smart_punctuation(self, node: SmartPunctuation) -> str:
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

    def double_quoted(self, node: DoubleQuoted) -> str:
        result = "“"
        result += self.render_children(node.children)
        result += "”"
        return result

    def single_quoted(self, node: SingleQuoted) -> str:
        result = "‘"
        result += self.render_children(node.children)
        result += "’"
        return result

    def symb(self, node: Symb):
        return self.escape(f':{node.alias}:')

    def inline_math(self, node: InlineMath) -> str:
        result = self.render_tag('span', node, {'class': 'math inline'})
        result += f'\\({self.escape(node.text)}\\)'
        result += self.render_close_tag('span')
        return result

    def display_math(self, node: DisplayMath) -> str:
        result = self.render_tag('span', node, {'class': 'math display'})
        result += f'\\[{self.escape(node.text)}\\]'
        result += self.render_close_tag('span')
        return result

    def verbatim(self, node: Verbatim) -> str:
        result = self.render_tag('code', node)
        result += self.escape(node.text)
        result += self.render_close_tag('code')
        return result

    def raw_inline(self, node: RawInline) -> str:
        result = ''
        if node.format == 'html':
            result += node.text
        return result

    def soft_break(self, node: SoftBreak) -> str:
        return '\n'

    def hard_break(self, node: HardBreak) -> str:
        return '<br>\n'

    def non_breaking_space(self, node: NonBreakingSpace) -> str:
        return '&nbsp;'

    def link_image(self, node: Link | Image) -> str:
        extra_attr = {}
        dest: str | None = node.destination
        if node.reference:
            ref = self.references.get(node.reference, None)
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
            return self.render_tag('img', node, extra_attr)
        else:
            return self.in_tags('a', node, 0, extra_attr)

    def url_email(self, node: Url | Email) -> str:
        result = ''
        extra_attr: Dict[str, str] = {}
        if node.tag == 'email':
            extra_attr['href'] = f'mailto:{node.text}'
        else:
            extra_attr['href'] = node.text

        result  += self.render_tag('a', node, extra_attr)
        result += self.escape(node.text)
        result += self.render_close_tag('a')
        return result

    def strong(self, node: Strong) -> str:
        return self.in_tags('strong', node, 0)

    def emph(self, node: Emph) -> str:
        return self.in_tags('em', node, 0)

    def span(self, node: Span) -> str:
        return self.in_tags('span', node, 0)

    def mark(self, node: Mark) -> str:
        return self.in_tags('mark', node, 0)

    def insert(self, node: Insert) -> str:
        return self.in_tags('ins', node, 0)

    def delete(self, node: Delete) -> str:
        return self.in_tags('del', node, 0)

    def superscript(self, node: Superscript) -> str:
        return self.in_tags('sup', node, 0)

    def subscript(self, node: Subscript) -> str:
        return self.in_tags('sub', node, 0)
        

def render_html(ast: Doc) -> str:
    renderer = HTMLRenderer()
    return renderer.render(ast)
    

                

                

