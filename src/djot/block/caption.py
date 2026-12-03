from dataclasses import dataclass
from typing import List

from djot.lex import (
    Cursor,
    parse_caption_token,
)
from djot.event import (
    BlockContainer,
    Event,
)
from djot.common import Range

from .container import ContainerCap
from .frame import (
    BlockFrame,
    OpenStatus,
    BlockRule,
    OpenResult,
    ContinueResult,
    FrameAction,
    ParsingContext,
)



@dataclass
class CaptionRule(BlockRule):
    """
    Attach a caption to a table usiing ^.
    It can contain inline formatting, and can extend over multiple lines,
    providing they are indented relative to the ^
    """

    kind: ContainerCap = ContainerCap.BLOCK
    accepts_content: ContainerCap = ContainerCap.INLINE

    def try_open(self, cursor: Cursor) -> OpenResult:
        start_pos = cursor.pos
        token_len = parse_caption_token(cursor, start_pos)
        if not token_len:
            return OpenResult.not_matched()
        
        first_char_pos = start_pos + token_len

        container = BlockFrame(
            rule=self,
            start_pos=start_pos,
            closing_boundary=Range(cursor.line_end, cursor.line_end)
        )
        
        event = Event.enter(
            kind=BlockContainer.CAPTION,
            span=cursor.new_span(first_char_pos, first_char_pos), # ^ is ignored. Start from first non-space char.
        ) 

        cursor.advance_pos(first_char_pos)
        return OpenResult(
            status=OpenStatus.MATCHED,
            frame=container,
            events=[event],
        )

    def on_continue(
        self,
        frame: BlockFrame,
        ctx: ParsingContext
    ) -> ContinueResult:
        # Check if the line is indented.
        if ctx.cursor.is_whitespace(ctx.cursor.pos):
            return ContinueResult(
                frame_action=FrameAction.IMPLICIT_CLOSE,
            )

        frame.update_closing_boundary(
            ctx.cursor.line_end,
            ctx.cursor.line_end,
        )
        return ContinueResult(
            frame_action=FrameAction.PRESERVE,
        )

    def on_close(
        self, 
        frame: BlockFrame, 
        ctx: ParsingContext,
    ) -> List[Event]:
        assert frame.closing_boundary is not None
        assert frame.inline_parser is not None
        
        events = list(frame.inline_parser.iter_merged_events())

        events.append(
            Event.exit(
                kind=BlockContainer.CAPTION,
                span=ctx.cursor.new_span(
                    start=frame.closing_boundary.end,
                    end=frame.closing_boundary.end,
                )
            )
        )

        return events
        