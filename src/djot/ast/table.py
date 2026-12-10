from dataclasses import dataclass, field
from typing import Iterator, Sequence

from djot.common import Alignment

from .base import (
    AstNode,
    HasChildren,
    InlineNode,
)

@dataclass(kw_only=True)
class Cell(AstNode, HasChildren[InlineNode]):
    tag: str = 'cell'
    children: Sequence[InlineNode] = field(default_factory=list)
    head: bool
    align: Alignment

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None



@dataclass(kw_only=True)
class Row(AstNode, HasChildren[Cell]):
    tag: str = 'row'
    children: Sequence[Cell] = field(default_factory=list)
    head: bool # true before a separator line.

    def iter_children(self) -> Iterator[Cell]:
        yield from self.children

    def first_child(self) -> Cell | None:
        return self.children[0] if self.children else None

    def last_child(self) -> Cell | None:
        return self.children[-1] if self.children else None



