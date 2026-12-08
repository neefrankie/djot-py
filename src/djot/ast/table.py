from dataclasses import dataclass, field
from typing import Iterator, Sequence

from djot.common import Alignment

from .base import (
    AstNode,
    HasChildren,
    InlineNode,
    BlockNode,
)

@dataclass(kw_only=True)
class Cell(InlineNode, HasChildren[InlineNode]):
    tag: str = 'cell'
    children: Sequence[InlineNode] = field(default_factory=list)
    head: bool
    align: Alignment

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children


@dataclass(kw_only=True)
class Row(BlockNode, HasChildren[Cell]):
    tag: str = 'row'
    children: Sequence[Cell] = field(default_factory=list)
    head: bool # true before a separator line.

    def iter_children(self) -> Iterator[Cell]:
        yield from self.children


