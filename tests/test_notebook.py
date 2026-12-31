"""Notebook support stays optional for file-only installations."""
from html.parser import HTMLParser
from importlib.util import find_spec
import unittest
from unittest.mock import patch

import pygrapho as pg


class Frames(HTMLParser):
    def __init__(self):
        super().__init__()
        self.frames = []

    def handle_starttag(self, tag, attrs):
        if tag == 'iframe':
            self.frames.append(dict(attrs))


@unittest.skipUnless(find_spec('IPython'), 'IPython is an optional dependency')
class NotebookTests(unittest.TestCase):
    def test_notebook_graphs_have_independent_documents_and_sizes(self):
        with patch('IPython.display.display') as show:
            pg.render_jup(pg._manual_example(), {}, 'None')
            pg.render_jup(pg._les_mis_example(), {'width': 420, 'height': 230}, 'ForceDirected')
        self.assertEqual(show.call_count, 2)
        parser = Frames()
        for args, _ in show.call_args_list:
            parser.feed(args[0]._repr_html_())
        first, second = parser.frames
        self.assertEqual((first['width'], first['height']), ('500', '500'))
        self.assertEqual((second['width'], second['height']), ('420', '230'))
        for frame in parser.frames:
            self.assertEqual(frame['sandbox'], 'allow-scripts')
            self.assertIn('new ElGrapho(', frame['srcdoc'])
            self.assertIn(pg._EL_GRAPHO_LIB, frame['srcdoc'])
        self.assertNotIn('Myriel', first['srcdoc'])
        self.assertIn('Myriel', second['srcdoc'])

    def test_bad_layout_does_not_display_a_blank_frame(self):
        with patch('IPython.display.display') as show:
            with self.assertRaises(ValueError):
                pg.render_jup(pg._manual_example(), {}, 'typo')
            show.assert_not_called()
