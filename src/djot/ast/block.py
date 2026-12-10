from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Iterator, Sequence

from djot.common.list_style import (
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
    OLStyle,
)
from .table import (
    Row,
)

@dataclass(kw_only=True)
class Para(BlockNode, HasChildren[InlineNode]):
    tag: str = 'para'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Heading(BlockNode, HasChildren[InlineNode]):
    tag: str = 'heading'
    children: Sequence[InlineNode] = field(default_factory=list)
    level: int

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class ThematicBreak(BlockNode):
    tag: str = 'thematic_break'

@dataclass(kw_only=True)
class Section(BlockNode, HasChildren[BlockNode]):
    tag: str = 'section'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None

@dataclass(kw_only=True)
class Div(BlockNode, HasChildren[BlockNode]):
    tag: str = 'div'
    name: str | None = None
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None

class CaptionKind(Enum):
    TABLE = auto()
    FIGURE = auto()

@dataclass(kw_only=True)
class Caption(BlockNode, HasChildren[InlineNode]):
    # Captioin differs from djot.js implementation.
    # Djot.js don't classify it as block node.
    # To support figcaption, here we let it inherit from BlockNode.
    tag: str = 'caption'
    children: Sequence[InlineNode]
    kind: CaptionKind

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True
    
@dataclass(kw_only=True)
class Figure(BlockNode, HasChildren[BlockNode]):
    tag: str = 'figure'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None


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

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None


@dataclass(kw_only=True)
class OrderedList(BlockNode, HasChildren[ListItem]):
    tag: str = 'ordered_list'
    children: Sequence[ListItem] = field(default_factory=list)
    style: OLStyle
    loose: bool
    start: int = 1
    

    def iter_children(self) -> Iterator[ListItem]:
        yield from self.children

    def first_child(self) -> ListItem | None:
        return self.children[0] if self.children else None

    def last_child(self) -> ListItem | None:
        return self.children[-1] if self.children else None
    

@dataclass(kw_only=True)
class BulletList(BlockNode, HasChildren[ListItem]):
    tag: str = 'bullet_list'
    children: Sequence[ListItem] = field(default_factory=list)
    style: BulletKind
    loose: bool

    def iter_children(self) -> Iterator[ListItem]:
        yield from self.children

    def first_child(self) -> ListItem | None:
        return self.children[0] if self.children else None

    def last_child(self) -> ListItem | None:
        return self.children[-1] if self.children else None


    
@dataclass(kw_only=True)
class TaskList(BlockNode, HasChildren[TaskListItem]):
    tag: str = 'task_list'
    children: Sequence[TaskListItem] = field(default_factory=list)
    loose: bool

    def iter_children(self) -> Iterator[TaskListItem]:
        yield from self.children

    def first_child(self) -> TaskListItem | None:
        return self.children[0] if self.children else None

    def last_child(self) -> TaskListItem | None:
        return self.children[-1] if self.children else None


@dataclass(kw_only=True)
class DefinitionList(BlockNode, HasChildren[DefinitionListItem]):
    tag: str = 'definition_list'
    children: Sequence[DefinitionListItem] = field(default_factory=list)

    def iter_children(self) -> Iterator[DefinitionListItem]:
        yield from self.children

    def first_child(self) -> DefinitionListItem | None:
        return self.children[0] if self.children else None

    def last_child(self) -> DefinitionListItem | None:
        return self.children[-1] if self.children else None


@dataclass(kw_only=True)
class Table(BlockNode, HasChildren[AstNode]):
    tag: str = 'table'
    children: Sequence[Row] = field(default_factory=list)
    caption: Caption | None = None

    def iter_children(self) -> Iterator[AstNode]:
        if self.caption:
            yield self.caption
        yield from self.children

    def first_child(self) -> AstNode | None:
        if self.caption:
            return self.caption
        
        return self.children[0] if self.children else None

    def last_child(self) -> AstNode | None:
        if self.children:
            return self.children[-1]

        if self.caption:
            return self.caption
        
        return None
