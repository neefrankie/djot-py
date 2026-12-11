import unittest

from djot.renderer import render_markdown
from djot.parser import parse

class TestBlockNode(unittest.TestCase):
    def test_para(self):
        text = "hello *world*\n\nfoo"
        expected = "hello **world**\n\nfoo\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_blockquote(self):
        text = "> hello\n> there\nlazy\n>\n> hi\n"
        expected = "> hello\n> there\n> lazy\n>\n> hi\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_heading(self):
        text = "## hello\n## there\nlazy\n"
        expected = "## hello there lazy\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_reference_definition(self):
        text = "[hello][foo]\n\n[foo]: bar\n baz\n"
        expected = "[hello][foo]\n\n\n[foo]: barbaz\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_table(self):
        text = f"| a | b |\n|--|--:|\n|33|2|\n\n^ caption"
        expected = '|a|b|\n|---|--:|\n|33|2|\n\n^ caption\n'

        doc = parse(text)

        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_code_block(self):
        text = "```` python\nif x == 3:\n  y = 4\n````\n"
        expected = "``` python\nif x == 3:\n  y = 4\n```\n"
        doc = parse(text)
        actual = render_markdown(doc)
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
        actual = render_markdown(doc)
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
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_caption(self):
        text = " ^ This is a\n*capt*\n\n"
        expected = "This is a\n**capt**\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_thematic_break(self):
        text = " - - - -\n"
        expected = "* * * * *\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_fenced_div(self):
        text = """
::: figure

![Text](image.png)

^ Figure 1
:::
"""
        expected = """
<figure class="figure">

![Text](image.png)

^ Figure 1

</figure>
""".lstrip()
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_block_attributes(self):
        text = "{.foo}\n{#bar\n .baz}\nHello"
        expected = "{.foo .baz #bar}\nHello\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    
class TestInlineNode(unittest.TestCase):
    def test_verbatim(self):
        text = "x ``` hello ``there ``` x"
        expected = "x ` hello ``there ` x\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_inline_math(self):
        text = "Einstein derived $`e=mc^2`"
        expected = "Einstein derived $e=mc^2$\n"
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_block_math(self):
        text = "Pythagoras proved\n$$` x^n + y^n = z^n `"
        expected = "Pythagoras proved\n\n$$\n x^n + y^n = z^n \n$$\n"
        doc = parse(text)
        actual = render_markdown(doc)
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

        actual = render_markdown(doc)

        self.assertEqual(actual, expected)

    def test_auto_url(self):
        text = '<http://example.com?foo=bar&baz=&amp;x2>'

        doc = parse(text)

        actual = render_markdown(doc)

        self.assertEqual(actual, text+'\n')
            

    def test_auto_email(self):
        text = '<me@example.com>'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, text+'\n')

    def test_super_subscript(self):
        text = 'H~2~O e=mc^2^ test{^two words^}'
        expected = 'H~2~O e=mc^2^ test^two words^\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_emphasis(self):
        text = '_hello *there*_ world'
        expected = '*hello **there*** world\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_mark(self):
        text = '{=hello=}'
        expected = '==hello==\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_inserted(self):
        text = '{+hello+}'
        expected = '^^hello^^\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_quoted(self):
        text = '"dog\'s breakfast"'
        expected = '"dog\'s breakfast"\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_attributes(self):
        text = '{#foo .bar baz="bim"}\nhello'
        expected = '{#foo .bar baz="bim"}\nhello\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_spans(self):
        text = '[hi]{#foo .bar baz="bim"}'
        expected = '[hi]{#foo .bar baz="bim"}\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_inline_links(self):
        text = '[foobar](url)'
        expected = '[foobar](url)\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)
        


    def test_reference_links(self):
        text = '[foobar][1]'
        expected = '[foobar][1]\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_inline_image(self):
        text = '![foobar](url)'
        expected = '![foobar](url)\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_symbs(self):
        text = ':+1:'
        expected = ':+1:\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_ellipses(self):
        text = '...'
        expected = '...\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_dashes(self):
        text = 'a---b--c'
        expected = 'a---b--c\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)

    def test_footnote_reference(self):
        text = '[^ref]'
        expected = '[^ref]\n'
        doc = parse(text)
        actual = render_markdown(doc)
        self.assertEqual(actual, expected)
                

    


if __name__ == "__main__":
    unittest.main()