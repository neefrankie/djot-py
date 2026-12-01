from dataclasses import dataclass, field

from djot.common.list_style import (
    OrderedListStyle,
    BulletKind,
)
from .base import (
    HasChildren,
    BlockContainer,
    BlockLeaf,
    BlockAtom,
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
class Para(BlockContainer[InlineNode]):

    @property
    def tag(self) -> str:
        return 'para'

@dataclass(kw_only=True)
class Heading(BlockContainer[InlineNode]):
    level: int

    @property
    def tag(self) -> str:
        return 'heading'

@dataclass(kw_only=True)
class ThematicBreak(BlockAtom):
    @property
    def tag(self) -> str:
        return 'thematic_break'

@dataclass(kw_only=True)
class Section(BlockContainer[BlockNode]):

    @property
    def tag(self) -> str:
        return 'section'

@dataclass(kw_only=True)
class Div(BlockContainer[BlockNode]):
    name: str | None = None

    @property
    def tag(self) -> str:
        return 'div'

@dataclass(kw_only=True)
class FigCaption(HasChildren[InlineNode]):

    @property
    def tag(self) -> str:
        return 'caption'
    
@dataclass(kw_only=True)
class Figure(BlockContainer[BlockNode]):

    @property
    def tag(self) -> str:
        return 'figure'

@dataclass(kw_only=True)
class CodeBlock(BlockLeaf):
    lang: str | None

    @property
    def tag(self) -> str:
        return 'code_block'

@dataclass(kw_only=True)
class RawBlock(BlockLeaf):
    format: str

    @property
    def tag(self) -> str:
        return 'raw_block'

@dataclass(kw_only=True)
class BlockQuote(BlockContainer[BlockNode]):

    @property
    def tag(self) -> str:
        return 'block_quote'

@dataclass(kw_only=True)
class OrderedList(BlockContainer[ListItem]):
    style: OrderedListStyle
    start: int
    loose: bool
    
    @property
    def tag(self) -> str:
        return 'ordered_list'

@dataclass(kw_only=True)
class BulletList(BlockContainer[ListItem]):
    style: BulletKind
    loose: bool

    @property
    def tag(self) -> str:
        return 'bullet_list'
    
@dataclass(kw_only=True)
class TaskList(BlockContainer[TaskListItem]):
    loose: bool

    @property
    def tag(self) -> str:
        return 'task_list'

@dataclass(kw_only=True)
class DefinitionList(BlockContainer[DefinitionListItem]):

    @property
    def tag(self) -> str:
        return 'definition_list'

@dataclass(kw_only=True)
class Table(BlockContainer[Caption | Row]):
    caption: Caption | None = None

    @property
    def tag(self) -> str:
        return 'table'