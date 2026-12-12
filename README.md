# djot-py

A Python library for parsing the light markup format [djot](https://github.com/jgm/djot).

This implementation is based on and modified from [djot.js](https://github.com/jgm/djot.js).

## Usage

```bash
pip install djot-py
```

## API

```python
from djot import Djot

djot = Djot()
output = djot.render("hello *world*\n\nfoo")
```

By default it renders to HTML.

There are other renderers:

- `DjotRenderer`
- `MarkdownRenderer`

```python
djot = Djot(renderer=MarkdownRenderer())
output = djot.render("hello *world*\n\nfoo")
```

If you needs more custimization, you should take these steps:

- Parse source text into an events.
- Build an AST from events.
- Render AST to formats needed.

### Events API

```python
from djot import EventParser, parse_events

text = "hello *world*\n\nfoo"

parser = EventParser(text)

# The parse method returns an iterator of events.
for event in parser.parse():
    print(event)

# Or equivalent:
events, source = parse_events(text)
```

### AST API

To parse text into an AST, call `parse`:

```python
from djot import parse

ast = parse("hi there\nfriend\n\nnew para")
```

Or you can build an AST from events:

```python
from djot import EventParser, ASTBuilder

text = "hello *world*\n\nfoo"

events = EventParser(text).parse()

builder = ASTBuilder()
ast = builder.build(events)
```

If you need to inspect the AST, import the AST node:

```python
from djot import (
    AstNode,
    Para,
    Doc,
    # ...
)
```

There's a `Visitor` interface for traversing the AST:

```python
from djot import Visitor

@dataclass
class MyContext:
    pass

class MyVisitor(Visitor[MyContext, str]):
    def doc(self, node: Doc, ctx: MyContext) -> str:
        pass
    # and all the rest node types should be implemented.
```

There's a simpler function to walk the AST:

```python
from djot import walk

for node in walk(ast):
    pass
```

### Renderers

To render AST, use any of the built-in renderers:

```python
from djot import (
    HTMLRenderer,
    DjotRenderer,
    MarkdownRenderer
)

html = HTMLRenderer().render(ast)

djot = DjotRenderer().render(ast)

markdown = MarkdownRenderer().render(ast)
```

More renderers will be added in the future.


## Differences from Djot.js

- Support for comment is deliberately dropped.

## TODO for new syntax

### Blockquote

Markdown style blockquote is unsual. It is prefix-based block element, different from other tokens.
How about a new syntax specific to blockquote:

```djot
>>> source="Source" author="Author"
This is a blockquote.
>>>
```



