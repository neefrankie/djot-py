from djot.ast import (
    AstNode,
    Div,
    Figure,
)
from djot.event import (
    Event,
    EventKind,
    BlockContainer,
    DivPayload
)

from .state import (
    BuildingState,
    DocumentContext,
)
from .frame import (
    Frame,
)
from .handler import Handler

class DivHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.DIV

    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        frame = super().on_enter(state, ctx, event)
        if frame and isinstance(event.payload, DivPayload):
            frame.div_name = event.payload.name
        return frame
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        pos = ctx.calc_container_pos(frame, event)
        
        if frame.is_figure:
            return Figure(
                attributes=frame.attributes.build(),
                pos=pos,
                children=frame.pop_block_children(),
            )
        
        return Div(
            attributes=frame.attributes.build(),
            pos=pos,
            children=frame.pop_block_children(),
            name=frame.div_name,
        )