from dataclasses import dataclass
from enum import Enum, auto

from .base import BlockContainer, InlineNode

class CaptionKind(Enum):
    TABLE = auto()
    FIGURE = auto()

@dataclass(kw_only=True)
class Caption(BlockContainer[InlineNode]):
    kind: CaptionKind

    @property
    def tag(self) -> str:
        return 'caption'