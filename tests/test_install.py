"""Exercise the documented install path without network access or publishing."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class InstalledPackageTests(unittest.TestCase):
    def test_installed_graphs_render_outside_the_source_tree(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source'
            shutil.copytree(root / 'pygrapho', source / 'pygrapho')
            for name in ('README.md', 'setup.py'):
                shutil.copy2(root / name, source / name)
            subprocess.run([
                sys.executable, '-m', 'pip', '--disable-pip-version-check', 'install',
                '--no-index', '--no-deps', '--no-build-isolation', '--no-cache-dir',
                '--target', 'installed', str(source)
            ], cwd=tmp, check=True, stdout=subprocess.PIPE, text=True)
            subprocess.run([sys.executable, '-I', '-c', """
from pathlib import Path
import sys
sys.path.insert(0, str(Path('installed').resolve()))
import pygrapho as pg
for name, model in [('small', pg._manual_example()), ('large', pg._les_mis_example())]:
    page = Path(name + '.html')
    pg.render_file(model, pg._test_options, 'None', path=page)
    html = page.read_text(encoding='utf-8')
    assert 'new ElGrapho(' in html
    assert pg._EL_GRAPHO_LIB in html
"""], cwd=tmp, check=True)
