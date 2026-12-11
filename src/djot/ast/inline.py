from dataclasses import dataclass

from .base import (
    Inline,
    InlineLiteral,
    InlineContainer,
)
from .enum import SmartPunctType


@dataclass(kw_only=True)
class Str(InlineLiteral):
    tag: str = 'str'


@dataclass(kw_only=True)
class SoftBreak(Inline):
    tag: str = 'soft_break'

@dataclass(kw_only=True)
class HardBreak(Inline):
    tag: str = 'hard_break'

@dataclass(kw_only=True)
class NonBreakingSpace(Inline):
    tag: str = 'non_breaking_space'

@dataclass(kw_only=True)
class Symb(Inline):
    tag: str = 'symb'
    alias: str
    
@dataclass(kw_only=True)
class Verbatim(InlineLiteral):
    """
    Verbatim content begins with a string of consecutive characters ` and 
    ends with an equal-lengthed string of consecutive backtick characters.
    `` Verbatim with a backtick ` character``
    """
    tag: str = 'verbatim'

@dataclass(kw_only=True)
class RawInline(InlineLiteral):
    """
    Raw inline content in any format may be included using a verbatim
    span followed by  {=FORMAT}:

    This is `<?php echo 'Hello world! ?>`{=html}.
    """
    tag: str = 'raw_inline'
    format: str

@dataclass(kw_only=True)
class InlineMath(InlineLiteral):
    """
    Einstein derived $`e=mc^2`
    """
    tag: str = 'inline_math'

@dataclass(kw_only=True)
class DisplayMath(InlineLiteral):
    """
    $$` x^n + y^n = z^n `
    """
    tag: str = 'display_math'

@dataclass(kw_only=True)
class Url(InlineLiteral):
    """
    <https://pandoc.org/lua-filters>
    """
    tag: str = 'url'


@dataclass(kw_only=True)
class Email(InlineLiteral):
    """
    <me@example.com>
    """
    tag: str = 'email'

@dataclass(kw_only=True)
class FootnoteReference(InlineLiteral):
    """
    Here is the reference.[^foo]
    """
    tag: str = 'footnote_reference'


@dataclass(kw_only=True)
class SmartPunctuation(InlineLiteral):
    tag: str = 'smart_punctuation'
    type: SmartPunctType

@dataclass(kw_only=True)
class Emph(InlineContainer):
    tag: str = 'emph'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Strong(InlineContainer):
    tag: str = 'strong'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Link(InlineContainer):
    """
    Inline link: [My link text](http://example.com)
    Reference link: [My link text][foo bar]
    [foo bar]: http://example.com

    [My link text][]
    [My link text]: /url

    children: link text nodes
    """
    tag: str = 'link'
    destination: str | None = None# url
    reference: str | None = None# reference label

    

@dataclass(kw_only=True)
class Image(InlineContainer):
    """
    Inline:

    ![picture of a cat](cat.jpg)

    Reference variants:

    ![picture of a cat][cat] 
    ![cat][]

    [cat]: feline.jpg
    """
    tag: str = 'image'
    destination: str | None
    reference: str | None


@dataclass(kw_only=True)
class Span(InlineContainer):
    """
    I can be helpful to [read the manual]{.big .red}.
    """
    tag: str = 'span'

    def can_wrap_children(self) -> bool:
        return True


@dataclass(kw_only=True)
class Mark(InlineContainer):
    tag: str = 'mark'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Superscript(InlineContainer):
    """
    djot^TM^
    """
    tag: str = 'superscript'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Subscript(InlineContainer):
    """
    H~2~O
    """
    tag: str = 'subscript'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Insert(InlineContainer):
    """
    {+nice+}
    """
    tag: str = 'insert'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Delete(InlineContainer):
    """
    {-mean-}
    """
    tag: str = 'delete'

    def can_wrap_children(self) -> bool:
        return True
@dataclass(kw_only=True)
class DoubleQuoted(InlineContainer):
    tag: str = 'double_quoted'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class SingleQuoted(InlineContainer):
    tag: str = 'single_quoted'

    def can_wrap_children(self) -> bool:
        return True