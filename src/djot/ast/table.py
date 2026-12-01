from dataclasses import dataclass

from djot.common import Alignment

from .base import (
    AstNode,
    InlineNode,
    InlineContainer,
    BlockContainer,
)

@dataclass(kw_only=True)
class Cell(InlineContainer[InlineNode]):
    head: bool
    align: Alignment

    @property
    def tag(self) -> str:
        return 'cell'


@dataclass(kw_only=True)
class Row(BlockContainer[Cell]):
    head: bool # true before a separator line.

    @property
    def tag(self) -> str:
        return 'row'

