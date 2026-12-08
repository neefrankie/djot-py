import re
from typing import List
import unittest

from djot.common import (
    OrdinalKind,
    OrderedListDelimiter,
    BulletKind,
    Alignment,
)
from djot.renderer import render_djot
from djot.parser import parse, render_ast
from djot.ast import (
    Doc,
    BlockNode,
    Para,
    Str,
    BlockQuote,
    Footnote,
    FootnoteReference,
    OrderedList,
    ListItem,
    BulletList,
    Heading,
    Table,
    Row,
    Cell,
    OLStyle,
    Link,
)

CICERO = "Sed ut perspiciatis unde omnis iste natus error sit voluptatem accusantium doloremque laudantium, totam rem aperiam, eaque ipsa quae ab illo inventore veritatis superlongunbreakablewordthatwontfitononeline."

README = """
# djot.js

A library and command-line tool for parsing and
rendering the light markup format [djot](https://djot.net).
""".lstrip()

def mkdoc(children: List[BlockNode]) -> Doc:
    return Doc(
        children=children,
        references={},
        auto_references={},
        footnotes={},
    )

def mklist(style: OLStyle) -> Doc:
    return mkdoc([
        OrderedList(
            style=style,
            start=26,
            loose=False,
            children=[
                ListItem(
                    children=[
                        Para(
                            children=[Str(text="hi")]
                        )
                    ]
                )
            ]
        )
    ])

