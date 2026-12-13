from pathlib import Path
import unittest

from djot.parser import parse
from djot.renderer import render_typst

class TestFile(unittest.TestCase):
    def test_render_typst(self):
        script_dir = Path(__file__).resolve().parent
        source = script_dir / 'test.djot'

        doc = parse(source.read_text())
        output = render_typst(doc)
        p = Path('build/test.typ')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(output)

if __name__ == '__main__':
    unittest.main()