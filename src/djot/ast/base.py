from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Iterator, Protocol, runtime_checkable

from djot.common import Pos

type Attributes = Dict[str, str]


@dataclass(kw_only=True)
class AstNode(ABC):
    tag: str
    attributes: Attributes | None = None
    auto_attributes: Attributes | None = None
    pos: Pos | None = None


class HasChildren[T: AstNode](ABC):

    @abstractmethod
    def iter_children(self) -> Iterator[T]:
        pass

    @abstractmethod
    def first_child(self) -> T | None:
        pass

    @abstractmethod
    def last_child(self) -> T | None:
        pass

    def can_wrap_children(self) -> bool:
        # Play the same role as
        # if (children[0] && !isBlock(children[0]))
        # in djot.js implementation.
        return False

@runtime_checkable
class HasText(Protocol):
    text: str

@dataclass(kw_only=True)
class InlineNode(AstNode, ABC):
    pass


@dataclass(kw_only=True)
class BlockNode(AstNode, ABC):
    pass


