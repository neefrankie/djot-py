from djot.ast import (
    AstNode,
    Heading,
)
from djot.event import (
    Event,
    EventKind,
    BlockContainer
)
from djot.common.string import normalize_whitespace
from .frame import (
    Frame,
    HeadingFrame,
)
from .state import BuildingState, DocumentContext
from .handler import Handler

class HeadingHandler(Handler):

    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.HEADING

    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return HeadingFrame(
            kind=event.kind,
            start_pos=event.startpos,
            level=len(event),
        )

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        assert isinstance(frame, HeadingFrame)

        heading_str = frame.get_children_text()
        id_ = frame.get_id()
        if not id_:
            id_ = state.uniqiue_identifiers.generate(heading_str)
            frame.auto_attributes.set_id(id_)

        label = normalize_whitespace(heading_str)
        state.add_implicit_heading_reference(label, id_)

        state.close_previous_section(frame, ctx)

        return Heading(
            attributes=frame.attributes.build(),
            auto_attributes=frame.auto_attributes.build(),
            pos=ctx.calc_container_pos(frame, event),
            level=frame.level,
            children=frame.pop_inline_children()
        )