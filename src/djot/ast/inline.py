from dataclasses import dataclass
from enum import Enum

from .base import (
    InlineAtom,
    InlineLeaf,
    InlineContainer,
    InlineNode,
)


@dataclass(kw_only=True)
class Str(InlineLeaf):

    @property
    def tag(self) -> str:
        return 'str'


@dataclass(kw_only=True)
class SoftBreak(InlineAtom):
    @property
    def tag(self) -> str:
        return 'soft_break'

@dataclass(kw_only=True)
class HardBreak(InlineAtom):
    @property
    def tag(self) -> str:
        return 'hard_break'

@dataclass(kw_only=True)
class NonBreakingSpace(InlineAtom):
    @property
    def tag(self) -> str:
        return 'non_breaking_space'

@dataclass(kw_only=True)
class Symb(InlineAtom):
    alias: str

    @property
    def tag(self) -> str:
        return 'symb'
    
@dataclass(kw_only=True)
class Verbatim(InlineLeaf):
    """
    Verbatim content begins with a string of consecutive characters ` and 
    ends with an equal-lengthed string of consecutive backtick characters.
    `` Verbatim with a backtick ` character``
    """
    @property
    def tag(self) -> str:
        return 'verbatim'

@dataclass(kw_only=True)
class RawInline(InlineLeaf):
    """
    Raw inline content in any format may be included using a verbatim
    span followed by  {=FORMAT}:

    This is `<?php echo 'Hello world! ?>`{=html}.
    """

    format: str

    @property
    def tag(self) -> str:
        return 'raw_inline'

@dataclass(kw_only=True)
class InlineMath(InlineLeaf):
    """
    Einstein derived $`e=mc^2`
    """

    @property
    def tag(self) -> str:
        return 'inline_math'

@dataclass(kw_only=True)
class DisplayMath(InlineLeaf):
    """
    $$` x^n + y^n = z^n `
    """
    @property
    def tag(self) -> str:
        return 'display_math'

@dataclass(kw_only=True)
class Url(InlineLeaf):
    """
    <https://pandoc.org/lua-filters>
    """

    @property
    def tag(self) -> str:
        return 'url'

@dataclass(kw_only=True)
class Email(InlineLeaf):
    """
    <me@example.com>
    """

    @property
    def tag(self) -> str:
        return 'email'

@dataclass(kw_only=True)
class FootnoteReference(InlineLeaf):
    """
    Here is the reference.[^foo]
    """
    @property
    def tag(self) -> str:
        return 'footnote_reference'

class SmartPunctType(Enum):
    LEFT_SINGLE_QUOTE = 0
    RIGHT_SINGLE_QUOTE = 1
    LEFT_DOUBLE_QUOTE = 2
    RIGHT_DOUBLE_QUOTE = 3
    ELLIPSES = 4
    EM_DASH = 5
    EN_DASH = 6

@dataclass(kw_only=True)
class SmartPunctuation(InlineLeaf):
    type: SmartPunctType

    @property
    def tag(self) -> str:
        return 'smart_punctuation'

@dataclass(kw_only=True)
class Emph(InlineContainer[InlineNode]):

    @property
    def tag(self) -> str:
        return 'emph'

@dataclass(kw_only=True)
class Strong(InlineContainer[InlineNode]):

    @property
    def tag(self) -> str:
        return 'strong'

@dataclass(kw_only=True)
class Link(InlineContainer[InlineNode]):
    """
    Inline link: [My link text](http://example.com)
    Reference link: [My link text][foo bar]
    [foo bar]: http://example.com

    [My link text][]
    [My link text]: /url

    children: linke text nodes
    """
    
    destination: str | None # url
    reference: str | None # reference label

    @property
    def tag(self) -> str:
        return 'link'

@dataclass(kw_only=True)
class Image(InlineContainer[InlineNode]):
    """
    Inline:

    ![picture of a cat](cat.jpg)

    Reference variants:

    ![picture of a cat][cat] 
    ![cat][]

    [cat]: feline.jpg
    """
    
    destination: str | None
    reference: str | None

    @property
    def tag(self) -> str:
        return 'image'

@dataclass(kw_only=True)
class Span(InlineContainer[InlineNode]):
    """
    I can be helpful to [read the manual]{.big .red}.
    """

    @property
    def tag(self) -> str:
        return 'span'

@dataclass(kw_only=True)
class Mark(InlineContainer[InlineNode]):

    @property
    def tag(self) -> str:
        return 'mark'

@dataclass(kw_only=True)
class Superscript(InlineContainer[InlineNode]):
    """
    djot^TM^
    """

    @property
    def tag(self) -> str:
        return 'superscript'

@dataclass(kw_only=True)
class Subscript(InlineContainer[InlineNode]):
    """
    H~2~O
    """

    @property
    def tag(self) -> str:
        return 'subscript'

@dataclass(kw_only=True)
class Insert(InlineContainer[InlineNode]):
    """
    {+nice+}
    """

    @property
    def tag(self) -> str:
        return 'insert'

@dataclass(kw_only=True)
class Delete(InlineContainer[InlineNode]):
    """
    {-mean-}
    """

    @property
    def tag(self) -> str:
        return 'delete'

@dataclass(kw_only=True)
class DoubleQuoted(InlineContainer[InlineNode]):

    @property
    def tag(self) -> str:
        return 'double_quoted'

@dataclass(kw_only=True)
class SingleQuoted(InlineContainer[InlineNode]):

    @property
    def tag(self) -> str:
        return 'single_quoted'