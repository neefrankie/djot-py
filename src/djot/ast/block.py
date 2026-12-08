from dataclasses import dataclass, field
from typing import Iterator, Sequence

from djot.common.list_style import (
    OrderedListStyle,
    BulletKind,
)
from .base import (
    AstNode,
    HasChildren,
    InlineNode,
    BlockNode,
)
from .list import (
    ListItem,
    TaskListItem,
    DefinitionListItem,
)
from .table import (
    Row,
)
from .caption import (
    Caption
)

@dataclass(kw_only=True)
class Para(BlockNode, HasChildren[InlineNode]):
    tag: str = 'para'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

@dataclass(kw_only=True)
class Heading(BlockNode, HasChildren[InlineNode]):
    tag: str = 'heading'
    children: Sequence[InlineNode] = field(default_factory=list)
    level: int

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

@dataclass(kw_only=True)
class ThematicBreak(BlockNode):
    tag: str = 'thematic_break'

@dataclass(kw_only=True)
class Section(BlockNode, HasChildren[BlockNode]):
    tag: str = 'section'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

@dataclass(kw_only=True)
class Div(BlockNode, HasChildren[BlockNode]):
    tag: str = 'div'
    name: str | None = None
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children
    
@dataclass(kw_only=True)
class Figure(BlockNode, HasChildren[BlockNode]):
    tag: str = 'figure'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

@dataclass(kw_only=True)
class CodeBlock(BlockNode):
    tag: str = 'code_block'
    text: str
    lang: str | None


@dataclass(kw_only=True)
class RawBlock(BlockNode):
    tag: str = 'raw_block'
    text: str
    format: str


@dataclass(kw_only=True)
class BlockQuote(BlockNode, HasChildren[BlockNode]):
    tag: str = 'block_quote'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

@dataclass(kw_only=True)
class OrderedList(BlockNode, HasChildren[ListItem]):
    tag: str = 'ordered_list'
    children: Sequence[ListItem] = field(default_factory=list)
    style: OrderedListStyle
    loose: bool
    start: int = 1
    

    def iter_children(self) -> Iterator[ListItem]:
        yield from self.children
    

@dataclass(kw_only=True)
class BulletList(BlockNode, HasChildren[ListItem]):
    tag: str = 'bullet_list'
    children: Sequence[ListItem] = field(default_factory=list)
    style: BulletKind
    loose: bool

    def iter_children(self) -> Iterator[ListItem]:
        yield from self.children

    
@dataclass(kw_only=True)
class TaskList(BlockNode, HasChildren[TaskListItem]):
    tag: str = 'task_list'
    children: Sequence[TaskListItem] = field(default_factory=list)
    loose: bool

    def iter_children(self) -> Iterator[TaskListItem]:
        yield from self.children


@dataclass(kw_only=True)
class DefinitionList(BlockNode, HasChildren[DefinitionListItem]):
    tag: str = 'definition_list'
    children: Sequence[DefinitionListItem] = field(default_factory=list)

    def iter_children(self) -> Iterator[DefinitionListItem]:
        yield from self.children

@dataclass(kw_only=True)
class Table(BlockNode, HasChildren[AstNode]):
    tag: str = 'table'
    children: Sequence[Row] = field(default_factory=list)
    caption: Caption | None = None

    def iter_children(self) -> Iterator[AstNode]:
        if self.caption:
            yield self.caption
        yield from self.children