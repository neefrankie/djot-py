from dataclasses import replace
from typing import Callable, Iterator, Sequence

from .base import (
    AstNode,
    HasText,
    HasChildren,
    InlineContainer,
    BlockContainer,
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

Transformer = Callable[[AstNode], AstNode | Sequence[AstNode] | None]

def transform(node: AstNode, transformer: Transformer) -> AstNode | Sequence[AstNode] | None:
    if isinstance(node, (InlineContainer, BlockContainer)):
        new_children = []
        for child in node.children:
            res = transform(child, transformer)
            if res is None:
                continue
            elif isinstance(res, Sequence):
                new_children.extend(res)
            else:
                new_children.append(res)

        node = replace(node, children=new_children)

    return transformer(node)