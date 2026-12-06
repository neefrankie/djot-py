from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, Set

from djot.ast import (
    AstNode,
    Reference,
    Footnote,
    Section,
)
from djot.common import (
    Pos,
    SourceMap,
)
from djot.event import (
    Event,
    BlockContainer,
)

from .frame import (
    Frame,
    HeadingFrame,
    SectionFrame,
)
from .attr import AttrBuilder
from .id import UniqiueIdentifierGenerator

class Mode(Enum):
    NORMAL = 0
    VERBATIM = 1
    LITERAL = 2
    
class DocumentContext:

    def __init__(self, src: str, source_location: bool = False):
        self.src = src
        self.source_map: SourceMap | None = SourceMap(src) if source_location else None

    def get_leaf_text(self, event: Event) -> str:
        return self.src[event.startpos:event.endpos+1]

    def get_text(self, start: int, end: int) -> str:
        return self.src[start:end]

    def calc_pos(self, start: int, end: int) -> Pos | None:
        if not self.source_map:
            return None
        
        return self.source_map.calc_pos(start, end)

    def calc_leaf_pos(self, event: Event) -> Pos | None:
        if not self.source_map:
            return None
        return self.source_map.calc_pos(
            event.startpos, 
            event.endpos
        )

    def calc_container_pos(self, frame: Frame, event: Event) -> Pos | None:
        if not self.source_map:
            return None
        return self.source_map.calc_pos(
            frame.start_pos,
            event.endpos
        )

    def calc_section_pos(self, frame: Frame) -> Pos | None:
        if not self.source_map:
            return None

        start_loc = self.source_map.get_source_loc(frame.start_pos)
        if not frame.children:
            
            return Pos(
                start=start_loc,
                end=start_loc
            )

        end_pos = frame.children[-1].pos
        if not end_pos:
            return None
        
        return Pos(
            start=start_loc,
            end=end_pos.end
        )

@dataclass(slots=True)
class BuildingState:
    stack: list[Frame] = field(default_factory=list)
    
    # 跨事件暂存状态
    block_attributes: AttrBuilder = field(default_factory=AttrBuilder)
    list_depth: int = 0
    
    # 纯文本缓冲（Verbatim/CodeBlock 等专用）
    mode: Mode = Mode.NORMAL
    text_buffer: list[str] = field(default_factory=list)

    references: Dict[str, Reference] = field(default_factory=dict)
    auto_references: Dict[str, Reference] = field(default_factory=dict)
    footnotes: Dict[str, Footnote] = field(default_factory=dict)

    uniqiue_identifiers: UniqiueIdentifierGenerator = field(default_factory=UniqiueIdentifierGenerator)

    @property
    def top_frame(self) -> Frame:
        if not self.stack:
            raise RuntimeError("Frame stack is empty (top_frame)")
        return self.stack[-1]

    @property
    def last_node(self) -> Optional[AstNode]:
        frame = self.top_frame
        if frame.children:
            return frame.children[-1]
        return None

    def add_implicit_heading_reference(self, label: str, id_: str):
        if label not in self.references and label not in self.auto_references:
            self.auto_references[label] = Reference(
                label=label,
                destination=f'#{id_}'
            )

    def close_previous_section(
        self,
        last_frame: HeadingFrame, 
        ctx: DocumentContext
    ):
        if not self.stack:
            return
        pframe = self.top_frame

        if not isinstance(pframe, SectionFrame):
            return

        while (
            pframe.heading_level >= last_frame.level
        ):
            pframe = self.stack.pop()
            self.add_child_to_tip(
                Section(
                    attributes=pframe.attributes.build(),
                    pos=ctx.calc_section_pos(pframe),
                    children=pframe.pop_block_children(),
                )
            )
            pframe = self.top_frame
            if not isinstance(pframe, SectionFrame):
                break

        self.stack.append(
            SectionFrame(
                kind=last_frame.kind,
                start_pos=last_frame.start_pos,
                attributes=last_frame.attributes,
                auto_attributes=last_frame.auto_attributes,
                heading_level=last_frame.level,
            )
        )

    def push_frame(self, frame: Frame):
        self.stack.append(frame)
    
    def pop_frame(self) -> Frame:
        if not self.stack:
            raise RuntimeError("Frame stack is empty (pop_frame)")
        return self.stack.pop()

    def find_list_frame(self) -> Frame | None:
        # Top frame is a list. So we are inside a list but outside list items.
        if self.top_frame.kind == BlockContainer.LIST:
            return self.top_frame

        # Top frame is a list item. So we are inside a list item of a list.
        if len(self.stack) >= 2 and self.stack[-2].kind == BlockContainer.LIST:
            return self.stack[-2]

        return None

    
    def add_reference(self, reference: Reference) -> None:
        self.references[reference.label] = reference

    def add_footnote(self, footnote: Footnote):
        self.footnotes[footnote.label] = footnote

    def switch_to_normal(self):
        self.mode = Mode.NORMAL

    def switch_to_literal(self):
        self.mode = Mode.LITERAL

    def switch_to_verb(self):
        self.mode = Mode.VERBATIM

    def add_child_to_tip(self, child: AstNode):
        self.top_frame.add_child(child)

    def replace_last_node(self, node: AstNode):
        self.top_frame.replace_child(node, -1)