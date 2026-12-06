from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Type, TypeVar, cast

from djot.common import (
    Alignment,
    BaseListStyle
)
from djot.event import (
    EventKind,
)
from djot.ast import (
    AstNode,
    InlineNode,
    BlockNode,
    HasChildren,
    DefinitionListItem,
    TaskListItem,
    ListItem,
    CheckboxStatus,
    Row,
    Cell,
    get_string_content,
)

from .attr import AttrBuilder

N = TypeVar("N", bound=AstNode)

@dataclass(slots=True)
class Frame:
    """
    A frame is tempoary store for the full lifecycle of
    a node's events.
    """
    start_pos: int
    children: List[AstNode] = field(default_factory=list)

    kind: EventKind | None = None # section does not have event.

    # The following are structured data extracted
    # from various events.

    # attributes has two use cases:
    # 1. processing block attributes nodes:
    # The opener '{' create a Frame first,
    # and then the following key/value events
    # are collected into this attributes.
    # When '}' shows up, this attributes is transfered
    # to parent holder temporarily, and then
    # transfered again to the next frame created for
    # a block element.
    # Attributes frame -> Temporary global store -> Node frame.
    # 
    # 2. Collect inline attributes.
    # Inline attributes is placed after a node.
    # So when inline attributes frame ends, it is 
    # transferred directly to previous node.
    attributes: AttrBuilder = field(default_factory=AttrBuilder)
    auto_attributes: AttrBuilder = field(default_factory=AttrBuilder)

    # Accumulate plain text for verbatim/reference, etc.
    text_buffer: Optional[List[str]] = None
    
    @property
    def last_child(self) -> Optional[AstNode]:
        if self.children:
            return self.children[-1]

        return None

    @property
    def accumulated_text(self) -> str:
        if self.text_buffer:
            return ''.join(self.text_buffer)
        return ''

    def get_id(self) -> str | None:
        return self.attributes.get('id')

    def set_auto_id(self, val: str):
        self.auto_attributes.set_id(val)

    def cache_text(self, text: str):
        if self.text_buffer is None:
            self.text_buffer = []
        
        self.text_buffer.append(text)
    
    def get_children_text(self) -> str:
        return ''.join([
            get_string_content(node)
            for node in self.children
        ])     

    def add_child(self, child: AstNode):
        self.children.append(child)

    def replace_child(self, child: AstNode, idx: int):
        self.children[idx] = child

    def pop_inline_children(self) -> List[InlineNode]:
        """专门提取 Inline 节点，逻辑上断言或过滤"""
        return cast(List[InlineNode], self.children)

    def pop_block_children(self, start: int | None = None, stop: int | None = None) -> List[BlockNode]:
        """专门提取 Block 节点"""
        return cast(List[BlockNode], self.children[slice(start, stop)])

    def pop_def_list_items(self) -> List[DefinitionListItem]:
        return cast(List[DefinitionListItem], self.children)

    def pop_task_list_items(self) -> List[TaskListItem]:
        return cast(List[TaskListItem], self.children)

    def pop_list_item(self) -> List[ListItem]:
        return cast(List[ListItem], self.children)

    def pop_cell_children(self) -> List[Cell]:
        return cast(List[Cell], self.children)

    def pop_row_children(self) -> List[Row]:
        return cast(List[Row], self.children)

    def pop_children_of_type(self, node_type: Type[N]) -> List[N]:
        return [c for c in self.children if isinstance(c, node_type)]

@dataclass(slots=True)
class HeadingFrame(Frame):
    level: int = 0

@dataclass(slots=True)
class SectionFrame(Frame):
    heading_level: int = 0

@dataclass(slots=True)
class DivFrame(Frame):
    name: str = ''

    @property
    def is_figure(self) -> bool:
        return self.name == 'figure'

@dataclass(slots=True)
class CodeBlockFrame(Frame):
    # raw foramt or code lang
    format: str | None = None
    lang: str | None = None

@dataclass(slots=True)
class FootnoteFrame(Frame):
    label: str = ''

@dataclass(slots=True)
class ListFrame(Frame):
    style: BaseListStyle | None = None
    first_marker: str = ''
    has_internal_blank_line: bool = False
    item_has_blankline: bool = False

    def bubble_item_bankline(self):
        self.item_has_blankline = True

    def set_blankline(self):
        self.has_internal_blank_line = True

    def is_loose(self) -> bool:
        if (
            self.has_internal_blank_line
            or self.item_has_blankline
        ):
            return True

        # Inspect each list item
        for item in self.children:
            if not isinstance(item, HasChildren):
                continue
            block_children: List[AstNode] = [
                c 
                for c in item.children 
                if not isinstance(c, List)
            ]

            if len(block_children) > 1:
                return True

        return False

    def intersect(
        self,
        style: BaseListStyle,
        marker: str
    ):
        # narrow styles
        # Update list styles with latest list item style
        # If a later item has fewer styles, use it.
        # For example, if a list item starts with 'i.', it might be
        # roman numeral or alpha letter.
        # However, if later items starts with 'j.', we know its alpha.
        if self.style is None:
            self.style = style
        else:
            self.style.intersect(style)

        if not self.first_marker:
            self.first_marker = marker

@dataclass(slots=True)
class ListItemFrame(Frame):
    has_blank_line: bool = False
    is_definition: bool = False
    checkbox: CheckboxStatus | None = None # TaskListItem

    def set_checkbox(self, checked: bool):
        self.checkbox = CheckboxStatus.CHECKED if checked else CheckboxStatus.UNCHECKED


    def set_blankline(self):
        """When a blankline is seen inside list item"""
        self.has_blank_line = True

@dataclass(slots=True)
class ReferenceDefintionFrame(Frame):
    key: str = ''
    value: str = ''

    def set_key(self, key: str):
        self.key = key

    def set_val(self, val: str):
        if not self.key:
            return

        self.value += val

@dataclass(slots=True)
class RowFrame(Frame):
    # Table separator is nested within a row.
    # When a cell is a separator, it should pass the alignment
    # information to its containing row.
    # This field and children field is mututally exclusive.
    cell_aligns: List[Alignment] = field(default_factory=list)

    def add_alignment(self, align: Alignment):
        self.cell_aligns.append(align)

@dataclass(slots=True)
class TableFrame(Frame):
    """
    TableFrame
        Row
            Cell
            Cell
        Row
            Alignment
            Alignment
        Row
            Cell
            Cell
    """
    aligns: List[Alignment] = field(default_factory=list)

    def bubble_aligns(self, aligns: List[Alignment]):
        """Merge spearator alignment when a separator row is finished."""
        self.aligns = aligns
        prev_row = self.last_child

        # No row node added yet.
        if not isinstance(prev_row, Row):
            return

        # last child is the last row processed.
        # When reaching here, it indicates there are
        # data rows before separator rows.
        # | cell | cell |
        # | ---- | ---- |
        # Rows before a separator is row is regarded as head.
        prev_row.head = True
        self.propagate_aligns(prev_row.children, True)

    def propagate_aligns(self, cells: Sequence[Cell], is_head: bool = False):
        n = len(self.aligns)

        for i, cell in enumerate(cells):
            cell.align = self.aligns[i] if i < n else Alignment.DEFAULT
            if is_head:
                cell.head = True

        return cells