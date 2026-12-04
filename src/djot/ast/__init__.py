from abc import ABC, abstractmethod
from typing import TypeVar

from .base import (
    AstNode,
    HasChildren,
    HasText,
    Attributes,
    InlineNode,
    InlineContainer,
    InlineLeaf,
    BlockNode,
    BlockAtom,
    BlockContainer,
    BlockLeaf,
)
from .doc import (
    Doc,
    Footnote,
    Reference,
)
from .block import (
    Para,
    Heading,
    ThematicBreak,
    Section,
    Div,
    Figure,
    CodeBlock,
    RawBlock,
    BlockQuote,
    OrderedList,
    BulletList,
    TaskList,
    DefinitionList,
    Table,
)
from .list import (
    ListItem,
    TaskListItem,
    DefinitionListItem,
    Term,
    Definition,
    CheckboxStatus,
)
from .table import (
    Row,
    Cell,
)
from .caption import (
    Caption,
    CaptionKind
)
from .inline import (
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
)
from .walk import (
    walk,
    iter_string_content,
    get_string_content,
)


C = TypeVar('C')
R = TypeVar('R')

class Visitor[C, R](ABC):
    def visit(self, node: AstNode, context: C):
        match node:
            case Doc():
                self.doc(node, context)
            case Para():
                self.para(node, context)
            case Heading():
                self.heading(node, context)
            case ThematicBreak():
                self.thematic_break(node, context)
            case Section():
                self.section(node, context)
            case Div():
                self.div(node, context)
            case Figure():
                self.figure(node, context)
            case CodeBlock():
                self.code_block(node, context)
            case RawBlock():
                self.raw_block(node, context)
            case BlockQuote():
                self.block_quote(node, context)
            case OrderedList():
                self.ordered_list(node, context)
            case BulletList():
                self.bullet_list(node, context)
            case TaskList():
                self.task_list(node, context)
            case DefinitionList():
                self.definition_list(node, context)
            case Table():
                self.table(node, context)
            case Str():
                self.str_(node, context)
            case SoftBreak():
                self.soft_break(node, context)
            case HardBreak():
                self.hard_break(node, context)
            case NonBreakingSpace():
                self.non_breaking_space(node, context)
            case Symb():
                self.symb(node, context)
            case Verbatim():
                self.verbatim(node, context)
            case RawInline():
                self.raw_inline(node, context)
            case InlineMath():
                self.inline_math(node, context)
            case DisplayMath():
                self.display_math(node, context)
            case Url():
                self.url(node, context)
            case Email():
                self.email(node, context)
            case FootnoteReference():
                self.footnote_reference(node, context)
            case SmartPunctuation():
                self.smart_punctuation(node, context)
            case Emph():
                self.emph(node, context)
            case Strong():
                self.strong(node, context)
            case Link():
                self.link(node, context)
            case Image():
                self.image(node, context)
            case Span():
                self.span(node, context)
            case Superscript():
                self.superscript(node, context)
            case Subscript():
                self.subscript(node, context)
            case Insert():
                self.insert(node, context)
            case Delete():
                self.delete(node, context)
            case DoubleQuoted():
                self.double_quoted(node, context)
            case SingleQuoted():
                self.single_quoted(node, context)
            case ListItem():
                self.list_item(node, context)
            case TaskListItem():
                self.task_list_item(node, context)
            case DefinitionListItem():
                self.definition_list_item(node, context)
            case Term():
                self.term(node, context)
            case Definition():
                self.definition(node, context)
            case Row():
                self.row(node, context)
            case Cell():
                self.cell(node, context)
            case Caption():
                self.caption(node, context)
            case Footnote():
                self.footnote(node, context)
            case Reference():
                self.reference(node, context)                


    @abstractmethod
    def doc(self, node: Doc, context: C) -> R:
        pass

    @abstractmethod
    def para(self, node: Para, context: C) -> R:
        pass

    @abstractmethod
    def heading(self, node: Heading, context: C) -> R:
        pass

    @abstractmethod
    def thematic_break(self, node: ThematicBreak, context: C) -> R:
        pass

    @abstractmethod
    def section(self, node: Section, context: C) -> R:
        pass

    @abstractmethod
    def div(self, node: Div, context: C) -> R:
        pass

    @abstractmethod
    def figure(seld, node: Figure, context: C) -> R:
        pass
    
    @abstractmethod
    def code_block(self, node: CodeBlock, context: C) -> R:
        pass

    @abstractmethod
    def raw_block(self, node: RawBlock, context: C) -> R:
        pass

    @abstractmethod
    def block_quote(self, node: BlockQuote, context: C) -> R:
        pass

    @abstractmethod
    def ordered_list(self, node: OrderedList, context: C) -> R:
        pass

    @abstractmethod
    def bullet_list(self, node: BulletList, context: C) -> R:
        pass

    @abstractmethod
    def task_list(self, node: TaskList, context: C) -> R:
        pass

    @abstractmethod
    def definition_list(self, node: DefinitionList, context: C) -> R:
        pass

    @abstractmethod
    def table(self, node: Table, context: C) -> R:
        pass

    @abstractmethod
    def str_(self, node: Str, context: C) -> R:
        pass

    @abstractmethod
    def soft_break(self, node: SoftBreak, context: C) -> R:
        pass

    @abstractmethod
    def hard_break(self, node: HardBreak, context: C) -> R:
        pass

    @abstractmethod
    def non_breaking_space(self, node: NonBreakingSpace, context: C) -> R:
        pass

    @abstractmethod
    def symb(self, node: Symb, context: C) -> R:
        pass

    @abstractmethod
    def verbatim(self, node: Verbatim, context: C) -> R:
        pass

    @abstractmethod
    def raw_inline(self, node: RawInline, context: C) -> R:
        pass

    @abstractmethod
    def inline_math(self, node: InlineMath, context: C) -> R:
        pass

    @abstractmethod
    def display_math(self, node: DisplayMath, context: C) -> R:
        pass

    @abstractmethod
    def url(self, node: Url, context: C) -> R:
        pass

    @abstractmethod
    def email(self, node: Email, context: C) -> R:
        pass

    @abstractmethod
    def footnote_reference(self, node: FootnoteReference, context: C) -> R:
        pass

    @abstractmethod
    def smart_punctuation(self, node: SmartPunctuation, context: C) -> R:
        pass

    @abstractmethod
    def emph(self, node: Emph, context: C) -> R:
        pass

    @abstractmethod
    def strong(self, node: Strong, context: C) -> R:
        pass

    @abstractmethod
    def link(self, node: Link, context: C) -> R:
        pass

    @abstractmethod
    def image(self, node: Image, context: C) -> R:
        pass

    @abstractmethod
    def span(self, node: Span, context: C) -> R:
        pass

    @abstractmethod
    def mark(self, node: Mark, context: C) -> R:
        pass

    @abstractmethod
    def superscript(self, node: Superscript, context: C) -> R:
        pass

    @abstractmethod
    def subscript(self, node: Subscript, context: C) -> R:
        pass

    @abstractmethod
    def insert(self, node: Insert, context: C) -> R:
        pass

    @abstractmethod
    def delete(self, node: Delete, context: C) -> R:
        pass

    @abstractmethod
    def double_quoted(self, node: DoubleQuoted, context: C) -> R:
        pass

    @abstractmethod
    def single_quoted(self, node: SingleQuoted, context: C) -> R:
        pass

    @abstractmethod
    def list_item(self, node: ListItem, context: C) -> R:
        pass

    @abstractmethod
    def task_list_item(self, node: TaskListItem, context: C) -> R:
        pass

    @abstractmethod
    def definition_list_item(self, node: DefinitionListItem, context: C) -> R:
        pass

    @abstractmethod
    def term(self, node: Term, context: C) -> R:
        pass

    @abstractmethod
    def definition(self, node: Definition, context: C) -> R:
        pass

    @abstractmethod
    def row(self, node: Row, context: C) -> R:
        pass

    @abstractmethod
    def cell(self, node: Cell, context: C) -> R:
        pass
    
    @abstractmethod
    def caption(self, node: Caption, context: C) -> R:
        pass

    @abstractmethod
    def footnote(self, node: Footnote, context: C) -> R:
        pass

    @abstractmethod
    def reference(self, node: Reference, context: C) -> R:
        pass

def is_block(node: AstNode):
    match node:
        case (
            Para()
            | Heading()
            | BlockQuote()
            | ThematicBreak()
            | Section()
            | Div()
            | Figure()
            | CodeBlock()
            | RawBlock()
            | BulletList()
            | OrderedList()
            | TaskList()
            | DefinitionList()
            | Table()
            | Reference()
            | Footnote()
        ):
            return True
        
        case _:
            return False

def is_inline(node: AstNode) -> bool:
    match node:
        case (
            Str()
            | SoftBreak()
            | HardBreak()
            | NonBreakingSpace()
            | Symb()
            | Verbatim()
            | RawInline()
            | InlineMath()
            | DisplayMath()
            | Url()
            | Email()
            | FootnoteReference()
            | SmartPunctuation()
            | Emph()
            | Strong()
            | Link()
            | Image()
            | Span()
            | Mark()
            | Superscript()
            | Subscript()
            | Insert()
            | Delete()
            | DoubleQuoted()
            | SingleQuoted()
        ):
            return True
        
        case _:
            return False
        