from abc import ABC
from dataclasses import dataclass, field, replace
from typing import Dict, Iterator, Optional, Sequence, Union

from djot.common import (
    Pos,
    BulletKind,
    Alignment,
)

from djot.ast.enum import (
    CaptionKind,
    CheckboxStatus,
    OLStyle,
    SmartPunctType,
)

# This minics the original djot.js implementation.

type Attributes = Dict[str, str]


@dataclass(kw_only=True)
class HasAttributes(ABC):
    attributes: Attributes | None = None
    auto_attributes: Attributes | None = None
    pos: Pos | None = None


@dataclass(kw_only=True)
class HasChildren[T: AstNode](ABC):
    children: Sequence[T] = field(default_factory=list)

    def iter_children(self) -> Iterator['AstNode']:
        yield from self.children

    def first_child(self) -> Optional['AstNode']:
        return self.children[0] if self.children else None

    def last_child(self) -> Optional['AstNode']:
        return self.children[-1] if self.children else None

    def can_wrap_children(self) -> bool:
        # Play the same role as
        # if (children[0] && !isBlock(children[0]))
        # in djot.js implementation.
        return False

@dataclass(kw_only=True)
class Literal(ABC):
    text: str

Block = Union[
    'Para',
    'Heading',
    'BlockQuote',
    'ThematicBreak',
    'Section',
    'Div',
    'Caption',
    'Figure',
    'CodeBlock',
    'RawBlock',
    'BlockQuote',
]

@dataclass(kw_only=True)
class Para(HasChildren['Inline']):
    tag: str = 'para'
    children: Sequence['Inline'] = field(default_factory=list)

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Heading(HasChildren['Inline']):
    level: int
    tag: str = 'heading'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class ThematicBreak:
    tag: str = 'thematic_break'

@dataclass(kw_only=True)
class Section(HasChildren[Block]):
    tag: str = 'section'


@dataclass(kw_only=True)
class Div(HasChildren[Block]):
    name: str | None = None
    tag: str = 'div'

@dataclass(kw_only=True)
class Caption(HasChildren['Inline']):
    # Captioin differs from djot.js implementation.
    # Djot.js don't classify it as block node.
    # To support figcaption, here we let it inherit from BlockNode.
    kind: CaptionKind
    tag: str = 'caption'

    def can_wrap_children(self) -> bool:
        return True
    
@dataclass(kw_only=True)
class Figure(HasChildren[Block]):
    tag: str = 'figure'


@dataclass(kw_only=True)
class CodeBlock(Literal):
    lang: str | None
    tag: str = 'code_block'


@dataclass(kw_only=True)
class RawBlock(Literal):
    format: str
    tag: str = 'raw_block'


@dataclass(kw_only=True)
class BlockQuote(HasChildren[Block]):
    tag: str = 'block_quote'


@dataclass(kw_only=True)
class ListItem(HasChildren[Block]):
    tag: str = 'list_item'


@dataclass(kw_only=True)
class OrderedList(HasChildren[ListItem]):
    style: OLStyle
    loose: bool
    start: int = 1
    tag: str = 'ordered_list'
    
    

@dataclass(kw_only=True)
class BulletList(HasChildren[ListItem]):
    style: BulletKind
    loose: bool
    tag: str = 'bullet_list'


@dataclass(kw_only=True)
class TaskListItem(HasChildren[Block]):
    checkbox: CheckboxStatus
    tag: str = 'task_list_item'

@dataclass(kw_only=True)
class TaskList(HasChildren[TaskListItem]):
    loose: bool
    tag: str = 'task_list'

@dataclass(kw_only=True)
class Term(HasChildren['Inline']):
    tag: str = 'term'

@dataclass(kw_only=True)
class Definition(HasChildren[Block]):
    tag: str = 'definition'

@dataclass(kw_only=True)
class DefinitionListItem(HasChildren['AstNode']):

    term: Term
    definition: Definition
    tag: str = 'definition_list_item'
    # TODO: should not have children field

    def iter_children(self) -> Iterator['AstNode']:
        yield self.term
        yield self.definition

@dataclass(kw_only=True)
class DefinitionList(HasChildren[DefinitionListItem]):
    tag: str = 'definition_list'


@dataclass(kw_only=True)
class Cell(HasChildren['Inline']):
    head: bool
    align: Alignment
    tag: str = 'cell'

@dataclass(kw_only=True)
class Row(HasChildren[Cell]):
    head: bool # true before a separator line.
    tag: str = 'row'

@dataclass(kw_only=True)
class Table(HasChildren[Row]):
    tag: str = 'table'
    caption: Caption | None = None

    def iter_children(self) -> Iterator['AstNode']:
        if self.caption:
            yield self.caption
        yield from self.children

    def first_child(self) -> Optional['AstNode']:
        if self.caption:
            return self.caption
        
        return self.children[0] if self.children else None

    def last_child(self) -> Optional['AstNode']:
        if self.children:
            return self.children[-1]

        if self.caption:
            return self.caption
        
        return None


