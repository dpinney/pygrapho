''' pygrapho, visualize gigantic graphs the interactive, ElGrapho way.'''
import random
import json
import tempfile
import os
import webbrowser
from pathlib import Path
from string import Template

_MYDIR = os.path.abspath(os.path.dirname(__file__))

_EL_GRAPHO_LIB = Path(_MYDIR, 'ElGrapho.2.4.0.min.js').read_text(encoding='utf-8')

_HTML_SLUG = Template(Path(_MYDIR, 'ElGrapho.html').read_text(encoding='utf-8'))

LAYOUT_TYPES = ['ForceDirected', 'Tree', 'RadialTree', 'Hairball', 'Chord', 'Cluster', 'None']

MODEL_SCHEMA_EXAMPLE = {
	'nodes':[
		{'x':0, 'y':0.6, 'group':0, 'label':0},
		{'x':-0.4, 'y': 0, 'group': 1, 'label': 1},
	],
	'edges':[
		{'from':0, 'to':1},
	]
}

OPTIONS = {
	'width':'number that defines the width of the El Grapho viewport in pixels. The default is 500.',
	'height':'number defines the height of the El Grapho viewport in pixels. The default is 500.',
	'nodeSize':'number between 0 and 1 which defines the node size. The default is 1.',
	'nodeOutline':'boolean that enables or disables node outlines. The default is true.',
	'edgeSize':'number between 0 and 1 which defines the edge size. Edge sizes are relative to the connecting node size. The default is 0.25.',
	'darkMode':'boolean that enables or disables dark mode. The default is false.',
	'glowBlend':'number between 0 and 1 that defines the glow blending of nodes and edges. A value of 0 has no glow blending, and a value of 1 has full glow blending. Glow blending can be used as a visual treatment to emphasize node clustering or edge bundling. It is most effective when used in conjunction with dark mode. The default is 0.',
	'fillContainer':'boolean that enables or disables auto filling the container. When true, El Grapho will automatically detect anytime its container has changed shape, and will auto resize itself. The default is false.',
	'tooltips':'boolean that enables or disables tooltips. The default is true.',
	'arrows':'boolean that enables or disables edge arrows. For non directed or bi-directional graphs, you should keep arrows as false. The default is false.',
	'animations':'boolean that defines animation strategy. When animations is true, zoom and pan transitions will be animated. Otherwise the transitions will be immediate. Although animations utilize requestAnimationFrame for dynamic frame rates, in some situations you may prefer to set animations to false to improve transition performance for very high cardinality graphs with millions of nodes and edges. The default is true.',
	'debug':'boolean that can be used to enable debug mode. Debug mode will show the node and edge count in the bottom right corner of the visualization. The default is false.',
}

def _reject_constant(value):
	raise ValueError(f'Invalid JSON number: {value}')

def _script_json(value):
	if isinstance(value, str):
		# Validate serialized graphs without re-encoding their nodes and edges.
		json.loads(value, parse_constant=_reject_constant)
	else:
		value = json.dumps(value, allow_nan=False, separators=(',', ':'))
	# Keep serialized data inside the script element, even with HTML in a label.
	return value.replace('<', r'\u003c')

def _render(model, options, layout, file_out=False):
	''' Helper function to build the html for an elgrapho display. '''
	if layout == 'None':
		clean_layout = 'model'
	elif layout in LAYOUT_TYPES:
		clean_layout = f'ElGrapho.layouts.{layout}(model)'
	else:
		raise ValueError(f'Invalid layout. Must be one of {LAYOUT_TYPES}')
	if not isinstance(options, dict):
		raise TypeError('options must be a dictionary')
	if file_out:
		styling = 'style="width:100%; height:100vh"'
	else:
		styling = '' # small container for jupyter
	return _HTML_SLUG.substitute(
		ELGRAPHO_LIB=_EL_GRAPHO_LIB,
		MODEL_INSERT_HERE=_script_json(model),
		GRAPHO_OPTIONS_HERE=_script_json(options)[1:-1],  # outer braces only
		MODEL_TYPE_HERE=clean_layout,
		STYLING_INSERT_HERE=styling,
	)

def render_jup(model, options, layout):
	''' Render in jupyter a [model] with [options] and a given [layout].
	For valid formats, see pygrapho.MODEL_SCHEMA_EXAMPLE and pygrapho.OPTIONS'''
	from html import escape
	from IPython.display import display, IFrame
	# Each output needs its own container, script scope and document styles.
	contents = _render(model, options, layout, file_out=True)
	return display(IFrame(
		'about:blank',
		width=options.get('width', 500),
		height=options.get('height', 500),
		extras=['title="Interactive graph"', 'sandbox="allow-scripts"', f'srcdoc="{escape(contents)}"'],
	))

def render_file(model, options, layout, path=None, open_file=False):
	''' Render to file with a [model] with [options] and a given [layout].
	You can choose the [path] you want the file written to, and [open_file=True] if you want to see the results immediately in a browser.
	For valid formats, see pygrapho.MODEL_SCHEMA_EXAMPLE and pygrapho.OPTIONS'''
	contents = _render(model, options, layout, file_out=True)
	if path is None:
		fd, path = tempfile.mkstemp(suffix='.html')
		with os.fdopen(fd, 'w', encoding='utf-8') as out_file:
			out_file.write(contents)
		print(path)
	else:
		Path(path).write_bytes(contents.encode('utf-8'))
	if open_file:
		webbrowser.open_new(Path(path).resolve().as_uri())

def convert_networkx(nx_graph, *, labels=True):
	'''Convert a NetworkX graph. Set labels=False to omit node IDs from the display and exported data.'''
	# ElGrapho edges reference positions in the node array, not NetworkX IDs.
	positions = {key: i for i, key in enumerate(nx_graph.nodes())}
	return {
		'nodes': [{'group': 0, 'label': key} if labels else {'group': 0} for key in positions],
		'edges': [{'from':positions[u], 'to':positions[v]} for u, v in nx_graph.edges()]
	}

def _chord_model_example():
	NUM_NODES = 10000;
	NODE_RAN = range(0, NUM_NODES)
	NUM_NODES_FIRST_GROUP = round(NUM_NODES * 0.25);
	model = {
		'nodes': [{'group':(0 if n < NUM_NODES_FIRST_GROUP else 1)} for n in NODE_RAN],
		'edges': [{'from': random.randint(0, NUM_NODES-1),'to': random.randint(0, NUM_NODES-1)} for n in NODE_RAN]
	}
	return model

def _les_mis_example():
	return Path(_MYDIR, 'graph_les_mis.json').read_text(encoding='utf-8')

def _manual_example():
	return Path(_MYDIR, 'graph_small.json').read_text(encoding='utf-8')

_test_options = {
	'width': 500,
	'height': 500,
	'debug': False,
	'darkMode': True,
	'glowBlend': 0.2,
	'edgeSize': 1,
	'fillContainer': True
}

def _tests():
	render_file(_manual_example(), _test_options, 'None', open_file=True)
	render_file(_les_mis_example(), _test_options, 'ForceDirected', open_file=True)
	render_file(_chord_model_example(), _test_options, 'Chord', open_file=True)

if __name__ == '__main__':
	_tests()