class TestDjotRenderer(unittest.TestCase):

    

    def test_break_lines(self):

        cicero1 = mkdoc([
            Para(
                children=[
                    Str(text=CICERO)
                ]
            )
        ])
        
        expected = """
Sed ut perspiciatis unde omnis
iste natus error sit
voluptatem accusantium
doloremque laudantium, totam
rem aperiam, eaque ipsa quae
ab illo inventore veritatis
superlongunbreakablewordthatwontfitononeline.
""".lstrip()

        actual = render_djot(cicero1, wrap_width=30)

        self.assertEqual(actual, expected)

    def test_block_quote(self):
        cicero2 = mkdoc([
            Para(
                children=[
                    Str(text="Quoth Cicero:")
                ]
            ),
            BlockQuote(
                children=[
                    Para(
                        children=[
                            Str(text=CICERO)
                        ]
                    ),
                    Para(
                        children=[
                            Str(text=CICERO)
                        ]
                    )
                ]
            ),
            Para(
                children=[
                    Str(text="Thus Cicero.")
                ]
            )
        ])

        expected = """
Quoth Cicero:

> Sed ut perspiciatis unde omnis iste
> natus error sit voluptatem accusantium
> doloremque laudantium, totam rem
> aperiam, eaque ipsa quae ab illo
> inventore veritatis
> superlongunbreakablewordthatwontfitononeline.
>
> Sed ut perspiciatis unde omnis iste
> natus error sit voluptatem accusantium
> doloremque laudantium, totam rem
> aperiam, eaque ipsa quae ab illo
> inventore veritatis
> superlongunbreakablewordthatwontfitononeline.

Thus Cicero.
""".lstrip()
        actual = render_djot(cicero2, wrap_width=40)

        self.assertEqual(actual, expected)

    def test_footnotes(self):
        fn = Doc(
            references={},
            auto_references={},
            footnotes={
                "1": Footnote(
                    label="1",
                    children=[
                        Para(
                            children=[
                                Str(text="This is the note.")
                            ]
                        ),
                        Para(
                            children=[
                                Str(text="Par 2.")
                            ]
                        )
                    ]
                )
            },
            children=[
                Para(
                    children=[
                        Str(text="hi"),
                        FootnoteReference(text="1")
                    ],
                )
            ]
        )

        expected = """
hi[^1]

[^1]: This is the note.

  Par 2.
""".lstrip()

        actual = render_djot(fn, wrap_width=30)

        self.assertEqual(actual, expected)

    def test_list(self):
        lst = mkdoc([
            OrderedList(
                style=OLStyle(
                    ordinal=OrdinalKind.DECIMAL,
                    delimiter=OrderedListDelimiter.PERIOD
                ),
                children=[
                    ListItem(
                        children=[
                            Para(
                                children=[Str(text="one")]
                            )
                        ]
                    ),
                    ListItem(
                        children=[
                            Para(
                                children=[Str(text="two")]
                            ),
                            BulletList(
                                style=BulletKind.DASH,
                                children=[
                                    ListItem(
                                        children=[
                                            Para(
                                                children=[Str(text="a")]
                                            )
                                        ]
                                    ),
                                    ListItem(
                                        children=[
                                            Para(
                                                children=[Str(text="b")]
                                            )
                                        ]
                                    )
                                ],
                                loose=False,
                            ),
                        ]
                    ),
                    ListItem(
                        children=[
                            Para(
                                children=[Str(text="three")]
                            ),
                            OrderedList(
                                style=OLStyle(
                                    ordinal=OrdinalKind.ROMAN_LOWER,
                                    delimiter=OrderedListDelimiter.TWO_PARENS,
                                ),
                                children=[
                                    ListItem(
                                        children=[
                                            Para(
                                                children=[Str(text="four")]
                                            ),
                                            Para(
                                                children=[Str(text="subparagraph")]
                                            )
                                        ]
                                    )
                                ],
                                start=4,
                                loose=True,
                            )
                        ]
                    )
                ],
                start=1,
                loose=True,
            )
        ])

        expected = """
1. one

2. two

   - a
   - b

3. three

   (iv) four

        subparagraph
""".lstrip()

        actual = render_djot(lst, wrap_width=30)

        self.assertEqual(actual, expected)

    def test_heading(self):
        cicero3 = mkdoc([
            Para(
                children=[Str(text="Test.")]
            ),
            Heading(
                level=3,
                children=[Str(text=CICERO[1:50])]
            ),
            Para(
                children=[Str(text="etc.")]
            )
        ])

        expected = """
Test.

### ed ut perspiciatis unde
### omnis iste natus error si

etc.
""".lstrip()

        actual = render_djot(cicero3, wrap_width=30)

        self.assertEqual(actual, expected)

    def test_table(self):
        tbl = mkdoc([
            Table(
                children=[
                    Row(
                        children=[
                            Cell(
                                children=[Str(text="a")],
                                head=True,
                                align=Alignment.LEFT
                            ),
                            Cell(
                                children=[Str(text="b")],
                                head=True,
                                align=Alignment.RIGHT
                            )
                        ],
                        head=True
                    ),
                    Row(
                        children=[
                            Cell(
                                children=[Str(text="c")],
                                head=False,
                                align=Alignment.LEFT
                            ),
                            Cell(
                                children=[Str(text="d")],
                                head=False,
                                align=Alignment.RIGHT
                            )
                        ],
                        head=False
                    ),
                    Row(
                        children=[
                            Cell(
                                children=[Str(text="cc")],
                                head=True,
                                align=Alignment.RIGHT
                            ),
                            Cell(
                                children=[Str(text="dd")],
                                head=False,
                                align=Alignment.CENTER
                            )
                        ],
                        head=True
                    ),
                    Row(
                        children=[
                            Cell(
                                children=[Str(text="e")],
                                head=False,
                                align=Alignment.RIGHT
                            ),
                            Cell(
                                children=[Str(text="f")],
                                head=False,
                                align=Alignment.CENTER
                            )
                        ],
                        head=False
                    ),
                    Row(
                        children=[
                            Cell(
                                children=[Str(text="g")],
                                head=False,
                                align=Alignment.RIGHT
                            ),
                            Cell(
                                children=[Str(text="h")],
                                head=False,
                                align=Alignment.CENTER
                            )
                        ],
                        head=False
                    )
                ],
            )
        ])

        expected = """
|a|b|
|:--|--:|
|c|d|
|cc|dd|
|--:|:-:|
|e|f|
|g|h|
""".lstrip()

        actual = render_djot(tbl, wrap_width=30)
        
        self.assertEqual(actual, expected)

    def test_table_head_at_end(self):
        tbl = mkdoc([
            Table(
                children=[
                    Row(
                        children=[
                            Cell(
                                children=[Str(text="a")],
                                head=True,
                                align=Alignment.LEFT
                            ),
                            Cell(
                                children=[Str(text="b")],
                                head=True,
                                align=Alignment.RIGHT
                            )
                        ],
                        head=True
                    ),
                ],
            )
        ])

        expected = """
|a|b|
|:--|--:|
""".lstrip()

        actual = render_djot(tbl, wrap_width=30)

        self.assertEqual(actual, expected)

    def escape_pipe_and_image(self):
        doc = mkdoc([
            Para(
                children=[Str(text="a|b ![x](y)")]
            )
        ])

        expected = "a\\|b \\!\\[x\\](y)\n"

        actual = render_djot(doc)

        self.assertEqual(actual, expected)

    def test_apha_list_marker(self):

        cases = [
            (
                OLStyle(
                    ordinal=OrdinalKind.ALPHA_LOWER,
                    delimiter=OrderedListDelimiter.PERIOD,
                ),
                "z. hi\n"
            ),
            (
                OLStyle(
                    ordinal=OrdinalKind.ALPHA_UPPER,
                    delimiter=OrderedListDelimiter.PERIOD,
                ),
                "Z. hi\n"
            )
        ]

        for style, expected in cases:
            doc = mkdoc([
                OrderedList(
                    style=style,
                    start=26,
                    loose=False,
                    children=[
                        ListItem(
                            children=[
                                Para(
                                    children=[Str(text="hi")]
                                )
                            ]
                        )
                    ]
                )
            ])

            actual = render_djot(doc)
            self.assertEqual(actual, expected)

    def test_ol_start_zero(self):
        doc = mkdoc([
            OrderedList(
                style=OLStyle(
                    ordinal=OrdinalKind.DECIMAL,
                    delimiter=OrderedListDelimiter.PAREN,
                ),
                start=0,
                loose=False,
                children=[
                    ListItem(
                        children=[
                            Para(
                                children=[Str(text="zero")]
                            )
                        ]
                    )
                ]
            )
        ])

        actual = render_djot(doc)

        self.assertEqual(actual, "0) zero\n")

    def test_spurious_newline(self):
        doc = mkdoc([
            Para(
                children=[
                    Str(text="averylongword")
                ]
            )
        ])

        actual = render_djot(doc, wrap_width=5)

        self.assertEqual(actual, "averylongword\n")

    def test_omit_auto_attributes(self):


        doc = parse(README)

        actual = render_djot(doc)
        self.assertEqual(actual, README)

    def test_keep_original_attributes(self):
        text = '{#djot-js}\n' + README + '\n\n[djot.js]: #djot-js\n'

        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, text)

    
class TestHandler(unittest.TestCase):
    def test_str(self):
        doc = Doc(
            children=[
                Para(
                    children=[
                        Str(text="rendering the light markup format "),
                        Link(
                            destination="https://djot.net",
                            children=[
                                Str(text="djot")
                            ]
                        )
                    ]
                )
            ]
        )

        result = render_djot(doc)

        print(result)
            

        
                

    


if __name__ == "__main__":
    unittest.main()