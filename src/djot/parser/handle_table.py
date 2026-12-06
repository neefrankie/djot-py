from djot.ast import (
    AstNode,
    Table,
    Row,
    Cell,
)
from djot.event import (
    Event,
    TablePayload,
    EventKind,
    BlockContainer,
    InlineLeaf,
    InlineContainer,
)
from djot.common import Alignment

from .state import (
    BuildingState,
    DocumentContext,
)
from .handler import Handler
from .frame import (
    Frame,
    TableFrame,
    RowFrame,
)

# BlockContainer.TABLE
class TableHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.TABLE
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return TableFrame(
            kind=event.kind,
            start_pos=event.startpos,
        )

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame()
        pos = ctx.calc_container_pos(frame, event)

        return Table(
            attributes=frame.attributes.build(),
            pos=pos,
            children=frame.pop_row_children(),
        )

# BlockContainer.TABLE_ROW
class TableRowHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.TABLE_ROW
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        return RowFrame(
            kind=event.kind,
            start_pos=event.startpos,
        )

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame() # a row frame.
        assert isinstance(frame, RowFrame)

        pos = ctx.calc_container_pos(frame, event)

        pframe = state.top_frame
        assert isinstance(pframe, TableFrame)

        if frame.cell_aligns: # A separator line
            # When a separator frame is finished,
            # transfer the alignemnt information to the parent frame.
            pframe.bubble_aligns(frame.cell_aligns)
            return None

        cells = frame.pop_cell_children()
        # Pass alignment from parent table to cells.
        pframe.propagate_aligns(cells)

        return Row(
            attributes=frame.attributes.build(),
            pos=pos,
            children=cells,
            head=False,
        )
                
# InlineLeaf.TABLE_SEPARATOR
class TableSeparatorHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.TABLE_SEPARATOR
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        """Save separator alignment to row frame.
        Default handler append leaf to parent frame's children.
        Howevern, a seprator row is not a table row.
        
        The events looks like:

        +TABLE_ROW
            TABLE_SEPARATOR
            ...
        -TABLE_ROW

        It first create a row frame on stack.
        Then upon each separator event, the alignment
        is push to the top frame.
        When the row is ready to exit, the alignments
        are transfered to parent frame, which should be a table.
        """
        assert isinstance(event.payload, TablePayload)
        pframe = state.top_frame
        assert isinstance(pframe, RowFrame)
        pframe.add_alignment(event.payload.alignment)


class TableCellHandler(Handler):
    """
    +TABLE_ROW
        +TABLE_CELL
            INLINE
        -TABLE_CELL
    -TABLE_ROW
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineContainer.TABLE_CELL
    
    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        frame = state.pop_frame() # row frame
        pos = ctx.calc_container_pos(frame, event)

        return Cell(
            attributes=frame.attributes.build(),
            pos=pos,
            children=frame.pop_inline_children(),
            head=False,
            align=Alignment.DEFAULT
        )
