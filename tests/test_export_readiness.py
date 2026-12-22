"""Checks that do not import data-moving scripts or call external services."""
import ast
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# 원래 8개 스크립트의 새 위치 (common 모듈은 별도)
SCRIPTS = [
    'app/app.py', 'app/inference.py',
    'data_prep/organize_files.py', 'data_prep/resize_overwrite_all.py',
    'data_prep/relabel_blip2.py', 'data_prep/preprocess_text.py',
    'training/dataset.py', 'training/train.py',
]


def load_text_reader():
    tree = ast.parse((ROOT/'app/app.py').read_text(encoding='utf-8'))
    fn = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='extract_text_from_json')
    scope = {'json':json}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'app_text_reader','exec'),scope)
    return scope['extract_text_from_json']


class ExportReadinessTests(unittest.TestCase):
    def test_all_eight_python_sources_have_valid_syntax(self):
        self.assertEqual(list(ROOT.glob('*.py')),[])
        scripts = [ROOT/rel for rel in SCRIPTS]
        self.assertEqual(len(scripts),8)
        for path in scripts + list((ROOT/'common').glob('*.py')):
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


class CommonModuleTests(unittest.TestCase):
    def test_default_prompt_is_console_prompt_and_app_prompt_is_alternative(self):
        from common import prompts
        self.assertEqual(prompts.DEFAULT_PROMPT_KIND,'console')
        self.assertEqual(prompts.APP_GEMINI_MODEL,'gemini-2.5-flash')
        self.assertEqual(prompts.CONSOLE_GEMINI_MODEL,'models/gemini-flash-latest')
        default=prompts.build_scene_prompt('{괄호} 본문')
        self.assertEqual(default,prompts.build_scene_prompt('{괄호} 본문',kind='console'))
        self.assertIn("'동화 삽화 전문 해설사'",default)
        self.assertIn('**환각 방지:**',default)
        self.assertIn('"{괄호} 본문"',default)
        alt=prompts.build_scene_prompt('본문',kind='app')
        self.assertIn("'화면 해설사'",alt)
        self.assertIn('(~해요)',alt)
        self.assertIn('2~3문장',alt)
        self.assertIn('"본문"',alt)

    def test_scripts_use_common_prompts_without_inline_copies(self):
        app=(ROOT/'app/app.py').read_text(encoding='utf-8')
        inf=(ROOT/'app/inference.py').read_text(encoding='utf-8')
        self.assertIn('prompt = build_scene_prompt(context_text)\n',app)
        self.assertIn('prompt = build_scene_prompt(story_text)\n',inf)
        for src in (app,inf):
            self.assertNotIn('prompt = f"""',src)
            self.assertNotIn('def convert_to_braille',src)
            self.assertNotIn('def text_to_braille',src)

    def test_braille_helpers_keep_original_behavior(self):
        from common import braille
        fake=types.ModuleType('braillify')
        fake.translate_to_unicode=lambda text:'<'+text+'>'
        with mock.patch.dict(sys.modules,{'braillify':fake}):
            self.assertEqual(braille.convert_to_braille(' 가\n나 '),'<가 나>')
            self.assertEqual(braille.convert_to_braille('\n'),'')
            self.assertEqual(braille.text_to_braille('가\n'),'<가\n>')
        with mock.patch.dict(sys.modules,{'braillify':None}):
            self.assertEqual(braille.text_to_braille('가'),'[오류] braillify가 설치되지 않았습니다.')

    def test_hard_coded_paths_live_only_in_common_config(self):
        for rel in SCRIPTS:
            self.assertNotIn('D:\\',(ROOT/rel).read_text(encoding='utf-8'),rel)
        from common import config
        self.assertEqual(config.TARGET_SIZE,(224,224))
        self.assertEqual(config.BLIP_CAPTION_KEY,'caption')
        cfg=(ROOT/'common/config.py').read_text(encoding='utf-8')
        self.assertEqual(cfg.count('TRAIN_IMAGES_FOLDER ='),1)
        self.assertEqual(cfg.count('VAL_IMAGES_FOLDER ='),1)
        self.assertIn('확인 필요',cfg)

    def test_blip_labels_use_caption_key_for_train_and_validation(self):
        relabel=(ROOT/'data_prep/relabel_blip2.py').read_text(encoding='utf-8')
        prep=(ROOT/'data_prep/preprocess_text.py').read_text(encoding='utf-8')
        self.assertIn('{BLIP_CAPTION_KEY: caption_ko}',relabel)
        self.assertNotIn('"srcText"',relabel)
        self.assertIn('generate_new_labels(IMAGE_FOLDER, OUTPUT_FOLDER)',relabel)
        self.assertIn('generate_new_labels(VAL_IMAGE_FOLDER, VAL_OUTPUT_FOLDER)',relabel)
        self.assertIn(".get(BLIP_CAPTION_KEY)",prep)
        self.assertIn('y_val_folder = Y_VAL_NEW_FOLDER',prep)


if __name__=='__main__':
    unittest.main()
