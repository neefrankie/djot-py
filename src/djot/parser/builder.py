from typing import Dict, Iterator, List

from djot.event import (
    Event,
    EventKind,
    BlockContainer,
    AttrKind,
)
from djot.ast import (
    Doc,
    Section,
)
from djot.logger import logger

from .frame import (
    Frame,
    SectionFrame,
)
from .state import (
    DocumentContext,
    BuildingState,
)
from .handler import Handler
from .handle_default import DefaultInlineHandler
from .handle_attr import (
    InlineAttrHandler,
    BlockAttrHandler,
    AttrLeafHandler,
)
from .handle_blockquote import BlockquoteHandler
from .handle_div import (
    DivHandler,
    DivNameHandler,
)
from .handle_footnote import (
    FootnoteHandler,
    NoteLabelHandler,
    FootnoteRefHandler,
)
from .handle_heading import HeadingHandler
from .handle_link import (
    LinkTextHandler,
    ImageTextHandler,
    DestHandler,
    ReferenceHandler,
    RefDefHandler,
    ReferenceKeyHandler,
    ReferenceValueHandler,
    AutoUrlHandler,
    AutoEmailHandler,
)
from .handle_list import (
    ListHandler,
    ListItemHandler,
    CheckboxHandler,
    BlanklineHandler,
)
from .handle_para import ParaHandler
from .handle_table import (
    TableHandler,
    TableRowHandler,
    TableSeparatorHandler,
    TableCellHandler,
)
from .handle_caption import CaptionHandler
from .handle_thematic import ThematicBreakHandler
from .handle_verb import (
    VerbatimHandler,
    DisplayMathHandler,
    InlineMathHandler,
    RawFormatHandler,
    CodeBlockHandler,
    CodeLangHandler,
)

handlers: List[Handler] = [
    FootnoteRefHandler(),
    InlineAttrHandler(),
    BlockAttrHandler(),
    LinkTextHandler(),
    ImageTextHandler(),
    DestHandler(),
    ReferenceHandler(),
    RefDefHandler(),
    ReferenceKeyHandler(),
    ReferenceValueHandler(),
    VerbatimHandler(),
    RawFormatHandler(),
    DisplayMathHandler(),
    InlineMathHandler(),
    AutoUrlHandler(),
    AutoEmailHandler(),
    ParaHandler(),
    HeadingHandler(),
    ListHandler(),
    ListItemHandler(),
    CheckboxHandler(),
    BlockquoteHandler(),
    TableHandler(),
    TableRowHandler(),
    TableSeparatorHandler(),
    TableCellHandler(),
    CaptionHandler(),
    FootnoteHandler(),
    NoteLabelHandler(),
    CodeBlockHandler(),
    CodeLangHandler(),
    DivHandler(),
    DivNameHandler(),
    ThematicBreakHandler(),
    BlanklineHandler(),
]

class ASTBuilder:
    def __init__(self, source_location: bool = False):
        self.source_location = source_location

        self.handle_default = DefaultInlineHandler()
        self.handle_attr = AttrLeafHandler()

        self.handlers: Dict[EventKind, Handler] = {
            handler.event_kind: handler
            for handler in handlers
        }

    def register_handler(self, handler: Handler):
        self.handlers[handler.event_kind] = handler


    def build(self, src: str, events: Iterator[Event]):
        ctx = DocumentContext(
            src,
            source_location=self.source_location
        )
        state = BuildingState()

        root_frame = Frame(
            kind=BlockContainer.DOC,
            start_pos=0,
            children=[],
        )
        state.push_frame(root_frame)

        for event in events:
            logger.debug(f"🚗 Dispatch event: {event}")

            self._dispatch_event(state, ctx, event)

            logger.debug(f"🍐 Frame stack: {len(state.stack)}, nodes: {len(state.stack[0].children)}")

        # close any open sections.
        pframe = state.top_frame
        while pframe:
            if not isinstance(pframe, SectionFrame):
                break
            if pframe.heading_level <= 0:
                break
            state.pop_frame()
            state.add_child_to_tip(
                Section(
                    attributes=pframe.attributes.build(),
                    auto_attributes=pframe.auto_attributes.build(),
                    pos=ctx.calc_section_pos(pframe),
                    children=pframe.pop_block_children(),
                )
            )
            pframe = state.top_frame

        doc = Doc(
            references=state.references.copy(),
            auto_references=state.auto_references.copy(),
            footnotes=state.footnotes.copy(),
            children=root_frame.pop_block_children(),
        )

        if not root_frame.auto_attributes.is_empty:
            doc.auto_attributes = root_frame.auto_attributes.build()
        
        if not root_frame.attributes.is_empty:
            doc.attributes = root_frame.attributes.build()

        return doc

    def _dispatch_event(
        self, 
        state: BuildingState, 
        ctx: DocumentContext, 
        event: Event
    ):

        if event.kind in AttrKind:
            self.handle_attr(state, ctx, event)
            return
        
        if event.kind in self.handlers:
            handler = self.handlers[event.kind]
            logger.debug(f"🔧 Dispatch handler: {handler.__class__.__name__}")
            handler(state, ctx, event)
        else:
            logger.debug(f"🌥️ Dispatch handler: default")
            self.handle_default(state, ctx, event)

