from typing import Dict, Iterator, List

from djot.event import (
    Event,
    EventKind,
    BlockContainer,
    AttrKind,
)
from djot.ast import (
    Doc,
)
from djot.logger import logger

from .frame import (
    Frame,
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
    def __init__(self, src: str, events: Iterator[Event], source_location: bool = False):
        self.events = events

        self.ctx = DocumentContext(
            src,
            source_location=source_location
        )
        self.state = BuildingState()

        self.handle_default = DefaultInlineHandler()
        self.handle_attr = AttrLeafHandler()

        self.handlers: Dict[EventKind, Handler] = {
            handler.event_kind: handler
            for handler in handlers
        }

    def register_handler(self, handler: Handler):
        self.handlers[handler.event_kind] = handler


    def build(self):
        root_frame = Frame(
            kind=BlockContainer.DOC,
            start_pos=0,
            children=[],
        )
        self.state.push_frame(root_frame)

        # last_pos = 0
        for event in self.events:
            logger.debug(f"🚗 Dispatch event: {event}")
            self._dispatch_event(event)
            logger.debug(f"🍐 Frame stack: {len(self.state.stack)}, nodes: {len(self.state.stack[0].children)}")
            # last_pos = event.endpos

        # last_loc = self.ctx.calc_loc(last_pos)

        doc = Doc(
            children=root_frame.pop_block_children(),
            references=self.state.references.copy(),
            footnotes=self.state.footnotes.copy(),
        )

        if not root_frame.attributes.is_empty:
            doc.attributes = root_frame.attributes.build()

        return doc

    def _dispatch_event(self, event: Event):

        if event.kind in AttrKind:
            self.handle_attr(self.state, self.ctx, event)
            return
        
        if event.kind in self.handlers:
            handler = self.handlers[event.kind]
            logger.debug(f"🔧 Dispatch handler: {handler.__class__.__name__}")
            handler(self.state, self.ctx, event)
        else:
            logger.debug(f"🌥️ Dispatch handler: default")
            self.handle_default(self.state, self.ctx, event)

