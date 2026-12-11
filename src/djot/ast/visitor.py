from abc import ABC, abstractmethod
import copy
from dataclasses import replace
from typing import Optional, Sequence, TypeVar

from .base import (
    AstNode,
    HasChildren,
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
    Caption,
    CodeBlock,
    RawBlock,
    BlockQuote,
    OrderedList,
    BulletList,
    TaskList,
    DefinitionList,
    Table,
    Row,
    Cell,
)
from .list import (
    ListItem,
    TaskListItem,
    DefinitionListItem,
    Term,
    Definition,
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

C = TypeVar('C')
R = TypeVar('R')

class Visitor[C, R](ABC):
    def visit(self, node: AstNode, context: C) -> R:
        match node:
            case Doc():
                return self.doc(node, context)
            case Para():
                return self.para(node, context)
            case Heading():
                return self.heading(node, context)
            case ThematicBreak():
                return self.thematic_break(node, context)
            case Section():
                return self.section(node, context)
            case Div():
                return self.div(node, context)
            case Figure():
                return self.figure(node, context)
            case CodeBlock():
                return self.code_block(node, context)
            case RawBlock():
                return self.raw_block(node, context)
            case BlockQuote():
                return self.block_quote(node, context)
            case OrderedList():
                return self.ordered_list(node, context)
            case BulletList():
                return self.bullet_list(node, context)
            case TaskList():
                return self.task_list(node, context)
            case DefinitionList():
                return self.definition_list(node, context)
            case Table():
                return self.table(node, context)
            case Str():
                return self.str_(node, context)
            case SoftBreak():
                return self.soft_break(node, context)
            case HardBreak():
                return self.hard_break(node, context)
            case NonBreakingSpace():
                return self.non_breaking_space(node, context)
            case Symb():
                return self.symb(node, context)
            case Verbatim():
                return self.verbatim(node, context)
            case RawInline():
                return self.raw_inline(node, context)
            case InlineMath():
                return self.inline_math(node, context)
            case DisplayMath():
                return self.display_math(node, context)
            case Url():
                return self.url(node, context)
            case Email():
                return self.email(node, context)
            case FootnoteReference():
                return self.footnote_reference(node, context)
            case SmartPunctuation():
                return self.smart_punctuation(node, context)
            case Emph():
                return self.emph(node, context)
            case Strong():
                return self.strong(node, context)
            case Link():
                return self.link(node, context)
            case Image():
                return self.image(node, context)
            case Span():
                return self.span(node, context)
            case Mark():
                return self.mark(node, context)
            case Superscript():
                return self.superscript(node, context)
            case Subscript():
                return self.subscript(node, context)
            case Insert():
                return self.insert(node, context)
            case Delete():
                return self.delete(node, context)
            case DoubleQuoted():
                return self.double_quoted(node, context)
            case SingleQuoted():
                return self.single_quoted(node, context)
            case ListItem():
                return self.list_item(node, context)
            case TaskListItem():
                return self.task_list_item(node, context)
            case DefinitionListItem():
                return self.definition_list_item(node, context)
            case Term():
                return self.term(node, context)
            case Definition():
                return self.definition(node, context)
            case Row():
                return self.row(node, context)
            case Cell():
                return self.cell(node, context)
            case Caption():
                return self.caption(node, context)
            case Footnote():
                return self.footnote(node, context)
            case Reference():
                return self.reference(node, context)
            case _:
                return self.fallback(node, context)         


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
    def figure(self, node: Figure, context: C) -> R:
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

    @abstractmethod
    def fallback(self, node: AstNode, context: C) -> R:
        pass


class Transformer[C](Visitor[C, Optional[AstNode]], ABC):

    def transform_node(self, node: AstNode, context: C) -> AstNode | None:
        return self.visit(node, context)

    def transform_children(self, node: HasChildren, context: C) -> Sequence[AstNode]:
        nodes = [
            self.transform_node(child, context) 
            for child in node.iter_children()
        ]

        return [
            node
            for node in nodes
            if node is not None
        ]

    def transform(self, node: Doc, context: C) -> Doc:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def visit(self, node: AstNode, context: C) -> AstNode | None:
        match node:
            case Doc():
                return self.doc(node, context)
            case Para():
                return self.para(node, context)
            case Heading():
                return self.heading(node, context)
            case ThematicBreak():
                return self.thematic_break(node, context)
            case Section():
                return self.section(node, context)
            case Div():
                return self.div(node, context)
            case Figure():
                return self.figure(node, context)
            case CodeBlock():
                return self.code_block(node, context)
            case RawBlock():
                return self.raw_block(node, context)
            case BlockQuote():
                return self.block_quote(node, context)
            case OrderedList():
                return self.ordered_list(node, context)
            case BulletList():
                return self.bullet_list(node, context)
            case TaskList():
                return self.task_list(node, context)
            case DefinitionList():
                return self.definition_list(node, context)
            case Table():
                return self.table(node, context)
            case Str():
                return self.str_(node, context)
            case SoftBreak():
                return self.soft_break(node, context)
            case HardBreak():
                return self.hard_break(node, context)
            case NonBreakingSpace():
                return self.non_breaking_space(node, context)
            case Symb():
                return self.symb(node, context)
            case Verbatim():
                return self.verbatim(node, context)
            case RawInline():
                return self.raw_inline(node, context)
            case InlineMath():
                return self.inline_math(node, context)
            case DisplayMath():
                return self.display_math(node, context)
            case Url():
                return self.url(node, context)
            case Email():
                return self.email(node, context)
            case FootnoteReference():
                return self.footnote_reference(node, context)
            case SmartPunctuation():
                return self.smart_punctuation(node, context)
            case Emph():
                return self.emph(node, context)
            case Strong():
                return self.strong(node, context)
            case Link():
                return self.link(node, context)
            case Image():
                return self.image(node, context)
            case Span():
                return self.span(node, context)
            case Mark():
                return self.mark(node, context)
            case Superscript():
                return self.superscript(node, context)
            case Subscript():
                return self.subscript(node, context)
            case Insert():
                return self.insert(node, context)
            case Delete():
                return self.delete(node, context)
            case DoubleQuoted():
                return self.double_quoted(node, context)
            case SingleQuoted():
                return self.single_quoted(node, context)
            case ListItem():
                return self.list_item(node, context)
            case TaskListItem():
                return self.task_list_item(node, context)
            case DefinitionListItem():
                return self.definition_list_item(node, context)
            case Term():
                return self.term(node, context)
            case Definition():
                return self.definition(node, context)
            case Row():
                return self.row(node, context)
            case Cell():
                return self.cell(node, context)
            case Caption():
                return self.caption(node, context)
            case Footnote():
                return self.footnote(node, context)
            case Reference():
                return self.reference(node, context)
            case _:
                return self.fallback(node, context)         


    def doc(self, node: Doc, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def para(self, node: Para, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def heading(self, node: Heading, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def thematic_break(self, node: ThematicBreak, context: C) -> AstNode | None:
        return copy.copy(node)

    @abstractmethod
    def section(self, node: Section, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def div(self, node: Div, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def figure(self, node: Figure, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)
    
    @abstractmethod
    def code_block(self, node: CodeBlock, context: C) -> AstNode | None:
        pass

    @abstractmethod
    def raw_block(self, node: RawBlock, context: C) -> AstNode | None:
        pass

    @abstractmethod
    def block_quote(self, node: BlockQuote, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def ordered_list(self, node: OrderedList, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def bullet_list(self, node: BulletList, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def task_list(self, node: TaskList, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def definition_list(self, node: DefinitionList, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    @abstractmethod
    def table(self, node: Table, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def str_(self, node: Str, context: C) -> AstNode | None:
        return copy.copy(node)

    def soft_break(self, node: SoftBreak, context: C) -> AstNode | None:
        return copy.copy(node)

    def hard_break(self, node: HardBreak, context: C) -> AstNode | None:
        return copy.copy(node)

    def non_breaking_space(self, node: NonBreakingSpace, context: C) -> AstNode | None:
        return copy.copy(node)

    def symb(self, node: Symb, context: C) -> AstNode | None:
        return copy.copy(node)

    def verbatim(self, node: Verbatim, context: C) -> AstNode | None:
        return copy.copy(node)

    def raw_inline(self, node: RawInline, context: C) -> AstNode | None:
        return copy.copy(node)

    def inline_math(self, node: InlineMath, context: C) -> AstNode | None:
        return copy.copy(node)

    def display_math(self, node: DisplayMath, context: C) -> AstNode | None:
        return copy.copy(node)

    def url(self, node: Url, context: C) -> AstNode | None:
        return copy.copy(node)

    def email(self, node: Email, context: C) -> AstNode | None:
        return copy.copy(node)

    def footnote_reference(self, node: FootnoteReference, context: C) -> AstNode | None:
        return copy.copy(node)

    def smart_punctuation(self, node: SmartPunctuation, context: C) -> AstNode | None:
        return copy.copy(node)

    def emph(self, node: Emph, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def strong(self, node: Strong, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def link(self, node: Link, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def image(self, node: Image, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def span(self, node: Span, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def mark(self, node: Mark, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def superscript(self, node: Superscript, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def subscript(self, node: Subscript, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def insert(self, node: Insert, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def delete(self, node: Delete, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def double_quoted(self, node: DoubleQuoted, context: C) -> AstNode | None:
        return copy.copy(node)

    def single_quoted(self, node: SingleQuoted, context: C) -> AstNode | None:
        return copy.copy(node)

    def list_item(self, node: ListItem, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def task_list_item(self, node: TaskListItem, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def definition_list_item(self, node: DefinitionListItem, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def term(self, node: Term, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def definition(self, node: Definition, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    
    def row(self, node: Row, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def cell(self, node: Cell, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)
    
    def caption(self, node: Caption, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def footnote(self, node: Footnote, context: C) -> AstNode | None:
        children = self.transform_children(node, context)
        return replace(node, children=children)

    def reference(self, node: Reference, context: C) -> AstNode | None:
        return copy.copy(node)

    def fallback(self, node: AstNode, context: C) -> AstNode | None:
        return copy.copy(node)