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

class DivHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.DIV
    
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

class DivNameHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.DIV_NAME
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        name = ctx.get_leaf_text(event)
        state.current_frame.div_name = name