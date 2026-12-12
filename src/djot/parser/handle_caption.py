from djot.ast import (
    AstNode,
    Caption,
    CaptionKind,
    Table,
    Para,
)
from djot.event import (
    Event,
    EventKind,
    BlockContainer,
)

from .state import (
    BuildingState,
    DocumentContext,
)
from .handler import Handler
from .frame import (
    DivFrame,
)

class CaptionHandler(Handler):
    """
    Different from djot.js, which uses caption only for table,
    we use it for multiple purposes.
    If `^ caption` is used in a div, it is treated as figure caption.
    It is only used as table caption when not inside a div.
    """
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.CAPTION
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame() # caption frame.
        pos = ctx.calc_container_pos(frame, event)

        

        pframe = state.top_frame
        # Div take precedence over table.
        # So if caption is inside div, it is treated as figure caption,
        # even if it follows a table.
        if isinstance(pframe, DivFrame):
            cap =  Caption(
                attributes=frame.attributes.build(),
                pos=pos,
                children=frame.pop_inline_children(),
                kind=CaptionKind.FIGURE
            )

            if pframe.name == 'figure':
                pframe.caption= cap
                return None

            return cap

        last_node = state.last_node
        if isinstance(last_node, Table):
            last_node.caption = Caption(
                attributes=frame.attributes.build(),
                pos=pos,
                children=frame.pop_inline_children(),
                kind=CaptionKind.TABLE
            )
            return None

        
        return Para(
            attributes=frame.attributes.build(),
            pos=pos,
            children=frame.pop_inline_children()
        )


        