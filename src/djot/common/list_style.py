from enum import Enum, StrEnum, auto
from dataclasses import dataclass
from typing import List, NamedTuple

class BulletKind(StrEnum):
    PLUS = '+'
    DASH = '-'
    STAR = '*'

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f'BulletKind({self.name})'

class UnorderedListStyle(NamedTuple):
    bullet: BulletKind

class CheckboxKind(StrEnum):
    EMPTY = ' '
    LOWER_X = 'x'
    UPPER_X = 'X'

class TaskListStyle(NamedTuple):
    bullet: BulletKind
    checkbox: CheckboxKind

    def __str__(self) -> str:
        return f'{self.bullet.value} [{self.checkbox.value}]'
    
class OrdinalKind(StrEnum):
    DECIMAL = '1'    # 1, 2, 3
    ROMAN_LOWER = 'i'  # i, ii, iii
    ROMAN_UPPER = 'I'  # I, II, III
    ALPHA_LOWER = 'a'  # a, b, c
    ALPHA_UPPER = 'A'  # A, B, C

    def __str__(self) -> str:
            return self.value
    
    def __repr__(self) -> str:
        return f'OrdinalKind({self.name})'

class OrderedListDelimiter(StrEnum):
    PERIOD = '.'     # '1.'
    PAREN = ')'      # '1)'
    TWO_PARENS = '()' # '(1)'

    def __str__(self) -> str:
                return self.value
        
    def __repr__(self) -> str:
        return f'DelimiterKind({self.name})'

class OrderedListStyle(NamedTuple):
    ordinal: OrdinalKind
    delimiter: OrderedListDelimiter

    def __str__(self) -> str:
        ordinal = self.ordinal.value
        match self.delimiter:
            case OrderedListDelimiter.PERIOD:
                return f'{ordinal}.'
            case OrderedListDelimiter.PAREN:
                return f'{ordinal})'
            case OrderedListDelimiter.TWO_PARENS:
                return f'({ordinal})'


class ListKind(Enum):
    UNORDERED = auto()
    TASK = auto()
    DEFINITION = auto() # data definition item has no data attached.
    ORDERED = auto()


@dataclass(frozen=True, slots=True)
class ListStyle:
    list_type: ListKind
    unordered: BulletKind | None = None
    task: TaskListStyle | None = None
    ordered: OrderedListStyle | None = None

    @classmethod
    def new_defition(cls) -> 'ListStyle':
        return ListStyle(
            list_type=ListKind.DEFINITION,
        )

    @classmethod
    def new_bullet(cls, marker: str) -> 'ListStyle':
        return cls(
            list_type=ListKind.UNORDERED,
            unordered=BulletKind(marker),
        )

    @classmethod
    def new_task(cls, marker: str, checker: str) -> 'ListStyle':
        return cls(
            list_type=ListKind.TASK,
            task=TaskListStyle(
                bullet=BulletKind(marker),
                checkbox=CheckboxKind(checker),
            ),
        )

    @classmethod
    def new_ordered(cls, ordinal: OrdinalKind, delimiter: str) -> 'ListStyle':
        return cls(
            list_type=ListKind.ORDERED,
            ordered=OrderedListStyle(ordinal, OrderedListDelimiter(delimiter)),
        )

    @property
    def is_task(self) -> bool:
        return self.list_type == ListKind.TASK

    @property
    def is_definition(self) -> bool:
        return self.list_type == ListKind.DEFINITION

    @property
    def is_bullet(self) -> bool:
        return self.list_type == ListKind.UNORDERED

    def __repr__(self) -> str:
        return f'ListStyle(list_type={self.list_type!r}, bullet={self.unordered!r}, task={self.task!r}, ordered={self.ordered!r})'

    def __str__(self) -> str:
        match self.list_type:
            case ListKind.UNORDERED:
                assert self.unordered is not None
                return self.unordered.value
            case ListKind.TASK:
                assert self.task is not None
                return str(self.task)
            case ListKind.DEFINITION:
                return ':'
            case ListKind.ORDERED:
                assert self.ordered is not None
                return str(self.ordered)

def intersect_list_styles(
    current: List[ListStyle],
    incoming: List[ListStyle],
) -> List[ListStyle]:
    incoming_set = set(incoming)
    return [item for item in current if item in incoming_set]