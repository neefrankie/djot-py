# djot-py

A Python library for parsing the light markup format [djot](https://github.com/jgm/djot).

This implementation is based on and modified from [djot.js](https://github.com/jgm/djot.js).

## Usage

```bash
pip install djot-py
```

## API

To parse text into an AST, call `parse`:

```python
from djot import parse, render_html

ast = parse("hi there\nfriend\n\nnew para")
output = render_html(ast)
```

### Parse text into events

```python
from djot import EventParser

text = "hello *world*\n\nfoo"

parser = EventParser(text)

# The parse method returns an iterator of events.
for event in parser.parse():
    print(event)
```

### Parse events into AST

```python
from djot import EventParser, ASTBuilder

text = "hello *world*\n\nfoo"

parser = EventParser(text)

builder = ASTBuilder()
ast = builder.build(parser.source_text, parser.parse())
```

Or use the `parse` function in one-shot:

```python
from djot import parse

ast = parse(text)
```

### Render

There are 3 rederers currently:

- HTML renderer
- Djot renderer formats the source file.
- Markdown renderder

```python
from djot import render_html, render_djot, render_markdown, parse

text = "hello *world*\n\nfoo"
ast = parse(text)

html = render_html(ast)
djot = render_djot(ast)
markdown = render_markdown(ast)
```

Note: markdown renderer is lossy. Block attributes are not preserved.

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



