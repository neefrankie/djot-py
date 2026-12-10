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
    Verbatim,
    NonBreakingSpace,
    HardBreak,
    walk,
)

CICERO = "Sed ut perspiciatis unde omnis iste natus error sit voluptatem accusantium doloremque laudantium, totam rem aperiam, eaque ipsa quae ab illo inventore veritatis superlongunbreakablewordthatwontfitononeline."

README = """
# djot.js

A library and command-line tool for parsing and
rendering the light markup format [djot](https://djot.net).
""".lstrip()

CJK = "那天在街角，穿灰制服的分发员拦住我，递来一把倒扣的伞。“你的配给，”他说，语气像在发面包券。伞骨外翻，银白金属泛着冷光，像一朵被强行撕开的机械花。我接过它，输液管自动缠上手腕，针头无声刺入皮肤。液体冰凉，却带着微弱的搏动，仿佛另一颗心脏在我血管里跳动。"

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

    def test_cjk_wrap(self):
        cicero1 = mkdoc([
            Para(
                children=[
                    Str(text=CJK)
                ]
            )
        ])

        actual = render_djot(cicero1, wrap_width=30)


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

class TestBlockNode(unittest.TestCase):
    def test_para(self):
        text = "hello *world*\n\nfoo"
        expected = "hello *world*\n\nfoo\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_blockquote(self):
        text = "> hello\n> there\nlazy\n>\n> hi\n"
        expected = "> hello\n> there\n> lazy\n>\n> hi\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_heading(self):
        text = "## hello\n## there\nlazy\n"
        expected = "## hello\n## there\n## lazy\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_reference_definition(self):
        text = "[hello][foo]\n\n[foo]: bar\n baz\n"
        expected = "[hello][foo]\n\n\n[foo]: barbaz\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_table(self):
        text = f"| a | b |\n|--|--:|\n|33|2|\n\n^ caption"
        expected = '|a|b|\n|---|--:|\n|33|2|\n\n^ caption\n'

        doc = parse(text)

        actual = render_djot(doc, wrap_width=30)
        self.assertEqual(actual, expected)

    def test_code_block(self):
        text = "```` python\nif x == 3:\n  y = 4\n````\n"
        expected = "``` python\nif x == 3:\n  y = 4\n```\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_list_items(self):
        text = """
- one
- two
1. three
(iv) four

 - sub
   two
""".lstrip()
        expected = """
- one
- two

1. three

(iv) four

     - sub
       two
""".lstrip()
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_definition_list(self):
        text = """
: orange

  A citrus fruit.
""".strip()
        expected = """
: orange

  A citrus fruit.
""".lstrip()
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_caption(self):
        text = " ^ This is a\n*capt*\n\n"
        expected = "This is a\n*capt*\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_thematic_break(self):
        text = " - - - -\n"
        expected = "* * * * *\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_fenced_div(self):
        text = """
::: figure

![Text](image.png)

^ Figure 1
:::
"""
        expected = """
::: figure
![Text](image.png)

^ Figure 1
:::
""".lstrip()
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_block_attributes(self):
        text = "{.foo}\n{#bar\n .baz}\nHello"
        expected = "{.foo .baz #bar}\nHello\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    
class TestInlineNode(unittest.TestCase):
    def test_verbatim(self):
        text = "x ``` hello ``there ``` x"
        expected = "x ` hello ``there ` x\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_inline_math(self):
        text = "Einstein derived $`e=mc^2`"
        expected = "Einstein derived $`e=mc^2`\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_block_math(self):
        text = "Pythagoras proved\n$$` x^n + y^n = z^n `"
        expected = "Pythagoras proved\n$$` x^n + y^n = z^n `\n"
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)


    def test_escaped(self):
        text = '\\"\\*\\ \\a \\\n'
        #        01 23 45 678 90
        expected = '\\"\\*\\ \\\\a\\\n'
        # this differs from the original text in two points:
        # 1. the space after 'a' is removed during EventParser stage 
        # because it is before a hard break.
        # 2. In '\a', the backslash is escaped since it is treated as a plain backslash.
        # Python string '\\\\a' in djot is '\\a'.

        doc = parse(text)

        actual = render_djot(doc)

        self.assertEqual(actual, expected)

    def test_auto_url(self):
        text = '<http://example.com?foo=bar&baz=&amp;x2>'

        doc = parse(text)

        actual = render_djot(doc)

        self.assertEqual(actual, text+'\n')
            

    def test_auto_email(self):
        text = '<me@example.com>'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, text+'\n')

    def test_super_subscript(self):
        text = 'H~2~O e=mc^2^ test{^two words^}'
        expected = 'H{~2~}O e=mc{^2^} test{^two words^}\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_emphasis(self):
        text = '_hello *there*_ world'
        expected = '_hello *there*_ world\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_mark(self):
        text = '{=hello=}'
        expected = '{=hello=}\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_inserted(self):
        text = '{+hello+}'
        expected = '{+hello+}\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_quoted(self):
        text = '"dog\'s breakfast"'
        expected = '"dog\'s breakfast"\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_attributes(self):
        text = '{#foo .bar baz="bim"}\nhello'
        expected = '{#foo .bar baz="bim"}\nhello\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_spans(self):
        text = '[hi]{#foo .bar baz="bim"}'
        expected = '[hi]{#foo .bar baz="bim"}\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_inline_links(self):
        text = '[foobar](url)'
        expected = '[foobar](url)\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_link_wrap(self):
        text = f'[{CICERO}](url)'
        expected = '[foobar](url)\n'
        doc = parse(text)
        actual = render_djot(doc, wrap_width=30)
        


    def test_reference_links(self):
        text = '[foobar][1]'
        expected = '[foobar][1]\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_inline_image(self):
        text = '![foobar](url)'
        expected = '![foobar](url)\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_symbs(self):
        text = ':+1:'
        expected = ':+1:\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_ellipses(self):
        text = '...'
        expected = '...\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_dashes(self):
        text = 'a---b--c'
        expected = 'a---b--c\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)

    def test_footnote_reference(self):
        text = '[^ref]'
        expected = '[^ref]\n'
        doc = parse(text)
        actual = render_djot(doc)
        self.assertEqual(actual, expected)
                

    


if __name__ == "__main__":
    unittest.main()