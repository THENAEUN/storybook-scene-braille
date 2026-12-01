"""Checks that do not import data-moving scripts or call external services."""
import ast
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_text_reader():
    tree = ast.parse((ROOT/'app.py').read_text(encoding='utf-8'))
    fn = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='extract_text_from_json')
    scope = {'json':json}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'app_text_reader','exec'),scope)
    return scope['extract_text_from_json']


class ExportReadinessTests(unittest.TestCase):
    def test_all_eight_python_sources_have_valid_syntax(self):
        scripts = list(ROOT.glob('*.py'))
        self.assertEqual(len(scripts),8)
        for path in scripts:
            ast.parse(path.read_text(encoding='utf-8'),filename=path.name)

    def test_no_literal_google_key_remains(self):
        pattern = re.compile(b'AIza'+b'[0-9A-Za-z_-]{35}')
        for path in ROOT.rglob('*'):
            if path.is_file() and '.git' not in path.parts:
                self.assertIsNone(pattern.search(path.read_bytes()),path.name)

    def test_image_info_text_is_used_before_fallback_text(self):
        data={'imageInfo':[{'srcText':'동화 본문'}],'text':'대체 본문'}
        f=io.BytesIO(json.dumps(data,ensure_ascii=False).encode('utf-8'))
        self.assertEqual(load_text_reader()(f),'동화 본문')

    def test_simple_text_key_and_example_are_readable(self):
        reader=load_text_reader()
        self.assertEqual(reader(io.BytesIO(b'{"text":"example"}')),'example')
        with (ROOT/'examples/page001.json').open('rb') as f:
            self.assertTrue(reader(f))

    def test_invalid_json_returns_error_instead_of_crashing(self):
        result=load_text_reader()(io.BytesIO(b'not json'))
        self.assertTrue(result.startswith('JSON 오류:'))

    def test_environment_and_weights_are_ignored_but_template_is_kept(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            (folder/'.gitignore').write_bytes((ROOT/'.gitignore').read_bytes())
            subprocess.run(['git','init','-q'],cwd=folder,check=True,capture_output=True)
            p=subprocess.run(['git','check-ignore','--stdin'],cwd=folder,text=True,input='.env\n.env.example\ncaption_model.pth\n.venv/a\n',capture_output=True,check=False)
            self.assertEqual(set(p.stdout.splitlines()),{'.env','caption_model.pth','.venv/a'})


if __name__=='__main__':
    unittest.main()
