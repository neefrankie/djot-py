from enum import Enum, auto
from typing import NamedTuple

from djot.common import (
    OrdinalKind,
    OrderedListDelimiter,
)

class CaptionKind(Enum):
    TABLE = auto()
    FIGURE = auto()

class CheckboxStatus(Enum):
    CHECKED = 0
    UNCHECKED = 1

class OLStyle(NamedTuple):
    ordinal: OrdinalKind
    delimiter: OrderedListDelimiter

class SmartPunctType(Enum):
    LEFT_SINGLE_QUOTE = 0
    RIGHT_SINGLE_QUOTE = 1
    LEFT_DOUBLE_QUOTE = 2
    RIGHT_DOUBLE_QUOTE = 3
    ELLIPSES = 4
    EM_DASH = 5
    EN_DASH = 6