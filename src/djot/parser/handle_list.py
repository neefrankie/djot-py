from djot.ast import (
    AstNode,
    DefinitionList,
    TaskList,
    BulletList,
    OrderedList,
    Para,
    Term,
    Definition,
    DefinitionListItem,
    TaskListItem,
    ListItem,
    OLStyle,
)
from djot.common import (
    Pos,
    parse_ordered_number,
    UnorderedListStyle,
    TaskListStyle,
    DefinitionListStyle,
    OrderedListStyle,
)
from djot.event import (
    Event,
    ListPayload,
    CheckboxPayload,
    EventKind,
    BlockContainer,
    InlineLeaf,
    BlockLeaf,
)
from djot.logger import logger

from .state import (
    BuildingState,
    DocumentContext
)
from .handler import Handler
from .frame import (
    Frame,
    ListFrame,
    ListItemFrame,
)

# BlockContainer.LIST
class ListHandler(Handler):
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.LIST
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        assert isinstance(event.payload, ListPayload)

        frame = ListFrame(
            kind=event.kind,
            start_pos=event.startpos,
            style=event.payload.style,
        )

        state.list_depth += 1
        return frame

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        list_frame = state.pop_frame()
        assert isinstance(list_frame, ListFrame)

        pos = ctx.calc_container_pos(list_frame, event)

        node = self._create_list_node(list_frame, pos)
        state.list_depth -= 1
        return node

    def _create_list_node(
        self,
        frame: ListFrame,
        pos: Pos | None,
    ) -> AstNode:

        # In djot.js, it called a function `tightenContainerEnd(node);`.
        # The author might be trying to fix indeterministic cursor problem
        # generated during the event parsing pahse.

        match frame.style:
            case DefinitionListStyle():
                return DefinitionList(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_def_list_items()
                )

            case TaskListStyle():
                return TaskList(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_task_list_items(),
                    loose=frame.is_loose(),
                )

            case UnorderedListStyle():
                return BulletList(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_list_item(),
                    loose=frame.is_loose(),
                    style=frame.style.bullet
                )

            case OrderedListStyle():

                list_start = parse_ordered_number(
                    frame.first_marker,
                    frame.style.ordinal,
                )
                return OrderedList(
                    attributes=frame.attributes.build(),
                    pos=pos,
                    children=frame.pop_list_item(),
                    loose=frame.is_loose(),
                    style=OLStyle(
                        ordinal=frame.style.ordinal,
                        delimiter=frame.style.delimiter,
                    ),
                    start=list_start
                )
            case _:
                raise NotImplementedError(f'Unsupported list style: {frame.style}')


