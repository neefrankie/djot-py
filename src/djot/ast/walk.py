from typing import Iterator

from .base import (
    AstNode,
    HasText,
    HasChildren,
)
from .block import (
    Table,
)
from .inline import (
    FootnoteReference,
    HardBreak,
    SoftBreak,
)


def walk(node: AstNode) -> Iterator[AstNode]:
    yield node

    match node:
        case Table(caption=caption, children=children):
            if caption:
                yield caption

            for child in children:
                yield from walk(child)

        case HasChildren(children=children):
            for child in children:
                yield from walk(child)

def iter_string_content(node: AstNode) -> Iterator[str]:
    if isinstance(node, FootnoteReference):
        return

    match node:
        case HasText(text=text):
            yield text
        case SoftBreak() | HardBreak():
            yield '\n'
        case HasChildren(children=children):
            for child in children:
                yield from iter_string_content(child)

def get_string_content(node: AstNode) -> str:
    return ''.join(iter_string_content(node))