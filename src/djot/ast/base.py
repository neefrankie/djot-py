from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Sequence

from djot.common import Pos

type Attributes = Dict[str, str]


@dataclass(kw_only=True)
class AstNode(ABC):
    attributes: Attributes | None = None
    auto_attributes: Attributes | None = None
    pos: Pos | None = None

    @property
    @abstractmethod
    def tag(self) -> str:
        pass

@dataclass(kw_only=True)
class HasChildren[T: AstNode](AstNode, ABC):
    children: Sequence[T] = field(default_factory=list)

@dataclass(kw_only=True)
class HasText(AstNode, ABC):
    text: str

@dataclass(kw_only=True)
class InlineAtom(AstNode, ABC):
    pass

@dataclass(kw_only=True)
class InlineContainer[T: AstNode](HasChildren[T], ABC):
    pass

@dataclass(kw_only=True)
class InlineLeaf(HasText, ABC):
    pass

InlineNode = (
    InlineContainer
    | InlineLeaf
    | InlineAtom
)

@dataclass(kw_only=True)
class BlockAtom(AstNode, ABC):
    pass

@dataclass(kw_only=True)
class BlockContainer[T: AstNode](HasChildren[T], ABC):
    pass

@dataclass(kw_only=True)
class BlockLeaf(HasText, ABC):
    pass

BlockNode = (
    BlockContainer
    | BlockLeaf
    | BlockAtom
)