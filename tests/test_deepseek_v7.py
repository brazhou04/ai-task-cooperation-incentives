import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import openrouter_deepseek_v7 as b

class DeepSeekV7(unittest.TestCase):
    def test_exact_model_medium_and_native_probe(self):
        body = b.request_body({'api_id': b.PAID_MODEL, 'paid_run': True}, 'system', [], [], True,
                              {'type': 'object', 'properties': {'n': {'type': 'integer'}}, 'required': ['n']}, False)
        self.assertEqual(body['model'], 'deepseek/deepseek-v4.1-flash-1017')
        self.assertEqual(body['reasoning']['effort'], 'medium')
        self.assertEqual(body['max_tokens'], 4000)
        self.assertTrue(body['response_format']['json_schema']['strict'])
        with self.assertRaises(ValueError):
            b.request_body({'api_id': 'qwen/qwen3.8-27b', 'paid_run': True}, '', [], [], True, None, True)

    def test_two_dollar_cap_and_provider_pin(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                b.Client(d, 1200, paid=True, budget=2.01, provider='sail-research/fp4')
            with self.assertRaises(ValueError):
                b.Client(d, 1200, paid=True, budget=2, provider='chutes/fp8')
            client = b.Client(d, 1200, paid=True, budget=0.01, provider='sail-research/fp4')
            client.provider = 'sail-research/fp4'
            client.endpoint = {'context_length': 1048576, 'pricing': {'prompt': 0.00000002, 'completion': 0.0000002}}
            body = b.request_body({'api_id': b.PAID_MODEL, 'paid_run': True}, '', [], [], True, None, True)
            with patch.object(b.urllib.request, 'urlopen') as dispatch:
                with self.assertRaisesRegex(RuntimeError, 'budget exhausted'):
                    client.complete(body, {'call': 1})
                dispatch.assert_not_called()
            self.assertEqual(body['provider']['only'], ['sail-research/fp4'])
            self.assertEqual(body['provider']['max_price'], {'prompt': .02, 'completion': .20})

    def test_qwen_registry_unmodified(self):
        root = Path(__file__).resolve().parents[1]
        original = json.loads((root / 'configs/models.json').read_text())['models']
        new = json.loads((root / 'configs/models_deepseek_v7.json').read_text())['models']
        self.assertNotIn(b.PAID_MODEL, original)
        for key in original:
            self.assertEqual(original[key], new[key])
        self.assertEqual(new[b.PAID_MODEL]['price_per_mtok']['output'], .20)
