from dataclasses import dataclass, field
from enum import Enum
from typing import Iterator, NamedTuple, Sequence

from djot.common import (
    OrdinalKind,
    OrderedListDelimiter,
)

from .base import (
    AstNode,
    HasChildren,
    InlineNode,
    BlockNode,
)

class CheckboxStatus(Enum):
    CHECKED = 0
    UNCHECKED = 1


class OLStyle(NamedTuple):
    ordinal: OrdinalKind
    delimiter: OrderedListDelimiter

@dataclass(kw_only=True)
class ListItem(AstNode, HasChildren[BlockNode]):
    tag: str = 'list_item'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None



@dataclass(kw_only=True)
class TaskListItem(AstNode, HasChildren[BlockNode]):
    tag: str = 'task_list_item'
    children: Sequence[BlockNode] = field(default_factory=list)
    checkbox: CheckboxStatus

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None


"""
In a definition list item, the first line or lines after the `:` marker
is parsed as inline content and taken to be the _term_ defined. Any
further blocks included in the item are assumed to be the _definition_.

```
: orange

  A citrus fruit.
```
"""

@dataclass(kw_only=True)
class Term(AstNode, HasChildren[InlineNode]):
    tag: str = 'term'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

@dataclass(kw_only=True)
class Definition(AstNode, HasChildren[BlockNode]):
    tag: str = 'definition'
    children: Sequence[BlockNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[BlockNode]:
        yield from self.children

    def first_child(self) -> BlockNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> BlockNode | None:
        return self.children[-1] if self.children else None

@dataclass(kw_only=True)
class DefinitionListItem(AstNode, HasChildren[AstNode]):
    tag: str = 'definition_list_item'
    term: Term
    definition: Definition

    def iter_children(self) -> Iterator[AstNode]:
        yield self.term
        yield self.definition

    def first_child(self) -> AstNode | None:
        return self.term

    def last_child(self) -> AstNode | None:
        return self.definition

    

    
