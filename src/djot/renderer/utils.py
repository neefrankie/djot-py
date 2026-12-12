from enum import Enum, auto
import re
from typing import List

from djot.ast import (
    AstNode,
    Inline,
    Block,
    HasChildren,
    SoftBreak,
    HardBreak,
    HasText,
)

PATT_BACKTICK = re.compile(r'(`+)')
SPACE_CR_LF = frozenset(' \r\n')

PATT_DJOT_PUNCT = re.compile(r"""([~`'"${}\[\]^<>\\*_|]|-(?=-)|!(?=\[)|\.(?=\.))""")
PATT_LEADING_HASH = re.compile(r'^#')
RE_NEEDS_ESCAPE_ATTR = re.compile(r'[&<>"]')
RE_NEEDS_ESCAPE_HTML = re.compile(r'[&<>]')

def escape_djot(s: str, starting_new_block: bool) -> str:
    # Add \ to djot puntucations.
    s = PATT_DJOT_PUNCT.sub(r'\\\1', s)
    # If starting a new block, escape leading #
    if starting_new_block:
        s = PATT_LEADING_HASH.sub(r'\\#', s)

    return s

def escape_typst(text: str) -> str:
    # 转义 Typst 中容易触发标记或函数调用的常见符号
    table = str.maketrans({
        "\\": "\\\\",
        "#": "\\#",
        "*": "\\*",
        "_": "\\_",
        "@": "\\@",
        "$": "\\$",
    })
    return text.translate(table)

def escape_html_attribute(s: str) -> str:
    if RE_NEEDS_ESCAPE_ATTR.search(s):
        return (
            s.replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
        )
    else:
        return s

def escape_html_text(s: str) -> str:
    if RE_NEEDS_ESCAPE_HTML.search(s):
        return (
            s.replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
        )
    else:
        return s


def is_whitespace(node: Inline) -> bool:
    return isinstance(node, (SoftBreak, HardBreak))

def begins_with_whitespace[T: Inline](node: HasChildren) -> bool:
    first_child = node.first_child()
    return (
        isinstance(first_child, Inline)
        and is_whitespace(first_child)
    )

def ends_with_whitespace(node: HasChildren) -> bool:
    last_child = node.last_child()
    return (
        isinstance(last_child, Inline)
        and is_whitespace(last_child)
    )

class AttrPlacement(Enum):
    BEFORE_BLOCK = auto()
    AFTER_INLINE = auto()

def attr_placement(node: AstNode) -> AttrPlacement:
    """按节点类型决定属性放块前还是行内后。"""
    return (
        AttrPlacement.BEFORE_BLOCK
        if isinstance(node, Block)
        else AttrPlacement.AFTER_INLINE
    )



def verbatim_delim(node: HasText, minticks: int) -> str:
    """
    Determine verbatim delimiter based on how many
    literal backtick in the enclosed text.

    As the enclosing delimiter should always have
    more backtick chars than thosee encountered in
    the enclosed text, we should find out the each
    consecutive sequence of literal backtick chars
    used in text and ensure the enclosing delimiter
    does not conflict with them.

    For example, if content is '`` var ``', the
    default one backtick is enough to enclose it.
    However, if the content is like '` var `` print ```',
    we have to use four backticks as delimiter.
    """
    backtick_groups: List[str] = PATT_BACKTICK.findall(node.text)

    backtick_group_lens = {
        len(group)
        for group in backtick_groups
    }

    numtick = minticks
    while numtick in backtick_group_lens:
        numtick += 1

    return '`' * numtick

def is_wrap_barrier(s: str) -> bool:
    """Equivalent to /^[ \\r\\n]+$/ in JS implementation, plus hard line breaks."""
    if not s:
        return False
    if s == "\\\n":
        return True
    return all(ch in SPACE_CR_LF for ch in s)

def is_indent_or_newline(s: str) -> bool:
    """Equivalent to /^[ \\r\\n]+$/ in JS implementation"""
    return bool(s) and all(ch in SPACE_CR_LF for ch in s)