from typing import Optional

from djot.ast import (
    AstNode,
    Image,
    Link,
    Reference,
    Url,
    Email,
)
from djot.event import (
    Event,
    InlineContainer,
    BlockContainer,
    InlineLeaf,
    EventKind,
)
from djot.common.string import (
    normalize_whitespace
)

from .frame import (
    Frame,
    ReferenceDefintionFrame,
)
from .state import BuildingState, DocumentContext
from .handler import Handler
from .normalize import replace_newline

# LINK_TEXT and IMAGE_TEXT
class LinkTextHandler(Handler):
    """
    [My link text](http://example.com)
    [My link text][http://example.com]

    +LINK_TEXT
        STR
    -LINK_TEXT
    +REFERENCE
        STR
    -REFERENCE
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.LINK_TEXT
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        # Do nothing when link text ends.
        return None

# InlineContainer.IMAGE_TEXT
class ImageTextHandler(Handler):
    """
    ![picture of a cat][cat.jpg]
    ![beautiful skyline](clouds.jpg)

    IMAGE_MARKER
    +IMAGE_TEXT
        STR
    -IMAGE_TEXT
    +DESTINATION
        STR
    -DESTINATION

    IMAGE_MARKER
    +IMAGE_TEXT
        STR
    -IMAGE_TEXT
    +REFERENCE
        STR
    -REFERENCE
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.IMAGE_TEXT
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return Frame(
            kind=event.kind,
            start_pos=event.startpos,
        )
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        # Do nothing when link text ends.
        return None

# InlineContainer.DESTINATION
class DestHandler(Handler):
    """
    The second part of explicit link:

    [My link text](http://example.com)
    ![beautiful skyline](clouds.jpg)
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.DESTINATION
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        state.switch_to_literal()
        return None

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        pos = ctx.calc_pos(
            frame.start_pos,
            event.endpos
        )
        dest = frame.accumulated_text

        state.switch_to_normal()

        match frame.kind:
            case InlineContainer.IMAGE_TEXT:
                return Image(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_inline_children(),
                    destination=dest,
                    reference=None
                )
            case InlineContainer.LINK_TEXT:
                return Link(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_inline_children(),
                    destination=dest,
                    reference=None,
                )

        return None

# InlineContainer.REFERENCE
class ReferenceHandler(Handler):
    """
    The second part of reference link:

    [My link text][foo bar]
    ![picture of a cat][cat]
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.REFERENCE
    
    # [My link text][foo bar]
    # ![picture of a cat][cat]
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        state.switch_to_literal()
        return None

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        pos = ctx.calc_pos(
            frame.start_pos,
            event.endpos
        )

        ref = frame.accumulated_text
        if not ref:
            ref = frame.get_children_text()

        match frame.kind:
            case InlineContainer.IMAGE_TEXT:
                return Image(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_inline_children(),
                    destination=None,
                    reference=normalize_whitespace(ref),
                )
            case InlineContainer.LINK_TEXT:
                return Link(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_inline_children(),
                    destination=None,
                    reference=normalize_whitespace(ref)
                )

        return None

class RefDefHandler(Handler):
    """
    The definition of a reference link:
    
    [foo]: bar\n baz\n

    +REFERENCE_DEFINITION
        REFERENCE_KEY
        REFERENCE_VALUE
        REFERENCE_VALUE
    -REFERENCE_DEFINITION
    """
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.REFERENCE_DEFINITION

    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return ReferenceDefintionFrame(
            kind=self.event_kind,
            start_pos=event.startpos,
        )
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Optional[AstNode]:
        frame = state.pop_frame()

        assert isinstance(frame, ReferenceDefintionFrame)

        pos = ctx.calc_pos(
            frame.start_pos,
            event.endpos,
        )

        label = normalize_whitespace(frame.key)

        if not label:
            return None

        state.add_reference(Reference(
            attributes=frame.attributes.build(),
            pos=pos,
            label=label,
            destination=frame.value
        ))

        return None


class ReferenceKeyHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.REFERENCE_KEY
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        pframe = state.top_frame
        assert isinstance(pframe, ReferenceDefintionFrame)
        key = ctx.get_text(event.startpos+1, event.endpos)
        pframe.set_key(key)


class ReferenceValueHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.REFERENCE_VALUE
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        pframe = state.top_frame
        assert isinstance(pframe, ReferenceDefintionFrame)
        val = ctx.get_text(event.startpos, event.endpos+1)
        pframe.set_val(val)

# InlineContainer.URL
class AutoUrlHandler(Handler):
    """
    <https://pandoc.org/lua-filters>
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.URL
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        state.switch_to_literal()
        return super().on_enter(state, ctx, event)

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        pos = ctx.calc_container_pos(frame, event)
        text = replace_newline(frame.accumulated_text)
        state.switch_to_normal()

        return Url(
            attributes=frame.attributes.build(),
            pos=pos,
            text=text
        )

# InlineContainer.EMAIL
class AutoEmailHandler(Handler):
    """
    <me@example.com>
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.EMAIL
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        state.switch_to_literal()
        return Frame(
            kind=event.kind,
            start_pos=event.startpos
        )

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        pos = ctx.calc_pos(
            frame.start_pos,
            event.endpos
        )
        text = replace_newline(frame.accumulated_text)
        state.switch_to_normal()

        return Email(
            attributes=frame.attributes.build(),
            pos=pos,
            text=text
        )