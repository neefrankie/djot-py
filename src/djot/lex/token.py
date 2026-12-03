from dataclasses import dataclass
from typing import List

from djot.common import Range
from djot.common import ListStyle


@dataclass(slots=True, frozen=True)
class ListMarkerToken:
    start: int
    end: int # the full range includes trailing whitespace: '- ', or '(1) ' or '- [ ] '
    marker: str
    styles: List[ListStyle]
    item_span: Range # '-', '(1)', '1)', '1.'
    checkbox_span: Range | None = None # [ ], [x], [X]
