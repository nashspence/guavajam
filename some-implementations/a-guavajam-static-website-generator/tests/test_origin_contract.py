"""The native origin converter declares and executes its bounded normalization policy."""
from contextlib import redirect_stderr
import io
import unittest

from a_guavajam_static_website_generator.contracts.cli import CONVERTERS,renderer
from a_guavajam_static_website_generator.contracts.origin import SITE_ORIGIN,normalize_site_origin


class OriginContractTests(unittest.TestCase):
    def test_runtime_normalization_consumes_the_declared_default_ports_and_origin_paths(self):
        self.assertIs(SITE_ORIGIN,CONVERTERS[normalize_site_origin])
        self.assertEqual((("http",80),("https",443)),SITE_ORIGIN.parameter("default_ports"))
        self.assertEqual(("","/"),SITE_ORIGIN.parameter("allowed_paths"))
        self.assertIsNone(normalize_site_origin(None))
        for text,expected in (
            ("https://EXAMPLE.test:443/","https://example.test"),
            ("http://EXAMPLE.test:80","http://example.test"),
            ("https://example.test:8443/","https://example.test:8443"),
            ("http://[::1]:8080/","http://[::1]:8080"),
            ("https://bücher.example/","https://xn--bcher-kva.example"),
        ):
            with self.subTest(text=text):self.assertEqual(expected,normalize_site_origin(text))

    def test_invalid_boundaries_and_nonorigin_locations_are_rejected(self):
        for text in ("","//example.test","ftp://example.test","https://user@example.test",
                     "https://user:password@example.test","https://example.test/path",
                     "https://example.test/?query","https://example.test/#fragment",
                     "https://example.test:invalid","https://example.test:65536",
                     "https://example.test\\path","https://example.test\n","https://example.test\x00"):
            with self.subTest(text=text),self.assertRaises(ValueError):normalize_site_origin(text)

    def test_the_actual_argparse_boundary_applies_conversion_and_reports_invalid_input(self):
        parser=renderer(prog="example-generator render")
        required=["--repo",".","--revision","a"*40,"--output","new","--unsigned-preview"]
        self.assertEqual("https://example.test",parser.parse_args([*required,"--site-origin","https://EXAMPLE.test:443/"]).site_origin)
        self.assertIsNone(parser.parse_args(required).site_origin)
        with redirect_stderr(io.StringIO()) as error:
            with self.assertRaises(SystemExit) as result:parser.parse_args([*required,"--site-origin","file:///private"])
        self.assertEqual(2,result.exception.code)
        self.assertIn("--site-origin",error.getvalue())
        self.assertIn("invalid",error.getvalue())
