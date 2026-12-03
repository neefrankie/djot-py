import unittest

from typing import List

from djot.common import Range
from djot.lex import (
    Cursor,
    LineContext,
    parse_opening_div,
    parse_closing_div,
    DivStartToken,
    parse_opening_code,
    parse_closing_code,
    CodeStartToken,
    parse_symbol,
    parse_footnote_definition,
    FnDefToken,
    parse_reference_definition,
    RefDefToken,
)
class TestCursor(unittest.TestCase):
    def test_next_line(self):
        text = "hello\nworld\n  foo\n\nbar"
        #       012345 678901 234567 8 901

        actual: List[LineContext] = []

        cursor = Cursor(text)

        while cursor.next_line():
            actual.append(cursor.current_line)

        expected = [
            LineContext(0, 5),
            LineContext(6, 11),
            LineContext(12, 17),
            LineContext(18, 18),
            LineContext(19, 22),
        ]

        self.assertEqual(actual, expected)

        self.assertEqual(list(cursor.iter_lines()), expected)

    def test_advance_pos(self):
        text = "hello\nworld\n  foo\n\nbar"
        #       012345 678901 234567 8 901

        cursor = Cursor(text)
        cursor.next_line()

        cursor.advance_pos(3)

        self.assertEqual(
            cursor.current_line, 
            LineContext(
                start=0,
                end=5,
            )
        )
        self.assertEqual(cursor.pos, 3)

        cursor.advance_pos(14)

        self.assertEqual(
            cursor.current_line,
            LineContext(
                start=12,
                end=17,
            )
        )
        self.assertEqual(cursor.pos, 14)

    def test_skip_frame_space(self):
        text = "hello\nworld\n  foo\n\nbar"
        #       012345 678901 234567 8 901

        cursor = Cursor(text)
        cursor.next_line()
        cursor.next_line()
        cursor.next_line()

        cursor.skip_frame_space()

        self.assertEqual(cursor.current_line, LineContext(
            start=12,
            end=17,
        ))
        self.assertEqual(cursor.indent, 2)


    def test_div_start(self):
        text = ":::: foo \nhello\n\nhi\n::::"
        #       0123456789 012345 6 789 0123

        cursor = Cursor(text)

        actual = parse_opening_div(cursor, 0)

        expected = DivStartToken(
            colon_span=Range(
                start=0,
                end=3,
            ),
            colons='::::',
            name_span=Range(
                start=5,
                end=7,
            ),
        )

        self.assertEqual(actual, expected)

    def test_div_end(self):
        cases = [
            (
            #    0123
                ":::\n",
                ":::",
                Range(0, 2)
            ),
            (
            #    01234
                ":::: \n",
                "::::",
                Range(0, 3)
            ),
            (
            #    01234
                "::: \n",
                "::",
                None
            ),
        ]

        for text, borders, expected in cases:
            with self.subTest(text):
                cursor = Cursor(text)
                actual = parse_closing_div(cursor, 0, borders)
                self.assertEqual(actual, expected)

    def test_code_start(self):
        cases = [
            (
            #    012345678901
                "```` python\n",
                CodeStartToken(
                    border_span=Range(
                        start=0,
                        end=3,
                    ),
                    borders='````',
                    lang_span=Range(
                        start=5,
                        end=10
                    )
                )
            ),
            (
            #    01234
                "````\n",
                CodeStartToken(
                    border_span=Range(
                        start=0,
                        end=3,
                    ),
                    borders='````',
                    lang_span=None
                )
            ),
            (
            #    012345678901
                "```` =html\n",
                CodeStartToken(
                    border_span=Range(
                        start=0,
                        end=3,
                    ),
                    borders='````',
                    lang_span=Range(
                        start=5,
                        end=9
                    ),
                    is_raw=True
                )
            ),
        ]

        for text, expected in cases:
            with self.subTest(text):
                cursor = Cursor(text)
                actual = parse_opening_code(cursor, 0)
                self.assertEqual(actual, expected)

    def test_code_end(self):
        cases = [
            (
            #    0123
                "```\n",
                "```",
                Range(0, 2)
            ),
            (
            #    01234
                "```` \n",
                "````",
                Range(0, 3)
            ),
            (
            #    01234
                "```` \n",
                "```",
                None
            ),
        ]

        for text, borders, expected in cases:
            cursor = Cursor(text)
            actual = parse_closing_code(cursor, 0, borders)
            self.assertEqual(actual, expected)

    def test_ref_def(self):
        cases = [
            (
                #01234567890 12345
                "[foo]: bar\n baz\n",
                10,
                RefDefToken(
                    label_span=Range(
                        start=0,
                        end=4,
                    ),
                    label="foo",
                    value_span=Range(
                        start=7,
                        end=9
                    )
                ),
            ),
            (
                #0123456 7890
                "[foo]:\n bar",
                6,
                RefDefToken(
                    label_span=Range(
                        start=0,
                        end=4
                    ),
                    label="foo",
                    value_span=None,
                ),
            ),
        ]

        for text, endpos, expected in cases:
            with self.subTest(text):
                cursor = Cursor(text)
                actual = parse_reference_definition(cursor, 0, endpos)
                self.assertEqual(actual, expected)

    def test_fn_def(self):
        text = "[^note]: This is a"
        #       0123456789

        cursor = Cursor(text)

        actual = parse_footnote_definition(cursor, 0, 8)

        self.assertEqual(actual, FnDefToken(
            label_span=Range(
                start=2,
                end=5
            ),
            end_pos=8,
        ))

    def test_symbol(self):
        text = ":symbol:"
        #       01234567

        cursor = Cursor(text)

        actual = parse_symbol(cursor, 0, len(text))

        self.assertEqual(actual, Range(
            start=0,
            end=7
        ))


if __name__ == '__main__':
    unittest.main()