Inline = Union[
    'Str',
    'SoftBreak',
    'HardBreak',
    'NonBreakingSpace',
    'Symb',
    'Verbatim',
    'RawInline',
    'InlineMath',
    'DisplayMath',
    'Url',
    'Email',
    'FootnoteReference',
    'SmartPunctuation',
    'Emph',
    'Strong',
    'Link',
    'Image',
    'Span',
    'Mark',
    'Superscript',
    'Subscript',
    'Insert',
    'Delete',
    'DoubleQuoted',
    'SingleQuoted',
]

@dataclass(kw_only=True)
class Str(Literal, HasAttributes):
    tag: str = 'str'


@dataclass(kw_only=True)
class SoftBreak(HasAttributes):
    tag: str = 'soft_break'

@dataclass(kw_only=True)
class HardBreak(HasAttributes):
    tag: str = 'hard_break'

@dataclass(kw_only=True)
class NonBreakingSpace(HasAttributes):
    tag: str = 'non_breaking_space'

@dataclass(kw_only=True)
class Symb(HasAttributes):
    alias: str
    tag: str = 'symb'
    
@dataclass(kw_only=True)
class Verbatim(Literal, HasAttributes):
    """
    Verbatim content begins with a string of consecutive characters ` and 
    ends with an equal-lengthed string of consecutive backtick characters.
    `` Verbatim with a backtick ` character``
    """
    tag: str = 'verbatim'

@dataclass(kw_only=True)
class RawInline(Literal, HasAttributes):
    """
    Raw inline content in any format may be included using a verbatim
    span followed by  {=FORMAT}:

    This is `<?php echo 'Hello world! ?>`{=html}.
    """
    format: str
    tag: str = 'raw_inline'
    

@dataclass(kw_only=True)
class InlineMath(Literal, HasAttributes):
    """
    Einstein derived $`e=mc^2`
    """
    tag: str = 'inline_math'

@dataclass(kw_only=True)
class DisplayMath(Literal, HasAttributes):
    """
    $$` x^n + y^n = z^n `
    """
    tag: str = 'display_math'

@dataclass(kw_only=True)
class Url(Literal, HasAttributes):
    """
    <https://pandoc.org/lua-filters>
    """
    tag: str = 'url'


@dataclass(kw_only=True)
class Email(Literal, HasAttributes):
    """
    <me@example.com>
    """
    tag: str = 'email'

@dataclass(kw_only=True)
class FootnoteReference(Literal, HasAttributes):
    """
    Here is the reference.[^foo]
    """
    tag: str = 'footnote_reference'


@dataclass(kw_only=True)
class SmartPunctuation(Literal, HasAttributes):
    type: SmartPunctType
    tag: str = 'smart_punctuation'

@dataclass(kw_only=True)
class Emph(HasChildren[Inline], HasAttributes):
    tag: str = 'emph'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Strong(HasChildren[Inline], HasAttributes):
    tag: str = 'strong'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Link(HasChildren[Inline], HasAttributes):
    """
    Inline link: [My link text](http://example.com)
    Reference link: [My link text][foo bar]
    [foo bar]: http://example.com

    [My link text][]
    [My link text]: /url

    children: link text nodes
    """
    destination: str | None = None# url
    reference: str | None = None# reference label
    tag: str = 'link'

    

@dataclass(kw_only=True)
class Image(HasChildren[Inline], HasAttributes):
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
    tag: str = 'image'


@dataclass(kw_only=True)
class Span(HasChildren[Inline], HasAttributes):
    """
    I can be helpful to [read the manual]{.big .red}.
    """
    tag: str = 'span'

    def can_wrap_children(self) -> bool:
        return True


@dataclass(kw_only=True)
class Mark(HasChildren[Inline], HasAttributes):
    tag: str = 'mark'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Superscript(HasChildren[Inline], HasAttributes):
    """
    djot^TM^
    """
    tag: str = 'superscript'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Subscript(HasChildren[Inline], HasAttributes):
    """
    H~2~O
    """
    tag: str = 'subscript'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Insert(HasChildren[Inline], HasAttributes):
    """
    {+nice+}
    """
    tag: str = 'insert'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Delete(HasChildren[Inline], HasAttributes):
    """
    {-mean-}
    """
    tag: str = 'delete'

    def can_wrap_children(self) -> bool:
        return True
@dataclass(kw_only=True)
class DoubleQuoted(HasChildren[Inline], HasAttributes):
    tag: str = 'double_quoted'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class SingleQuoted(HasChildren[Inline], HasAttributes):
    tag: str = 'single_quoted'

    def can_wrap_children(self) -> bool:
        return True

@dataclass(kw_only=True)
class Reference:
    """
    Handles a reference link definition
    [foo bar]: http://example.com
    """
    tag: str = 'reference'
    label: str
    destination: str

@dataclass(kw_only=True)
class Footnote(HasChildren[Block]):
    tag: str = 'footnote'
    label: str

@dataclass(kw_only=True)
class Doc(HasChildren[Block]):
    references: Dict[str, Reference] = field(default_factory=dict)
    auto_references: Dict[str, Reference] = field(default_factory=dict)
    footnotes: Dict[str, Footnote] = field(default_factory=dict)
    tag: str = 'doc'



AstNode = Union[
    Doc,
    Block,
    Inline,
    ListItem,
    TaskListItem,
    DefinitionListItem,
    Term,
    Definition,
    Row,
    Cell,
    Caption,
    Footnote,
    Reference, 
]