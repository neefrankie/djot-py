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
    SectionFrame,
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
        heading_frame = state.pop_frame()
        assert isinstance(heading_frame, HeadingFrame)

        # Get id if set, or generate one.
        heading_str = heading_frame.get_children_text()
        id_ = heading_frame.get_id()
        if not id_:
            id_ = state.unique_identifiers.generate(heading_str)
            heading_frame.set_auto_id(id_)

        # Add id to global references.
        label = normalize_whitespace(heading_str)
        state.add_implicit_heading_reference(label, id_)

        ok = state.close_previous_section(heading_frame, ctx)

        if ok:
            # If parent frame is section.
            section_frame = SectionFrame(
                start_pos=heading_frame.start_pos,
                heading_level=heading_frame.level,
            )
            if 'id' in heading_frame.auto_attributes:
                heading_frame.auto_attributes.transfer_to(section_frame.auto_attributes)

            if 'id' in heading_frame.attributes:
                heading_frame.attributes.transfer_to(section_frame.attributes)

            state.push_frame(section_frame)

        return Heading(
            attributes=heading_frame.attributes.build(),
            auto_attributes=heading_frame.auto_attributes.build(),
            pos=ctx.calc_container_pos(heading_frame, event),
            level=heading_frame.level,
            children=heading_frame.pop_inline_children()
        )