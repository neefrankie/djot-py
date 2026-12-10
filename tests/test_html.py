import unittest

from djot.parser import (
    parse,
    render_ast,
)
from djot.renderer import (
    render_html
)

class TestHTML(unittest.TestCase):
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

class TestBlockNode(unittest.TestCase):

    def test_blockquote(self):
        text = "> hello\n> there\nlazy\n>\n> hi\n"
        expected = """
<blockquote>
<p>hello
there
lazy</p>
<p>hi</p>
</blockquote>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)

    def test_heading(self):
        text = "## hello\n## there\nlazy\n"
        expected = """
<section id="hello-there-lazy">
<h2>hello
there
lazy</h2>
</section>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_reference_definition(self):
        text = "[hello][foo]\n\n[foo]: bar\n baz\n"
        expected = '<p><a href="barbaz">hello</a></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_table(self):
        text = f"| a | b |\n|--|--:|\n|33|2|\n\n^ caption"
        expected = """
<table>
<caption>caption</caption>
<tr>
<th>a</th>
<th style="text-align: right">b</th>
</tr>
<tr>
<td>33</td>
<td style="text-align: right">2</td>
</tr>
</table>
""".lstrip()

        doc = parse(text)

        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_code_block(self):
        text = "```` python\nif x == 3:\n  y = 4\n````\n"
        expected = """
<pre><code class="language=python">if x == 3:
  y = 4
</code></pre>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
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
<ul>
<li>
one
</li>
<li>
two
</li>
</ul>
<ol>
<li>
three
</li>
</ol>
<ol start="4" type="i">
<li>
<p>four</p>
<ul>
<li>
sub
two
</li>
</ul>
</li>
</ol>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_definition_list(self):
        text = """
: orange

  A citrus fruit.
""".strip()
        expected = """
<dl>
<dt>
orange</dt>
<dd>
<p>A citrus fruit.</p>
</dd>
</dl>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)

        

    def test_caption(self):
        text = " ^ This is a\n*capt*\n\n"
        expected = """
<p>This is a
<strong>capt</strong></p>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_thematic_break(self):
        text = " - - - -\n"
        expected = "<hr>\n"
        doc = parse(text)
        actual = render_html(doc)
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
<p><img alt="Text" src="image.png"></p>
<figcaption>
Figure 1</figcaption>
</figure>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_block_attributes(self):
        text = "{.foo}\n{#bar\n .baz}\nHello"
        expected = '<p class="foo baz" id="bar">Hello</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)

class TestInlineNode(unittest.TestCase):
    def test_verbatim(self):
        text = "x ``` hello ``there ``` x"
        expected = "<p>x <code> hello ``there </code> x</p>\n"
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)

    def test_inline_math(self):
        text = "Einstein derived $`e=mc^2`"
        expected = '<p>Einstein derived <span class="math inline">\\(e=mc^2\\)</span></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)

    def test_display_math(self):
        text = "Pythagoras proved\n$$` x^n + y^n = z^n `"
        expected = """
<p>Pythagoras proved
<span class="math display">\\[ x^n + y^n = z^n \\]</span></p>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)


    def test_escaped(self):
        text = '\\"\\*\\ \\a \\\n'
        #        01 23 45 678 90
        expected = """
<p>"*&nbsp;\\a<br>
</p>
""".lstrip()
        # this differs from the original text in two points:
        # 1. the space after 'a' is removed during EventParser stage 
        # because it is before a hard break.
        # 2. In '\a', the backslash is escaped since it is treated as a plain backslash.
        # Python string '\\\\a' in djot is '\\a'.
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_auto_url(self):
        text = '<http://example.com?foo=bar&baz=&amp;x2>'
        expected = '<p><a href="http://example.com?foo=bar&amp;baz=&amp;amp;x2">http://example.com?foo=bar&amp;baz=&amp;amp;x2</a></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        
            

    def test_auto_email(self):
        text = '<me@example.com>'
        doc = parse(text)
        expected = '<p><a href="mailto:me@example.com">me@example.com</a></p>\n'
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_super_subscript(self):
        text = 'H~2~O e=mc^2^ test{^two words^}'
        expected = '<p>H<sub>2</sub>O e=mc<sup>2</sup> test<sup>two words</sup></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_emphasis(self):
        text = '_hello *there*_ world'
        expected = '<p><em>hello <strong>there</strong></em> world</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_mark(self):
        text = '{=hello=}'
        expected = '<p><mark>hello</mark></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_inserted(self):
        text = '{+hello+}'
        expected = '<p><ins>hello</ins></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_quoted(self):
        text = '"dog\'s breakfast"'
        expected = '<p>“dog’s breakfast”</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_attributes(self):
        text = '{#foo .bar baz="bim"}\nhello'
        expected = '<p id="foo" class="bar" baz="bim">hello</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_spans(self):
        text = '[hi]{#foo .bar baz="bim"}'
        expected = '<p><span id="foo" class="bar" baz="bim">hi</span></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_inline_links(self):
        text = '[foobar](url)'
        expected = '<p><a href="url">foobar</a></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        


    def test_reference_links(self):
        text = '[foobar][1]\n\n[1]: url'
        expected = '<p><a href="url">foobar</a></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_inline_image(self):
        text = '![foobar](url)'
        expected = '<p><img alt="foobar" src="url"></p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_symbs(self):
        text = ':+1:'
        expected = '<p>:+1:</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_ellipses(self):
        text = '...'
        expected = '<p>…</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_dashes(self):
        text = 'a---b--c'
        expected = '<p>a—b–c</p>\n'
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)
        

    def test_footnote_reference(self):
        text = '[^ref]\n\n[^ref]: footnote text'
        expected = """
<p><a id="fnref1" href="#fn1" role="doc-noteref"><sup>1</sup></a></p>
<section role="doc-endnotes">
<hr>
<ol>
<li id="fn1">
<p>footnote text<a href="#fnref1" role="doc-backlink">↩︎</a></p></li>
</ol>
</section>
""".lstrip()
        doc = parse(text)
        actual = render_html(doc)
        self.assertEqual(actual, expected)

        

def debug_string(s: str) -> None:
    for ch in s:
        print(repr(ch), hex(ord(ch)))

if __name__ == '__main__':
    unittest.main()