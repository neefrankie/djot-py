from typing import Iterator

from .base import (
    AstNode,
)
from .block import (
    Table,
)

def iter_children(node: AstNode) -> Iterator[AstNode]:
    children = getattr(node, 'children', None)
    if not isinstance(children, list):
        return

    for child in children:
        if isinstance(child, AstNode):
            yield child

def walk(node: AstNode) -> Iterator[AstNode]:
    yield node

    match node:
        case Table(caption=caption):
            if caption:
                yield caption

            for child in iter_children(node):
                yield from walk(child)

        case _:
            for child in iter_children(node):
                yield from walk(child)
            