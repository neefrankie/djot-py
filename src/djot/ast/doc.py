from dataclasses import dataclass, field
from typing import Dict

from .base import (
    AstNode,
    BlockContainer,
    Block
)


# Block elements that does not take part in AST.
@dataclass(kw_only=True)
class Footnote(BlockContainer[Block]):
    tag: str = 'footnote'
    label: str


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
class Doc(BlockContainer[Block]):
    tag: str = 'doc'
    references: Dict[str, Reference] = field(default_factory=dict)
    auto_references: Dict[str, Reference] = field(default_factory=dict)
    footnotes: Dict[str, Footnote] = field(default_factory=dict)