# BlockContainer.LIST_ITEM
class ListItemHandler(Handler):
    """
    (iv) four
     
     - sub
        
       two

    +LIST
        +LIST_ITEM
            +PARA
                STR: 'four'
            -PARA
            BLANKLINE
            +LIST
                +LIST_ITEM
                    +PARA
                        STR: 'sub'
                    -PARA
                    BLANKLINE
                    +PARA
                        STR: 'two'
                    -PARA
                -LIST_ITEM
            -LIST
        -LIST_ITEM
    -LIST
    """
    @property
    def event_kind(self) -> EventKind:
        return BlockContainer.LIST_ITEM
    
    def on_enter(self, state: BuildingState, ctx: DocumentContext, event: Event) -> Frame | None:
        logger.debug(f'🍄 ListItemHandler.on_enter: {event}')
        assert isinstance(event.payload, ListPayload)

        list_frame = state.top_frame # parent list
        assert isinstance(list_frame, ListFrame)
        
        list_frame.intersect(
            style=event.payload.style,
            marker=ctx.get_leaf_text(event)
        )

        frame = ListItemFrame(
            kind=event.kind,
            start_pos=event.startpos,
            is_definition=isinstance(event.payload.style, DefinitionListStyle),
        )
        return frame

    def on_exit(self, state: BuildingState, ctx: DocumentContext, event: Event) -> AstNode | None:
        item_frame = state.pop_frame()
        logger.debug(f'🍄 ListItemHandler.on_exit: {item_frame}')
        assert isinstance(item_frame, ListItemFrame)

        pos = ctx.calc_container_pos(item_frame, event)

        # Defintion list does not have tight/loose state.
        if item_frame.is_definition:
            return self._create_definition_item(item_frame, pos)

        if item_frame.has_blank_line:
            # After list item frame is popped,
            # current frame is list.
            pframe = state.top_frame
            if isinstance(pframe, ListFrame):
                pframe.bubble_item_bankline()

        if item_frame.checkbox:
            return TaskListItem(
                checkbox=item_frame.checkbox,
                attributes=item_frame.attributes.build(),
                pos=pos,
                children=item_frame.pop_block_children(),
            )

        return ListItem(
            attributes=item_frame.attributes.build(),
            pos=pos,
            children=item_frame.pop_block_children(),
        )

    def _create_definition_item(self, frame: ListItemFrame, pos: Pos | None) -> DefinitionListItem:
        """
        : orange

            A citrus fruit.

        +LIST
            +LIST_ITEM
                +PARA (ignored)
                    STR: 'orange'
                -PARA
                BLANKLINE (ignored)
                +PARA
                    STR: 'A citrus fruit.'
                -PARA
            -LIST_ITEM
        -LIST

        DefinitionList
            DefinitionListItem
                Term + Defintion
            DefinitionListItem
                Term + Defintion
        """
        if frame.children and isinstance(frame.children[0], Para):
            term = Term(
                children=frame.children[0].children
            )
            definition = Definition(
                children=frame.pop_block_children(1)
            )
            return DefinitionListItem(
                attributes=frame.attributes.build(),
                pos=pos,
                term=term,
                definition=definition
            )

        # There is not term.
        term = Term(
            children=[]
        )

        definition = Definition(
            children=frame.pop_block_children(),
        )

        return DefinitionListItem(
            attributes=frame.attributes.build(),
            pos=pos,
            term=term,
            definition=definition,
        )



# InlineLeaf.CHECKBOX
class CheckboxHandler(Handler):
    """
    - [X]

    +LIST_ITEM
    CHECKBOX
    """
    @property
    def event_kind(self) -> EventKind:
        return InlineLeaf.CHECKBOX
    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        if isinstance(event.payload, CheckboxPayload):
            pframe = state.top_frame
            assert isinstance(pframe, ListItemFrame)
            pframe.set_checkbox(event.payload.checked)

class BlanklineHandler(Handler):
    """
    Loose List
    
    - apple

    - banana

    +LIST
        +LIST_ITEM
            +PARA
                STR
            -PARA
            BLANKLINE
        -LIST_TEM
        +LIST_ITEM
            +PARA
                STR
            -PARA
        -LIST_ITEM
    -LIST

    In such case, when blankline appears,
    top frame is a LIST.

    - apple

        - banana

        - cherry

    +LIST
        +LIST_ITEM
            +PARA
                STR
            -PARA
            BLANKLINE
            +LIST
                +LIST_ITEM
                    +PARA
                        STR
                    -PARA
                    BLANKLINE
                -LIST_ITEM
                +LIST_ITEM
                    +PARA
                        STR
                    -PARA
                -LIST_ITEM
            -LIST
        -LIST_ITEM
    -LIST
    
    """
    @property
    def event_kind(self) -> EventKind:
        return BlockLeaf.BLANKLINE

    
    def handle_leaf(self, state: BuildingState, ctx: DocumentContext, event: Event):
        # Attributes must come right before a block, so we
        # reset them on blank lines.
        state.block_attributes.reset

        top_frame = state.top_frame

        match top_frame:
            case ListFrame():
                top_frame.set_blankline()
            case ListItemFrame():
                top_frame.set_blankline()
            case _:
                pass