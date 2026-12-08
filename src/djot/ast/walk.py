from typing import Iterator

from .base import (
    AstNode,
    HasText,
    HasChildren,
)
from .inline import (
    FootnoteReference,
    HardBreak,
    SoftBreak,
)


def walk(node: AstNode) -> Iterator[AstNode]:
    yield node

    match node:
        case HasChildren():
            for child in node.iter_children():
                yield from walk(child)

def iter_string_content(node: AstNode) -> Iterator[str]:
    if isinstance(node, FootnoteReference):
        return

    if isinstance(node, HasText):
        yield node.text

    match node:
        case SoftBreak() | HardBreak():
            yield '\n'
        case HasChildren():
            for child in node.iter_children():
                yield from iter_string_content(child)
            

def get_string_content(node: AstNode) -> str:
    return ''.join(iter_string_content(node))