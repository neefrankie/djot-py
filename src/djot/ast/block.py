from dataclasses import dataclass
from typing import Iterator

from djot.common import (
    BulletKind,
    Alignment,
)
from .base import (
    AstNode,
    Block,
    BlockLiteral,
    BlockContainer,
    Inline,
)
from .list import (
    ListItem,
    TaskListItem,
    DefinitionListItem,
)
from .enum import OLStyle, CaptionKind

@dataclass(kw_only=True)
class Para(BlockContainer[Inline]):
    tag: str = 'para'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Heading(BlockContainer[Inline]):
    level: int
    tag: str = 'heading'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class ThematicBreak(Block):
    tag: str = 'thematic_break'

@dataclass(kw_only=True)
class Section(BlockContainer[Block]):
    tag: str = 'section'


@dataclass(kw_only=True)
class Div(BlockContainer[Block]):
    tag: str = 'div'
    name: str | None = None


@dataclass(kw_only=True)
class Caption(BlockContainer[Inline]):
    # Captioin differs from djot.js implementation.
    # Djot.js don't classify it as block node.
    # To support figcaption, here we let it inherit from BlockNode.
    kind: CaptionKind
    tag: str = 'caption'

    def can_wrap_children(self) -> bool:
        return True
    
@dataclass(kw_only=True)
class Figure(BlockContainer[Block]):
    """
    Figure is a Div element tailored for figure.

    A figure could have anything inside it with a Caption
    at the end.

    If you put a Table and a Caption inside a Figure,
    Figure will take the Caption as it have higher precedence.

    ::: figure
    | a | b |
    | --- | --- |

    ^ Caption
    :::

    When a Caption follows a Table, it usually goes to Table.
    However, when they are inside a Figure, Figure will take the Caption.
    """
    caption: Caption | None = None
    tag: str = 'figure'

    def iter_children(self) -> Iterator[AstNode]:
        yield from self.children
        if self.caption:
            yield self.caption


@dataclass(kw_only=True)
class CodeBlock(BlockLiteral):
    lang: str | None
    tag: str = 'code_block'


@dataclass(kw_only=True)
class RawBlock(BlockLiteral):
    format: str
    tag: str = 'raw_block'


@dataclass(kw_only=True)
class BlockQuote(BlockContainer[Block]):
    tag: str = 'block_quote'


@dataclass(kw_only=True)
class OrderedList(BlockContainer[ListItem]):
    style: OLStyle
    loose: bool
    start: int = 1
    tag: str = 'ordered_list'
    

@dataclass(kw_only=True)
class BulletList(BlockContainer[ListItem]):
    tag: str = 'bullet_list'
    style: BulletKind
    loose: bool


    
@dataclass(kw_only=True)
class TaskList(BlockContainer[TaskListItem]):
    tag: str = 'task_list'
    loose: bool


@dataclass(kw_only=True)
class DefinitionList(BlockContainer[DefinitionListItem]):
    tag: str = 'definition_list'


@dataclass(kw_only=True)
class Cell(BlockContainer[Inline]):
    tag: str = 'cell'
    head: bool
    align: Alignment



@dataclass(kw_only=True)
class Row(BlockContainer[Cell]):
    tag: str = 'row'
    head: bool # true before a separator line.


@dataclass(kw_only=True)
class Table(BlockContainer[Row]):
    tag: str = 'table'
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
