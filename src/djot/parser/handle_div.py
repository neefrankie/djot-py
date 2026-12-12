from djot.ast import (
    AstNode,
    Div,
    Figure,
)
from djot.event import (
    Event,
    EventKind,
    BlockContainer,
    InlineLeaf,
)

from .state import (
    BuildingState,
    DocumentContext,
)
from .handler import Handler
from .frame import (
    Frame,
    DivFrame,
)

class DivHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.DIV

    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return DivFrame(
            kind=event.kind,
            start_pos=event.startpos,
        )
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        assert isinstance(frame, DivFrame)

        pos = ctx.calc_container_pos(frame, event)
        
        if frame.is_figure:
            return Figure(
                attributes=frame.attributes.build(),
                pos=pos,
                children=frame.pop_block_children(),
                caption=frame.caption,
            )
        
        return Div(
            attributes=frame.attributes.build(),
            pos=pos,
            children=frame.pop_block_children(),
            name=frame.name,
        )

class DivNameHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.DIV_NAME
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        frame = state.top_frame
        assert isinstance(frame, DivFrame)
        name = ctx.get_leaf_text(event)
        frame.name = name