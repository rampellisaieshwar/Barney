import importlib.util
import json
import sys
import types
import unittest
from threading import Event
from pathlib import Path
from unittest.mock import patch

module_file = Path(__file__).resolve().parents[1] / 'core' / 'reel_factcheck.py'
if not module_file.exists():
    module_file = Path(__file__).with_name('reel_factcheck.py')
spec = importlib.util.spec_from_file_location('reel_factcheck', module_file)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class Tests(unittest.TestCase):
    def setUp(self):
        self.modules = patch.dict(sys.modules, {'core': types.ModuleType('core'),
            'core.llm': types.SimpleNamespace(get_client=lambda: None),
            'core.tools': types.SimpleNamespace(web_search=lambda query: {})})
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def test_reel_url_canonicalization(self):
        self.assertEqual(mod.find_reel('Check https://www.instagram.com/reel/Ab_12/?igsh=track'), 'https://www.instagram.com/reel/Ab_12/')
        self.assertIsNone(mod.find_reel('https://instagram.com.evil.test/reel/Ab12/'))
        self.assertEqual(mod.find_reel('https://www.instagram.com/p/DgZCFrHkhNa/?foo=bar'), 'https://www.instagram.com/p/DgZCFrHkhNa/')

    def test_worker_refreshes_status_until_result_is_ready(self):
        pulse = Event()
        def slow_check(url):
            self.assertTrue(pulse.wait(2))
            return {'answer': 'checked'}
        with patch.object(mod, 'check_reel', slow_check):
            result = mod.check_reel_with_heartbeat('reel', pulse.set, interval=0.01)
        self.assertEqual(result, {'answer': 'checked'})

    @patch.object(mod.subprocess, 'run')
    def test_unavailable_video_does_not_guess(self, run):
        run.return_value.returncode = 1
        result = mod.check_reel('https://www.instagram.com/reel/Ab12/', client=object(), search=lambda _: {})
        self.assertIn('Unable to access', result['answer'])
        self.assertEqual(result['confidence'], 0.0)

    @patch.object(mod, '_json_reply')
    @patch.object(mod, '_extract_text', return_value=('visible claim', 'OCR sampled 1 frames.'))
    @patch.object(mod, '_extract_audio', return_value=('spoken claim', 'Speech transcribed with Whisper.'))
    @patch.object(mod.subprocess, 'run')
    def test_speech_and_ocr_both_reach_claim_extraction(self, run, audio, ocr, reply):
        def download(cmd, **kwargs):
            output = Path(cmd[cmd.index('-o') + 1].replace('%(ext)s', 'mp4'))
            output.write_bytes(b'video')
            output.with_suffix('.info.json').write_text(json.dumps({'description': 'caption'}))
            return types.SimpleNamespace(returncode=0)
        run.side_effect = download
        reply.side_effect = [{'claims': [{'claim': 'claim', 'search_query': 'claim'}]}, {'assessment': 'Unverified [1]'}]
        result = mod.check_reel('https://www.instagram.com/reel/Ab12/', client=object(), search=lambda _: {'results': [{'url': 'https://example.org/evidence', 'title': 'Evidence', 'snippet': 'snippet'}]})
        prompt = reply.call_args_list[0].args[1]
        self.assertIn('spoken claim', prompt)
        self.assertIn('visible claim', prompt)
        self.assertIn('caption', prompt)
        self.assertIn('https://example.org/evidence', result['answer'])
        self.assertIn('OCR sampled', result['answer'])

    @patch.object(mod, '_json_reply')
    @patch.object(mod, '_extract_text', return_value=('visible claim', 'OCR sampled 1 frames.'))
    @patch.object(mod, '_extract_audio', return_value=('', 'Audio could not be extracted; the Reel may be silent.'))
    @patch.object(mod.subprocess, 'run')
    def test_silent_reel_still_checks_ocr(self, run, audio, ocr, reply):
        def download(cmd, **kwargs):
            Path(cmd[cmd.index('-o') + 1].replace('%(ext)s', 'mp4')).write_bytes(b'video')
            return types.SimpleNamespace(returncode=0)
        run.side_effect = download
        reply.return_value = {'claims': []}
        result = mod.check_reel('https://www.instagram.com/reel/Ab12/', client=object(), search=lambda _: {})
        self.assertIn('Unverified', result['answer'])
        self.assertIn('visible claim', reply.call_args.args[1])
        self.assertIn('may be silent', result['answer'])

    @patch.object(mod.shutil, 'which', return_value=None)
    def test_missing_ocr_is_reported(self, which):
        text, status = mod._extract_text(Path('/tmp/video.mp4'), Path('/tmp'))
        self.assertEqual(text, '')
        self.assertIn('Tesseract is unavailable', status)

if __name__ == '__main__':
    unittest.main()
