import json
import tempfile
import unittest
from pathlib import Path

from abiextract.abi import (
    AbiError,
    canonical_signature,
    canonical_type,
    load_abi,
    parse_abi,
    select_entries,
)
from abiextract.keccak import keccak256

SAMPLE_ABI = [
    {
        "type": "function",
        "name": "transfer",
        "inputs": [{"type": "address"}, {"type": "uint256"}],
        "outputs": [{"type": "bool"}],
    },
    {
        "type": "function",
        "name": "balanceOf",
        "inputs": [{"type": "address"}],
        "outputs": [{"type": "uint256"}],
    },
    {
        "type": "event",
        "name": "Transfer",
        "inputs": [
            {"type": "address", "indexed": True},
            {"type": "address", "indexed": True},
            {"type": "uint256", "indexed": False},
        ],
    },
    {"type": "constructor", "inputs": []},
]


class KeccakTest(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(
            keccak256(b"").hex(),
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470",
        )

    def test_short_input(self):
        self.assertEqual(
            keccak256(b"abc").hex(),
            "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45",
        )


class SignatureTest(unittest.TestCase):
    def test_plain_parameters(self):
        signature = canonical_signature(
            "transfer",
            [{"type": "address"}, {"type": "uint256"}],
        )
        self.assertEqual(signature, "transfer(address,uint256)")

    def test_tuple_components(self):
        param = {"type": "tuple", "components": [{"type": "uint256"}, {"type": "address"}]}
        self.assertEqual(canonical_type(param), "(uint256,address)")

    def test_tuple_array(self):
        param = {"type": "tuple[]", "components": [{"type": "bytes32"}, {"type": "bool"}]}
        self.assertEqual(canonical_type(param), "(bytes32,bool)[]")


class LoadAbiTest(unittest.TestCase):
    def write_abi(self, payload):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "token.abi.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_function_selector(self):
        entries = load_abi(self.write_abi(SAMPLE_ABI))
        by_name = {entry.name: entry for entry in entries}
        self.assertEqual(by_name["transfer"].selector, "0xa9059cbb")

    def test_event_topic(self):
        entries = load_abi(self.write_abi(SAMPLE_ABI))
        by_name = {entry.name: entry for entry in entries}
        self.assertEqual(
            by_name["Transfer"].topic,
            "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
        )

    def test_constructor_is_skipped(self):
        entries = parse_abi(SAMPLE_ABI)
        self.assertEqual(
            [entry.name for entry in entries],
            ["transfer", "balanceOf", "Transfer"],
        )

    def test_missing_file(self):
        with self.assertRaises(AbiError):
            load_abi(Path("does-not-exist.abi.json"))

    def test_object_payload_rejected(self):
        with self.assertRaises(AbiError):
            load_abi(self.write_abi({"abi": []}))

    def test_select_entries_filters_by_name(self):
        entries = parse_abi(SAMPLE_ABI)
        chosen = select_entries(entries, functions=False, events=True, name="trans")
        self.assertEqual([entry.name for entry in chosen], ["Transfer"])

    def test_select_entries_defaults_to_all(self):
        entries = parse_abi(SAMPLE_ABI)
        self.assertEqual(len(select_entries(entries)), 3)


if __name__ == "__main__":
    unittest.main()
