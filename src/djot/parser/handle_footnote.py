from djot.ast import (
    AstNode,
    Footnote,
    FootnoteReference,
)
from djot.common import Pos
from djot.common.string import normalize_whitespace
from djot.event import (
    Event,
    EventKind,
    BlockContainer,
    InlineLeaf,
)
from djot.logger import logger

from .state import (
    BuildingState,
    DocumentContext,
)
from .handler import Handler
from .frame import (
    Frame,
    FootnoteFrame,
)


# BlockContainer.FOOTNOTE
class FootnoteHandler(Handler):
    """
    [^note]: This is a
    note
      second par
      
    after note

    FOOTNOTE
    NOTE_LABEL: note
    FOOTNOTE
    """
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.FOOTNOTE

    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return FootnoteFrame(
            kind=event.kind,
            start_pos=event.startpos,
        )
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        assert isinstance(frame, FootnoteFrame)

        pos = ctx.calc_container_pos(frame, event)

        if frame.label:
            label = normalize_whitespace(frame.label)
            fn = Footnote(
                attributes=frame.attributes.build(),
                pos=pos,
                children=frame.pop_block_children(),
                label=label
            )
            state.add_footnote(fn)
        else:
            logger.warning(f'Ignoring footnote without a label. {pos}')

# InlineLeaf.NOTE_LABEL
class NoteLabelHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.NOTE_LABEL
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        frame = state.top_frame
        assert isinstance(frame, FootnoteFrame)

        frame.label = ctx.get_leaf_text(event) # foo in [^foo]


# InlineLeaf.FOOTNOTE_REF
class FootnoteRefHandler(Handler):
    """
    [^ref]
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.FOOTNOTE_REF
    
    def on_leaf(self, state: BuildingState, text: str, pos: Pos | None) -> AstNode | None:
        fn_ref = text[2:-1]
        return FootnoteReference(
            pos=pos,
            text=normalize_whitespace(fn_ref)
        )