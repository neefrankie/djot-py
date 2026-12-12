from typing import List
import unittest

from djot.renderer import render_typst
from djot.parser import parse, render_ast
from djot.ast import (
    Doc,
    Block,
    Para,
    Str,
    OrderedList,
    ListItem,
    OLStyle,
)

CICERO = "Sed ut perspiciatis unde omnis iste natus error sit voluptatem accusantium doloremque laudantium, totam rem aperiam, eaque ipsa quae ab illo inventore veritatis superlongunbreakablewordthatwontfitononeline."

README = """
# djot.js

A library and command-line tool for parsing and
rendering the light markup format [djot](https://djot.net).
""".lstrip()

CJK = "那天在街角，穿灰制服的分发员拦住我，递来一把倒扣的伞。“你的配给，”他说，语气像在发面包券。伞骨外翻，银白金属泛着冷光，像一朵被强行撕开的机械花。我接过它，输液管自动缠上手腕，针头无声刺入皮肤。液体冰凉，却带着微弱的搏动，仿佛另一颗心脏在我血管里跳动。"

def mkdoc(children: List[Block]) -> Doc:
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


class TestBlockNode(unittest.TestCase):
    def test_para(self):
        text = "hello *world*\n\nfoo"
        expected = "hello *world*\n\nfoo\n"
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_blockquote(self):
        text = "> hello\n> there\nlazy\n>\n> hi\n"
        expected = """
#quote()[
hello
there
lazy

hi
]
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_heading(self):
        text = "## hello\n## there\nlazy\n"
        expected = "== hello there lazy\n"
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_reference_definition(self):
        text = "[hello][foo]\n\n[foo]: bar\n baz\n"
        expected = """
#link("barbaz")[
  hello
]
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_table(self):
        text = f"| a | b |\n|--|--:|\n|33|2|\n\n^ caption"
        expected = """
#figure(
  #table(
    columns: 2,
    table.header(
      [a], table.cell(align: right)[b],
    ),
    [33], table.cell(align: right)[2],
  ),
  caption: [caption],
)
""".lstrip()

        doc = parse(text)

        actual = render_typst(doc)

        self.assertEqual(actual, expected)

    def test_code_block(self):
        text = "```` python\nif x == 3:\n  y = 4\n````\n"
        expected = """
```python
if x == 3:
  y = 4
```
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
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

+ three

+ four

  - sub
    two
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_definition_list(self):
        text = """
: orange

  A citrus fruit.
""".strip()
        expected = """
/ orange: A citrus fruit.
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_thematic_break(self):
        text = " - - - -\n"
        expected = "#divider()\n"
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_figure(self):
        text = """
::: figure

![Text](image.png)

^ Figure 1
:::
"""
        expected = """
#figure(
  image("image.png"),
  caption: [Figure 1],
)
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

#     def test_block_attributes(self):
#         text = "{.foo}\n{#bar\n .baz}\nHello"
#         expected = "{.foo .baz #bar}\nHello\n"
#         doc = parse(text)
#         actual = render_typst(doc)
#         self.assertEqual(actual, expected)

    
class TestInlineNode(unittest.TestCase):
    def test_verbatim(self):
        text = "x ``` hello ``there ``` x"
        expected = "x ` hello ``there ` x\n"
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_inline_math(self):
        text = "Einstein derived $`e=mc^2`"
        expected = 'Einstein derived #mi("e=mc^2")\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_block_math(self):
        text = "Pythagoras proved\n$$` x^n + y^n = z^n `"
        expected = """
Pythagoras proved

#mitex(`
 x^n + y^n = z^n 
`)
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)


    # def test_escaped(self):
    #     text = '\\"\\*\\ \\a \\\n'
    #     #        01 23 45 678 90
    #     expected = '\\"\\*\\ \\\\a\\\n'
    #     # this differs from the original text in two points:
    #     # 1. the space after 'a' is removed during EventParser stage 
    #     # because it is before a hard break.
    #     # 2. In '\a', the backslash is escaped since it is treated as a plain backslash.
    #     # Python string '\\\\a' in djot is '\\a'.

    #     doc = parse(text)

    #     actual = render_typst(doc)

    #     self.assertEqual(actual, expected)

    def test_auto_url(self):
        text = '<http://example.com?foo=bar&baz=&amp;x2>'
        expected = '#link("http://example.com?foo=bar&baz=&amp;x2")\n'

        doc = parse(text)

        actual = render_typst(doc)

        self.assertEqual(actual, expected)
            

#     def test_auto_email(self):
#         text = '<me@example.com>'
#         doc = parse(text)
#         actual = render_typst(doc)
#         self.assertEqual(actual, text+'\n')

    def test_super_subscript(self):
        text = 'H~2~O e=mc^2^ test{^two words^}'
        expected = 'H#sub[2]O e=mc#sup[2] test#sup[two words]\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_emphasis(self):
        text = '_hello *there*_ world'
        expected = '_hello *there*_ world\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_mark(self):
        text = '{=hello=}'
        expected = '#highlighted[hello]\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_inserted(self):
        text = '{+hello+}'
        expected = '#underline[hello]\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_quoted(self):
        text = '"dog\'s breakfast"'
        expected = '"dog\'s breakfast"\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

#     def test_attributes(self):
#         text = '{#foo .bar baz="bim"}\nhello'
#         expected = '{#foo .bar baz="bim"}\nhello\n'
#         doc = parse(text)
#         actual = render_typst(doc)
#         self.assertEqual(actual, expected)

#     def test_spans(self):
#         text = '[hi]{#foo .bar baz="bim"}'
#         expected = '[hi]{#foo .bar baz="bim"}\n'
#         doc = parse(text)
#         actual = render_typst(doc)
#         self.assertEqual(actual, expected)

    def test_inline_links(self):
        text = '[foobar](url)'
        expected = """
#link("url")[
  foobar
]
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)
        

    def test_reference_links(self):
        text = '[foobar][1]\n\n[1]: url'
        expected = """
#link("url")[
  foobar
]
""".lstrip()
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_inline_image(self):
        text = '![foobar](url)'
        expected = 'image("url")\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

#     def test_symbs(self):
#         text = ':+1:'
#         expected = ':+1:\n'
#         doc = parse(text)
#         actual = render_typst(doc)
#         self.assertEqual(actual, expected)

    def test_ellipses(self):
        text = '...'
        expected = '...\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_dashes(self):
        text = 'a---b--c'
        expected = 'a---b--c\n'
        doc = parse(text)
        actual = render_typst(doc)
        self.assertEqual(actual, expected)

    def test_footnote_reference(self):
        text = """
First [^bar]
Second [^bar]

[^bar]: baz
"""
        expected = """
First #footnote[baz] <fn1>
Second @fn1
""".lstrip()
        doc = parse(text)
        print(render_ast(doc))
        actual = render_typst(doc)
        print(actual)
        self.assertEqual(actual, expected)
                

    


if __name__ == "__main__":
    unittest.main()