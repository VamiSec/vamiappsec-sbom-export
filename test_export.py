"""Exercise the shared download client without connecting to a tenant."""

import importlib.util
import io
import json
import os
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sbom_export", ROOT / "export.py")
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


class ExportTest(unittest.TestCase):
    def test_existing_documents_and_failed_replacement(self):
        examples = {
            "spdx": {"spdxVersion": "SPDX-2.3", "name": "fixture"},
            "cyclonedx": {"bomFormat": "CycloneDX", "specVersion": "1.6"},
        }
        starting_dir = Path.cwd()
        with tempfile.TemporaryDirectory() as working_dir:
            try:
                os.chdir(working_dir)
                for fmt, sample in examples.items():
                    with self.subTest(format=fmt):
                        env = {
                            "VAMIAPPSEC_BASE_URL": "https://example.test",
                            "VAMIAPPSEC_TOKEN": "fixture-only",
                            "VAMIAPPSEC_SBOM_ID": "17",
                            "VAMIAPPSEC_SBOM_FORMAT": fmt,
                        }
                        payload = json.dumps(sample).encode()
                        with patch.dict(os.environ, env), patch.object(client, "build_opener") as mock:
                            opener = mock.return_value
                            opener.open.return_value = self.response(fmt, payload)
                            target = client.export()
                            self.assertEqual(target.read_bytes(), payload)
                            request = opener.open.call_args.args[0]
                            self.assertEqual(request.get_method(), "GET")
                            self.assertEqual(request.full_url, f"https://example.test/api/sboms/17/export?format={fmt}")
                            self.assertEqual(request.get_header("Authorization"), "Bearer fixture-only")
                            opener.open.return_value = self.response(fmt, b"{}")
                            with self.assertRaises(ValueError):
                                client.export()
                            self.assertEqual(target.read_bytes(), payload)
            finally:
                os.chdir(starting_dir)

    @staticmethod
    def response(fmt, body):
        stream = io.BytesIO(body)
        stream.headers = Message()
        stream.headers["Content-Type"] = client.FORMATS[fmt][0]
        return stream

    def test_redirect_is_refused(self):
        redirect = client.NoRedirect().redirect_request(None, None, 302, "", None, "https://other.example.test/")
        self.assertIsNone(redirect)


if __name__ == "__main__":
    unittest.main()
