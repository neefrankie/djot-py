import unittest

from djot.parser import (
    parse
)
from djot.renderer import (
    render_html
)

class TestParser(unittest.TestCase):
    def test_parse_paragraph(self):
        text = "hi there\nfriend\n\nnew para"
        ast = parse(text)
        actual = render_html(ast)

        expected = """
<p>hi there
friend</p>
<p>new para</p>
""".lstrip()

        self.assertEqual(actual, expected)

    def test_auto_reference(self):
        text = """# djot.js

A library and command-line tool for parsing and
rendering the light markup format [djot](https://djot.net)."""

        ast = parse(text)
        actual = render_html(ast)
        expected = """
<section id="djot-js">
<h1>djot.js</h1>
<p>A library and command-line tool for parsing and
rendering the light markup format <a href="https://djot.net">djot</a>.</p>
</section>
""".lstrip()

        self.assertEqual(actual, expected)

    def test_inline_image(self):
        text = 'hello ![alt](img.png) world'
        ast = parse(text)
        actual = render_html(ast)
        expected = """
<p>hello <img alt="alt" src="img.png"> world</p>
""".lstrip()

        self.assertEqual(actual, expected)

    def test_div(self):
        text = ":::\r\nhello\r\n:::\r\nafter\r\n"
        ast = parse(text)
        actual = render_html(ast)
        expected = """
<div>
<p>hello</p>
</div>
<p>after</p>
""".lstrip()

        self.assertEqual(actual, expected)

if __name__ == '__main__':
    unittest.main()