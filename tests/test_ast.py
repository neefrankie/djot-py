import unittest

from djot.ast import (
    walk,
    Doc,
    Section,
    Heading,
    Str,
    BlockQuote,
    Para,
    Emph
)


class TestTraverse(unittest.TestCase):
    def test_walk(self):
        doc = Doc(
            children=[
                Section(
                    children=[
                        Heading(
                            level=1,
                            children=[
                                Str(text='Testing')
                            ]
                        ),
                        BlockQuote(
                            children=[
                                Para(
                                    children=[
                                        Str(text='testing'),
                                        Emph(
                                            children=[
                                                Str(text='emphasis')
                                            ]
                                        )
                                    ]
                                )
                            ]
                        )
                    ]
                )
            ]
        )

        expected = [
            'doc',
            'section',
            'heading',
            'str',
            'block_quote',
            'para',
            'str',
            'emph',
            'str'
        ]

        actual = []
        for node in walk(doc):
            actual.append(node.tag)

        self.assertEqual(expected, actual)


if __name__ == '__main__':
    unittest.main()