from abc import ABC, abstractmethod

from djot.ast import (
    Doc,
)


class BaseRenderer(ABC):

    @abstractmethod
    def render(self, doc: Doc) -> str:
        pass
