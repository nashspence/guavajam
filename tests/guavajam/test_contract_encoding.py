"""One shared finite encoding keeps native promises stable across consumers."""
import unittest
from guavajam.contracts.encoding import canonical,digest,EncodingError,MAX_DEPTH


class ContractEncodingTests(unittest.TestCase):
    def test_exact_utf8_sorted_keys_and_integer_boolean_distinction(self):
        self.assertEqual(b'{"a":1,"b":true,"text":"\xc3\xa9"}\n',
                         canonical({"text":"é","b":True,"a":1}))
        self.assertNotEqual(canonical(True),canonical(1))
        self.assertEqual(64,len(digest(canonical(None))))

    def test_floats_nonfinite_values_and_non_text_mapping_keys_fail(self):
        for value in (1.0,float("nan"),float("inf"),{1:"value"},("tuple",),{1,2}):
            with self.subTest(kind=type(value).__name__),self.assertRaises(EncodingError):
                canonical(value)

    def test_mapping_order_has_no_effect_but_sequence_order_does(self):
        self.assertEqual(canonical({"b":2,"a":1}),canonical({"a":1,"b":2}))
        self.assertNotEqual(canonical([1,2]),canonical([2,1]))

    def test_depth_is_bounded_and_never_silently_truncated(self):
        value=None
        for _ in range(MAX_DEPTH):
            value=[value]
        canonical(value)
        with self.assertRaises(EncodingError):
            canonical([value])

    def test_absence_null_and_empty_containers_remain_distinct(self):
        values=[{},{"value":None},{"value":[]},{"value":{}}]
        self.assertEqual(len(values),len({canonical(v) for v in values}))
