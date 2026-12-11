from dataclasses import dataclass
from typing import Iterator


from .base import (
    AstNode,
    HasChildren,
    BlockContainer,
    Block,
    Inline,
)

from .enum import (
    CheckboxStatus,
)



@dataclass(kw_only=True)
class ListItem(BlockContainer[Block]):
    tag: str = 'list_item'



@dataclass(kw_only=True)
class TaskListItem(BlockContainer[Block]):
    tag: str = 'task_list_item'
    checkbox: CheckboxStatus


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
class Term(BlockContainer[Inline]):
    tag: str = 'term'

@dataclass(kw_only=True)
class Definition(BlockContainer[Block]):
    tag: str = 'definition'

@dataclass(kw_only=True)
class DefinitionListItem(Block, HasChildren):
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

    

    
