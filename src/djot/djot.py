from typing import cast

from .block import EventParser
from .parser import ASTBuilder
from .renderer import (
    BaseRenderer,
    HTMLRenderer,
)
from .ast import Doc

class Djot:

    def __init__(
        self,
        renderer: BaseRenderer | None = None,
        source_location: bool = False
    ):

        self.ast_builder = ASTBuilder(source_location)
        if renderer is None:
            renderer = HTMLRenderer()

        self.renderer = renderer

    def parse(self, source: str) -> Doc:
        event_parser = EventParser(source)
        events = event_parser.parse()
        doc = self.ast_builder.build(event_parser.source_text, events)

        return doc

    def render(self, source: str) -> str:
        doc = self.parse(source)
        return self.render_node(doc)

    def render_node(self, node: Doc) -> str:
        return self.renderer.render(node)

