import copy
from dataclasses import dataclass
from typing import List

from djot.lex import (
    Cursor,
    parse_opening_div,
    parse_closing_div
)
from djot.event import (
    BlockContainer,
    Event,
    InlineLeaf,
)
from djot.logger import logger

from .container import ContainerCap
from .frame import (
    BlockFrame,
    OpenStatus,
    BlockRule,
    OpenResult,
    ContinueResult,
    FrameAction,
    LineAction,
    ParsingContext,
)



@dataclass
class FencedDivRule(BlockRule):
    """
    A div begins with a line of three or more colons,
    optionally followed by white space and a class name
    (but nothing else).
    It ends with a line of consecutive colons at least
    as long as the opening fence, or with the end of the document
    or containing block.
    The contents of a div are interpreted as block-level content.

    ::: waning
    Here is a paragraph.

    And here is another.
    :::
    """

    kind: ContainerCap = ContainerCap.BLOCK
    accepts_content: ContainerCap = ContainerCap.BLOCK

    def try_open(self, cursor: Cursor) -> OpenResult:

        # Find at least 3 colons, following by optional space.
        token = parse_opening_div(cursor, cursor.pos)

        if token is None:
            return OpenResult.not_matched()

        container = BlockFrame(
            rule=self,
            start_pos=cursor.pos,
            div_colon=token.colons
        )

        events: List[Event] = [
            Event.enter(
                copy.copy(token.colon_span),
                kind=BlockContainer.DIV
            ) # :::
        ]

        if token.name_span is not None:
            events.append(
                Event.leaf(
                    kind=InlineLeaf.DIV_NAME,
                    span=copy.copy(token.name_span)
                )
            )

        cursor.advance_pos(cursor.line_end) # after \n

        return OpenResult(
            status=OpenStatus.MATCH_AND_CONSUMED,
            events=events,
            frame=container,
        )

    def on_continue(
        self,
        frame: BlockFrame,
        ctx: ParsingContext
    ) -> ContinueResult:
        # If ::: is inside a clode block.
        # isinstance(container.rule, CodeBlockRule) is not the corret way
        # if you follow the djot.js implementation.
        # In djot.js, the receiver and parameter might be different containers.
        # Here the archetecture has fixed this language-specific issue:
        # the passed in `container` is always used for fenced div.
        # What we are actaully trying to figure out is if current container
        # is fenced div, and it contains a deeper container code block,
        # current container find a ::: symbol, it should yield to code block.
        if ctx.is_covered:
            return ContinueResult(
                frame_action=FrameAction.PRESERVE,
            ) # see #109

        # Now you do not have code block as innner node.
        # Go ahead as usual.

        # If ending ::: is not found, go to deeper nodes.
        # This is contray to elements without closing syntax,
        # which fails to continue as soon as the match fails.
        # Here, it the match failed, it means we havn't found
        # any closing markup for current fenced div.
        # So we should yield to inner nodes.

        if not frame.div_colon:
            return ContinueResult(
                frame_action=FrameAction.PRESERVE,
            )
        
        start_pos = ctx.cursor.pos
        span = parse_closing_div(
            ctx.cursor,
            pos=start_pos, 
            borders=frame.div_colon
        )
        
        if span is None:
            return ContinueResult(
                frame_action=FrameAction.PRESERVE,
            )


        # Why do we save the ending symbol span?
        # Because here we should actually signal that the fence div is closed!
        # However, in original djot.js implementation, it always delegate
        # to the close method for cleanup.
        
        frame.update_closing_boundary(
            span.start,
            span.end
        )
        
        ctx.cursor.advance_pos(ctx.cursor.line_end) # \n
        return ContinueResult(
            frame_action=FrameAction.EXPLICIT_CLOSE,
            line_action=LineAction.CONSUMED,
            # To have blankline event, change this to PROCEED.
            # However, I'm not sure which approach is better.
        )
    """
    Extra blankline in fenced div

    In the test file block.spec.ts, there is an extra event `{ startpos: 24, endpos: 24, annot: "blankline" }` on line 246.
    It is the position of newline char after ending colon:

    ```djot
    ::: warning

    ::: <- Here
    ```

    In my view it should not be treated as a blankline.
    This newline is undefined in Djot syntax.

    Let's figure out why there is a trailing blankline.
    When djot.js sees the ending `:::`, its continue method returns
    `false`, and set cursor to `\r` if it exists, otherwise `\n`.
    So the check continuations loops stops before this container.
    When it comes to open stage, no rule works for current cursor
    position which is the the return or newline char.
    Since it is not lazy content, the container is closed.
    Then it falls into `tip.content === ContentType.Block` and `isBlank`
    branch, which creates a blankline event for the trailing return or newline char.

    A improved approach should close the container at checking continuations step and jump to next line directly.
    Fenced div is a explicitly closed element. There's no neeed to let it falltrough.
    """


    def on_close(
        self,
        frame: BlockFrame, 
        ctx: ParsingContext,
    ) -> List[Event]:
        if frame.closing_boundary:
            return [
                Event.exit(
                    kind=BlockContainer.DIV,
                    span=ctx.cursor.new_span(
                        frame.closing_boundary.start,
                        frame.closing_boundary.end
                    )
                )
            ]

        logger.debug(f'Unclosed div at {ctx.cursor.pos}')

        return [
            Event.exit(
                kind=BlockContainer.DIV,
                span=ctx.cursor.new_span(ctx.cursor.pos, ctx.cursor.pos)
            )
        ]

