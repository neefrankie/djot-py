import unittest

from djot.common.list_style import (
    TaskListStyle,
    BulletKind,
    CheckboxKind,
    OrdinalKind,
    OrderedListDelimiter,
    OrderedListStyle,
    ListStyle,
    ListKind,
)
from djot.lex import (
    Cursor,
    ListMarkerToken,
    parse_list,
    classify_ordinal,
)
from djot.common import Range

class TestListStyles(unittest.TestCase):

    def test_parse_bullet(self):
        cases = [(
                '- ',
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.UNORDERED,
                            unordered=BulletKind.DASH
                        )
                    ],
                    marker_span=Range(0, 0),
                )
            ),
            (
                ': ',
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.DEFINITION,
                        )
                    ],
                    marker_span=Range(0, 0),
                )
            ),
            (
                '- [ ] ',
                #012345
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.TASK,
                            task=TaskListStyle(
                                bullet=BulletKind.DASH,
                                checkbox=CheckboxKind.EMPTY,
                            )
                        )
                    ],
                    marker_span=Range(0, 4),
                    checkbox_span=Range(2, 4)
                )
            ),
            (
                '- [X] ',
                #012345
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.TASK,
                            task=TaskListStyle(
                                bullet=BulletKind.DASH,
                                checkbox=CheckboxKind.UPPER_X,
                            )
                        )
                    ],
                    marker_span=Range(0, 4),
                    checkbox_span=Range(2, 4)
                )
            ),
            (
                '- [x] ',
                #012345
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.TASK,
                            task=TaskListStyle(
                                bullet=BulletKind.DASH,
                                checkbox=CheckboxKind.LOWER_X,
                            )
                        )
                    ],
                    marker_span=Range(0, 4),
                    checkbox_span=Range(2, 4)
                )
            )
        ]

        for text, expected in cases:
            with self.subTest(text):
                cursor = Cursor(text)
                token = parse_list(cursor, 0, len(text))
                self.assertEqual(token, expected)

    def test_classify_ordinal(self):
        cases = [
            (
                '1',
                [
                    OrdinalKind.DECIMAL
                ]
            ),
            (
                'i',
                [
                    OrdinalKind.ROMAN_LOWER,
                    OrdinalKind.ALPHA_LOWER,
                ]
            ),
            (
                'a',
                [
                    OrdinalKind.ALPHA_LOWER,
                ]
            ),
            (
                'A',
                [
                    OrdinalKind.ALPHA_UPPER,
                ]
            ),
            (
                'iv',
                [
                    OrdinalKind.ROMAN_LOWER,
                ]
            ),
            (
                'XI',
                [
                    OrdinalKind.ROMAN_UPPER,
                ]
            )
        ]

        for text, expected in cases:
            with self.subTest(text):
                self.assertEqual(classify_ordinal(text), expected)

    def test_parse_ordered(self):
        cases = [
            (
                '1. ',
                #012
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.DECIMAL,
                                delimiter=OrderedListDelimiter.PERIOD
                            )
                        )
                    ],
                    marker_span=Range(0, 1),
                )
            ),
            (
                '1) ',
                #012
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.DECIMAL,
                                delimiter=OrderedListDelimiter.PAREN
                            )
                        )
                    ],
                    marker_span=Range(0, 1),
                )
            ),
            (
                '(1) ',
                #0123
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.DECIMAL,
                                delimiter=OrderedListDelimiter.TWO_PARENS,
                            )
                        )
                    ],
                    marker_span=Range(0, 2),
                )
            ),
            (
                'a. ',
                #012
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ALPHA_LOWER,
                                delimiter=OrderedListDelimiter.PERIOD
                            )
                        )
                    ],
                    marker_span=Range(0, 1),
                )
            ),
            (
                'a) ',
                #012
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ALPHA_LOWER,
                                delimiter=OrderedListDelimiter.PAREN
                            )
                        )
                    ],
                    marker_span=Range(0, 1),
                )
            ),
            (
                '(a) ',
                #0123
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ALPHA_LOWER,
                                delimiter=OrderedListDelimiter.TWO_PARENS,
                            )
                        )
                    ],
                    marker_span=Range(0, 2),
                )
            ),
            (
                'i. ',
                #012
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ROMAN_LOWER,
                                delimiter=OrderedListDelimiter.PERIOD
                            )
                        ),
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ALPHA_LOWER,
                                delimiter=OrderedListDelimiter.PERIOD
                            )
                        )
                    ],
                    marker_span=Range(0, 1),
                )
            ),
            (
                'i) ',
                #012
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ROMAN_LOWER,
                                delimiter=OrderedListDelimiter.PAREN
                            )
                        ),
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ALPHA_LOWER,
                                delimiter=OrderedListDelimiter.PAREN
                            )
                        )
                    ],
                    marker_span=Range(0, 1),
                )
            ),
            (
                '(i) ',
                #0123
                ListMarkerToken(
                    styles=[
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ROMAN_LOWER,
                                delimiter=OrderedListDelimiter.TWO_PARENS,
                            )
                        ),
                        ListStyle(
                            list_type=ListKind.ORDERED,
                            ordered=OrderedListStyle(
                                ordinal=OrdinalKind.ALPHA_LOWER,
                                delimiter=OrderedListDelimiter.TWO_PARENS
                            )
                        )
                    ],
                    marker_span=Range(0, 2),
                )
            )
        ]

        for text, expected in cases:
            with self.subTest(text):
                # self.assertEqual(parse_ordered_marker(text), expected)
                cursor = Cursor(text)
                token = parse_list(cursor, 0, len(text))
                self.assertEqual(token, expected)


if __name__ == '__main__':
    unittest.main()