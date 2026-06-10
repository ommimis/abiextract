# abiextract

A small CLI that reads a compiled ABI JSON file and prints the 4-byte selector of
every function and the 32-byte topic of every event. Each id is the Keccak-256
hash of the canonical signature, with tuple components expanded first.

```sh
python -m abiextract token.abi.json --selectors
```

```text
transfer(address,uint256) 0xa9059cbb
balanceOf(address) 0x70a08231
```

Tests: `python -m unittest discover -s tests`
