import unittest

from djot import Djot
from djot.parser import parse

class TestDjot(unittest.TestCase):

    def test_render_html(self):
        text = """# djot.js

A library and command-line tool for parsing and
rendering the light markup format [djot](https://djot.net)."""

        actual = Djot().render(text)
        expected = """
<section id="djot-js">
<h1>djot.js</h1>
<p>A library and command-line tool for parsing and
rendering the light markup format <a href="https://djot.net">djot</a>.</p>
</section>
""".lstrip()

        self.assertEqual(actual, expected)

if __name__ == "__main__":
    unittest.main()