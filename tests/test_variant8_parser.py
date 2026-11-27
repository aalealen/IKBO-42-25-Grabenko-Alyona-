"""РўРµСЃС‚С‹ РєРѕРЅСЃС‚СЂСѓРєС†РёР№ РІР°СЂРёР°РЅС‚Р° 8."""

import unittest

from src.variant8_main import ConfigurationError, convert_text


class ParserTests(unittest.TestCase):
    def test_integer(self):
        self.assertEqual(convert_text("count = 42"), {"count": 42})

    def test_negative_integer(self):
        self.assertEqual(convert_text("offset = -12"), {"offset": -12})

    def test_decimal_and_leading_dot(self):
        result = convert_text("first = 12.50\nsecond = .75\nthird = 8.")
        self.assertEqual(result, {"first": 12.5, "second": 0.75, "third": 8.0})

    def test_exponent(self):
        result = convert_text("small = 1.5e-3\nlarge = 2E+4")
        self.assertEqual(result, {"small": 0.0015, "large": 20000.0})

    def test_string_and_escaped_characters(self):
        result = convert_text('title = "Hello \\\"world\\\""')
        self.assertEqual(result, {"title": 'Hello "world"'})

    def test_array(self):
        self.assertEqual(convert_text("ports = (80, 443, 8080)"),
                         {"ports": [80, 443, 8080]})

    def test_nested_arrays(self):
        source = 'matrix = ((1, 2), (3, 4), ("x", (5, 6)))'
        self.assertEqual(convert_text(source),
                         {"matrix": [[1, 2], [3, 4], ["x", [5, 6]]]})

    def test_single_line_comment(self):
        self.assertEqual(convert_text("% comment\nvalue = 7 % tail"),
                         {"value": 7})

    def test_constant_reference(self):
        source = "base = 8000\nport = @[base]"
        self.assertEqual(convert_text(source), {"base": 8000, "port": 8000})

    def test_reference_inside_nested_array(self):
        source = "base = 10\nvalues = (1, @[base], ( @[base] ))"
        self.assertEqual(convert_text(source),
                         {"base": 10, "values": [1, 10, [10]]})

    def test_forward_reference(self):
        self.assertEqual(convert_text("copy = @[source]\nsource = 15"),
                         {"copy": 15, "source": 15})

    def test_undefined_constant(self):
        with self.assertRaisesRegex(
            ConfigurationError, "РЅРµРѕР±СЉСЏРІР»РµРЅ"
        ):
            convert_text("value = @[missing]")

    def test_duplicate_constant(self):
        with self.assertRaisesRegex(ConfigurationError, "РїРѕРІС‚РѕСЂРЅРѕ"):
            convert_text("value = 1\nvalue = 2")

    def test_cyclic_reference(self):
        with self.assertRaisesRegex(
            ConfigurationError, "Р¦РёРєР»РёС‡РµСЃРєР°СЏ"
        ):
            convert_text("first = @[second]\nsecond = @[first]")

    def test_missing_closing_parenthesis(self):
        with self.assertRaisesRegex(
            ConfigurationError, "РЎРёРЅС‚Р°РєСЃРёС‡РµСЃРєР°СЏ РѕС€РёР±РєР°"
        ):
            convert_text("items = (1, 2")

    def test_trailing_comma_is_invalid(self):
        with self.assertRaises(ConfigurationError):
            convert_text("items = (1, 2,)")

    def test_invalid_identifier(self):
        with self.assertRaises(ConfigurationError):
            convert_text("1value = 10")


if __name__ == "__main__":
    unittest.main()

