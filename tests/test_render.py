"""Exercise the public file and NetworkX APIs without opening a web browser."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import pygrapho as pg


class RenderTests(unittest.TestCase):
    def test_graph_and_options_are_json_data(self):
        label = '東京 </script> & "Elm" {A} MODEL_TYPE_HERE STYLING_INSERT_HERE'
        graph = {'nodes': [{'x': 0, 'y': 0, 'label': label, 'flag': True, 'info': None}],
                 'edges': []}
        options = {'darkMode': True, 'label': '{x}', 'metadata': {'value': 'MODEL_TYPE_HERE'}}
        for value in (graph, json.dumps(graph)):
            with self.subTest(model=type(value).__name__):
                page = pg._render(value, options, 'None')
                script = page.rsplit('<script>', 1)[1].split('</script>', 1)[0]
                model_text = script.split('let model = ', 1)[1].lstrip()
                self.assertEqual(json.JSONDecoder().raw_decode(model_text)[0], graph)
                options_text = script.split("'model': model,", 1)[1].rsplit('});', 1)[0]
                self.assertEqual(json.loads('{' + options_text + '}'), options)

    def test_invalid_graph_does_not_erase_an_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pg.webbrowser, 'open_new') as show:
            path = Path(tmp) / 'graph.html'
            for model, layout in [
                    ({}, 'typo'), ('{"nodes":', 'None'),
                    ({'x': float('nan')}, 'None'), ('{"x": NaN}', 'None'),
                    ('{"label": "\ud800"}', 'None')]:
                with self.subTest(model=model, layout=layout):
                    path.write_text('last good graph')
                    with self.assertRaises(ValueError):
                        pg.render_file(model, {}, layout, path=path, open_file=True)
                    self.assertEqual(path.read_text(), 'last good graph')
                    show.assert_not_called()

    @unittest.skipUnless(shutil.which('node'), 'Node.js is needed to run the bundled renderer')
    def test_viewport_centers_constant_axes(self):
        # Exercise the exported script without needing a DOM or a WebGL context.
        page = pg._render(pg.MODEL_SCHEMA_EXAMPLE, {}, 'None')
        script = page.split('<script>', 1)[1].split('</script>', 1)[0]
        subprocess.run(['node', '-e', """
const assert = require('assert').strict;
const scope = {window: {}};
require('vm').runInNewContext(require('fs').readFileSync(0, 'utf8'), scope);
function fit(points, uniform = false) {
    const nodes = points.map(([x, y]) => ({x, y}));
    scope.ElGrapho.prototype.fitToViewport.call({model: {nodes}}, uniform);
    return nodes.map(({x, y}) => [x, y]);
}
assert.deepEqual(fit([[3, 7]]), [[0, 0]]);
assert.deepEqual(fit([[4, 1], [4, 3]]), [[0, -0.95], [0, 0.95]]);
assert.deepEqual(fit([[1, 4], [3, 4]]), [[-0.95, 0], [0.95, 0]]);
assert.deepEqual(fit([[0, 0], [2, 4]]), [[-0.95, -0.95], [0.95, 0.95]]);
assert.deepEqual(fit([[3, 7], [3, 7]], true), [[0, 0], [0, 0]]);
assert.deepEqual(fit([[0, 0], [2, 4]], true), [[-0.475, -0.95], [0.475, 0.95]]);
"""], input=script, encoding='utf-8', check=True)

    def test_fixed_size_graph_does_not_clip_the_page(self):
        # The default 500px canvas can put Zoom and Reset outside a narrow window.
        page = pg._render(pg._manual_example(), {}, 'None', file_out=True)
        styles = page.split('<style>', 1)[1].split('</style>', 1)[0]
        self.assertNotRegex(styles, r'overflow(?:-[xy])?\s*:\s*(?:hidden|clip)\b')

    def test_open_uses_a_local_file_uri(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pg.webbrowser, 'open_new') as show:
            path = Path(tmp) / 'Lake #2 – 50%.html'
            pg.render_file(pg._manual_example(), {}, 'None', path=path, open_file=True)
            self.assertTrue(path.is_file())
            show.assert_called_once_with(path.resolve().as_uri())

    def test_example_edges_reference_real_nodes(self):
        model = pg.MODEL_SCHEMA_EXAMPLE
        for edge in model['edges']:
            for key in ('from', 'to'):
                self.assertIn(edge[key], range(len(model['nodes'])))

    def test_example_runner_finishes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tempfile, 'tempdir', tmp), \
                patch.object(pg.webbrowser, 'open_new') as show:
            pg._tests()
            self.assertEqual(show.call_count, 3)
            self.assertEqual(len(list(Path(tmp).glob('*.html'))), 3)


class NetworkXTests(unittest.TestCase):
    def test_dense_networkx_graph_can_omit_labels_without_dropping_nodes_or_edges(self):
        graph = Mock()
        first = object()  # A valid NetworkX key that cannot be a JSON label.
        graph.nodes.return_value = [first, 'Lake', 70, 'isolated']
        graph.edges.return_value = [(70, first), (70, first), ('Lake', 'Lake')]

        model = pg.convert_networkx(graph, labels=False)
        self.assertEqual(model['nodes'], [{'group': 0}] * 4)
        self.assertEqual(model['edges'], [{'from': 2, 'to': 0}, {'from': 2, 'to': 0},
                                          {'from': 1, 'to': 1}])
        model['nodes'][0]['group'] = 1
        self.assertEqual(model['nodes'][1]['group'], 0)
        page = pg._render(model, {}, 'Chord', file_out=True)
        text = page.rsplit('let model = ', 1)[1]
        self.assertEqual(json.JSONDecoder().raw_decode(text)[0], model)

    def test_edges_follow_node_positions_including_loops_and_repeats(self):
        for labels in [['Elm', 40, 'Lake'], [2, 0, 1], [0, 1, 2]]:
            with self.subTest(labels=labels):
                graph = Mock()
                graph.nodes.return_value = iter(labels)
                graph.edges.return_value = iter([(labels[2], labels[0])] * 2 + [(labels[1], labels[1])])
                model = pg.convert_networkx(graph)
                self.assertEqual([n['label'] for n in model['nodes']], labels)
                self.assertEqual(model['edges'], [{'from': 2, 'to': 0}, {'from': 2, 'to': 0},
                                                  {'from': 1, 'to': 1}])
