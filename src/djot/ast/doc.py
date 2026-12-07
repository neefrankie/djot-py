from dataclasses import dataclass, field
from typing import Dict

from .base import (
    AstNode,
    HasChildren,
    BlockNode,
)


# Block elements that does not take part in AST.
@dataclass(kw_only=True)
class Footnote(HasChildren[BlockNode]):
    label: str

    @property
    def tag(self) -> str:
        return 'footnote'

@dataclass(kw_only=True)
class Reference(AstNode):
    """
    Handles a reference link definition
    [foo bar]: http://example.com
    """
    label: str
    destination: str

    @property
    def tag(self) -> str:
        return 'reference'
    
@dataclass(kw_only=True)
class Doc(HasChildren[BlockNode]):
    references: Dict[str, Reference] = field(default_factory=dict)
    auto_references: Dict[str, Reference] = field(default_factory=dict)
    footnotes: Dict[str, Footnote] = field(default_factory=dict)

    @property
    def tag(self) -> str:
        return 'doc'