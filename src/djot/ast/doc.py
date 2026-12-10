from dataclasses import dataclass, field
from typing import Dict, Iterator, Sequence

from .base import (
    AstNode,
    HasChildren,
    BlockNode,
)


# Block elements that does not take part in AST.
@dataclass(kw_only=True)
class Footnote(AstNode, HasChildren[BlockNode]):
    tag: str = 'footnote'
    children: Sequence[BlockNode] = field(default_factory=list)
    label: str

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None


@dataclass(kw_only=True)
class Reference(AstNode):
    """
    Handles a reference link definition
    [foo bar]: http://example.com
    """
    tag: str = 'reference'
    label: str
    destination: str

    
@dataclass(kw_only=True)
class Doc(AstNode, HasChildren[BlockNode]):
    tag: str = 'doc'
    children: Sequence[BlockNode] = field(default_factory=list)
    references: Dict[str, Reference] = field(default_factory=dict)
    auto_references: Dict[str, Reference] = field(default_factory=dict)
    footnotes: Dict[str, Footnote] = field(default_factory=dict)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None

