from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Iterator, Protocol, Sequence, runtime_checkable

from djot.common import Pos

type Attributes = Dict[str, str]


@dataclass(kw_only=True)
class AstNode(ABC):
    tag: str
    attributes: Attributes | None = None
    auto_attributes: Attributes | None = None
    pos: Pos | None = None


class HasChildren(ABC):

    @abstractmethod
    def iter_children(self) -> Iterator[AstNode]:
        pass

    @abstractmethod
    def first_child(self) -> AstNode | None:
        pass

    @abstractmethod
    def last_child(self) -> AstNode | None:
        pass

    def can_wrap_children(self) -> bool:
        # Play the same role as
        # if (children[0] && !isBlock(children[0]))
        # in djot.js implementation.
        return False



    
# Inline base nodes
@dataclass(kw_only=True)
class Inline(AstNode, ABC):
    pass

@dataclass(kw_only=True)
class InlineLiteral(Inline, ABC):
    text: str

@dataclass(kw_only=True)
class InlineContainer(Inline, HasChildren, ABC):
    children: Sequence[Inline] = field(default_factory=list)

    def iter_children(self) -> Iterator[AstNode]:
        yield from self.children

    def first_child(self) -> AstNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> AstNode | None:
        return self.children[-1] if self.children else None

#  Block base nodes
@dataclass(kw_only=True)
class Block(AstNode, ABC):
    pass

@dataclass(kw_only=True)
class BlockLiteral(Block, ABC):
    text: str

@dataclass(kw_only=True)
class BlockContainer[T: AstNode](Block, HasChildren, ABC):
    children: Sequence[T] = field(default_factory=list)

    def iter_children(self) -> Iterator[AstNode]:
        yield from self.children

    def first_child(self) -> AstNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> AstNode | None:
        return self.children[-1] if self.children else None

@runtime_checkable
class HasText(Protocol):
    text: str



