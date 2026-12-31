import unittest

from abiextract.abi import canonical_signature, canonical_type


class NestedTupleTest(unittest.TestCase):
    def test_nested_components(self):
        param = {
            "type": "tuple[2]",
            "components": [
                {"type": "address"},
                {"type": "tuple", "components": [{"type": "uint256"}, {"type": "bytes"}]},
            ],
        }
        self.assertEqual(canonical_type(param), "(address,(uint256,bytes))[2]")

    def test_signature_keeps_array_suffix(self):
        inputs = [
            {"type": "uint256[]"},
            {"type": "tuple", "components": [{"type": "bool"}]},
        ]
        self.assertEqual(canonical_signature("batch", inputs), "batch(uint256[],(bool))")


if __name__ == "__main__":
    unittest.main()
