from dataclasses import dataclass, field
from enum import Enum
from typing import Iterator, Sequence

from .base import (
    HasChildren,
    InlineNode,
)


@dataclass(kw_only=True)
class Str(InlineNode):
    tag: str = 'str'
    text: str


@dataclass(kw_only=True)
class SoftBreak(InlineNode):
    tag: str = 'soft_break'

@dataclass(kw_only=True)
class HardBreak(InlineNode):
    tag: str = 'hard_break'

@dataclass(kw_only=True)
class NonBreakingSpace(InlineNode):
    tag: str = 'non_breaking_space'

@dataclass(kw_only=True)
class Symb(InlineNode):
    tag: str = 'symb'
    alias: str
    
@dataclass(kw_only=True)
class Verbatim(InlineNode):
    """
    Verbatim content begins with a string of consecutive characters ` and 
    ends with an equal-lengthed string of consecutive backtick characters.
    `` Verbatim with a backtick ` character``
    """
    tag: str = 'verbatim'
    text: str

@dataclass(kw_only=True)
class RawInline(InlineNode):
    """
    Raw inline content in any format may be included using a verbatim
    span followed by  {=FORMAT}:

    This is `<?php echo 'Hello world! ?>`{=html}.
    """
    tag: str = 'raw_inline'
    text: str
    format: str

@dataclass(kw_only=True)
class InlineMath(InlineNode):
    """
    Einstein derived $`e=mc^2`
    """
    tag: str = 'inline_math'
    text: str

@dataclass(kw_only=True)
class DisplayMath(InlineNode):
    """
    $$` x^n + y^n = z^n `
    """
    tag: str = 'display_math'
    text: str

@dataclass(kw_only=True)
class Url(InlineNode):
    """
    <https://pandoc.org/lua-filters>
    """
    tag: str = 'url'
    text: str


@dataclass(kw_only=True)
class Email(InlineNode):
    """
    <me@example.com>
    """
    tag: str = 'email'
    text: str

@dataclass(kw_only=True)
class FootnoteReference(InlineNode):
    """
    Here is the reference.[^foo]
    """
    tag: str = 'footnote_reference'
    text: str

class SmartPunctType(Enum):
    LEFT_SINGLE_QUOTE = 0
    RIGHT_SINGLE_QUOTE = 1
    LEFT_DOUBLE_QUOTE = 2
    RIGHT_DOUBLE_QUOTE = 3
    ELLIPSES = 4
    EM_DASH = 5
    EN_DASH = 6

@dataclass(kw_only=True)
class SmartPunctuation(InlineNode):
    tag: str = 'smart_punctuation'
    text: str
    type: SmartPunctType

@dataclass(kw_only=True)
class Emph(InlineNode, HasChildren[InlineNode]):
    tag: str = 'emph'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Strong(InlineNode, HasChildren[InlineNode]):
    tag: str = 'strong'
    children: Sequence[InlineNode] = field(default_factory=list)
    
    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
            return self.children[0] if self.children else None
    
    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Link(InlineNode, HasChildren[InlineNode]):
    """
    Inline link: [My link text](http://example.com)
    Reference link: [My link text][foo bar]
    [foo bar]: http://example.com

    [My link text][]
    [My link text]: /url

    children: link text nodes
    """
    tag: str = 'link'
    children: Sequence[InlineNode] = field(default_factory=list)
    destination: str | None = None# url
    reference: str | None = None# reference label

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    

@dataclass(kw_only=True)
class Image(InlineNode, HasChildren[InlineNode]):
    """
    Inline:

    ![picture of a cat](cat.jpg)

    Reference variants:

    ![picture of a cat][cat] 
    ![cat][]

    [cat]: feline.jpg
    """
    tag: str = 'image'
    children: Sequence[InlineNode] = field(default_factory=list)
    destination: str | None
    reference: str | None

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None


@dataclass(kw_only=True)
class Span(InlineNode, HasChildren[InlineNode]):
    """
    I can be helpful to [read the manual]{.big .red}.
    """
    tag: str = 'span'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True


@dataclass(kw_only=True)
class Mark(InlineNode, HasChildren[InlineNode]):
    tag: str = 'mark'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Superscript(InlineNode, HasChildren[InlineNode]):
    """
    djot^TM^
    """
    tag: str = 'superscript'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Subscript(InlineNode, HasChildren[InlineNode]):
    """
    H~2~O
    """
    tag: str = 'subscript'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Insert(InlineNode, HasChildren[InlineNode]):
    """
    {+nice+}
    """
    tag: str = 'insert'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Delete(InlineNode, HasChildren[InlineNode]):
    """
    {-mean-}
    """
    tag: str = 'delete'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True
@dataclass(kw_only=True)
class DoubleQuoted(InlineNode, HasChildren[InlineNode]):
    tag: str = 'double_quoted'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class SingleQuoted(InlineNode, HasChildren[InlineNode]):
    tag: str = 'single_quoted'
    children: Sequence[InlineNode] = field(default_factory=list)

    def iter_children(self) -> Iterator[InlineNode]:
        yield from self.children

    def first_child(self) -> InlineNode | None:
        return self.children[0] if self.children else None

    def last_child(self) -> InlineNode | None:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        return True