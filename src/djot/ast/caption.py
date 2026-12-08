from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterator, Sequence

from .base import (
    BlockNode,
    InlineNode,
    HasChildren
)

class CaptionKind(Enum):
    TABLE = auto()
    FIGURE = auto()

@dataclass(kw_only=True)
class Caption(BlockNode, HasChildren[InlineNode]):
    tag: str = 'caption'
    children: Sequence[InlineNode]
    kind: CaptionKind

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children
