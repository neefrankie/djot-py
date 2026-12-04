from abc import ABC, abstractmethod
from enum import StrEnum
from dataclasses import dataclass
from typing import List

class BulletKind(StrEnum):
    PLUS = '+'
    DASH = '-'
    STAR = '*'

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f'BulletKind({self.name})'

class CheckboxKind(StrEnum):
    EMPTY = ' '
    LOWER_X = 'x'
    UPPER_X = 'X'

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
        return f'OrderedListDelimiter({self.name})'

class BaseListStyle(ABC):
    @abstractmethod
    def intersect(self, other: 'BaseListStyle') -> bool:
        pass

@dataclass(slots=True)
class UnorderedListStyle(BaseListStyle):
    bullet: BulletKind

    def intersect(self, other: 'BaseListStyle') -> bool:
        if isinstance(other, UnorderedListStyle):
            return self.bullet == other.bullet
        return False

    @classmethod
    def new(cls, marker: str) -> 'UnorderedListStyle':
        return cls(bullet=BulletKind(marker))

@dataclass(slots=True)
class TaskListStyle(BaseListStyle):
    bullet: BulletKind
    checkbox: CheckboxKind

    def intersect(self, other: 'BaseListStyle') -> bool:
        if isinstance(other, TaskListStyle):
            return self.bullet == other.bullet
        return False

    @classmethod
    def new(cls, marker: str, checker: str) -> 'TaskListStyle':
        return cls(bullet=BulletKind(marker), checkbox=CheckboxKind(checker))

@dataclass(slots=True)
class DefinitionListStyle(BaseListStyle):

    def intersect(self, other: 'BaseListStyle') -> bool:
        return isinstance(other, DefinitionListStyle)

@dataclass(slots=True)
class OrderedListStyle(BaseListStyle):
    ordinals: List[OrdinalKind]
    delimiter: OrderedListDelimiter

    @property
    def ordinal(self) -> OrdinalKind:
        return self.ordinals[0]

    def intersect(self, other: 'BaseListStyle') -> bool:
        if not isinstance(other, OrderedListStyle):
            return False

        if self.delimiter != other.delimiter:
            return False

        incoming_set = set(other.ordinals)
        common = [item for item in self.ordinals if item in incoming_set]
        if not common:
            return False

        self.ordinals = common
        return True

    @classmethod
    def new(cls, ordinals: str, delimiter: str) -> 'OrderedListStyle':
        return cls(
            ordinals=[
                OrdinalKind(ch)
                for ch in ordinals
            ],
            delimiter=OrderedListDelimiter(delimiter),
        )




