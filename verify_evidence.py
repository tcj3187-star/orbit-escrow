"""One-command evidence check: every testnet hash claimed in README,
re-queried live on Horizon. Usage: python verify_evidence.py"""
import requests

HORIZON = "https://horizon-testnet.stellar.org"
HASHES = {
    "base A create": "1bf57c969f42a2f7458db86d38efa5eeefc4fb4fe4123b7bfc688c06f3bcc312",
    "base A worker claim": "3291071e2f505ed90e79142fcc974ed1ce202a5b35566a2e12543c3e9f52eb2a",
    "base B create": "82eca207e8c013d1e3b1bdf1ef631dd011ac84feb7e86c9c3696b3fca86d533b",
    "base B poster refund": "9ec6b286f770be4fcd1f5f48b05d6b97944339a48b90785511ad1b1ff3422d44",
    "optimistic A create": "9e7a0daa5cecf39c379f4dfb3a2d4a1848dc5f8e31a539751f9ab9db6a25aee8",
    "optimistic A dispute refund": "86f44faa0bdfb63943420567764af6ad0ba1420e7551328db6a97fb598962024",
    "optimistic B create": "bf0e463a84508b0daf59f838efca2924cb725f3539029684d8a5091cd9633e9b",
    "optimistic B silence claim": "786ac560cbce8b3e7f93e6747b600bd3cd73638e58fa7c18e9049b07ac95d263",
    "tUSD create": "dd90dfec0077c33f1959bcd3465ccd45a5b43cccc9a0c8b4c1e6df17e6aa72a9",
    "tUSD worker claim": "1124e1ce693e2946aad10de830ea5f9b5dbd8579fd4143e6e633688dcb8856a9",
    "varial browser lock": "769818118726de8d4197ff9bfcef991914667f16d7d6670b546f87d87c65adde",
    "varial browser claim": "728c1c7114f1e05216507ba729beeb20b8194f6a395f52a98524cbb017946c9c",
    "varial worker-path lock": "c81634800fa0d49b2d66d4e1108a91b00eee6f67d0e1b79fabc033d5af5fe27a",
    "varial worker RELEASE claim": "e90f430b2b783a9c6495faf1c09330aa4212fb02c92f22b4cc68d27f2a39dce5",
    "circle usdc create": "1b10cb5cecccf5e57b11e4c49bffa44f6cb8628cebe4fc65c5aa325fba79081e",
    "circle usdc worker claim": "9d8204c25c4ed3b967ec1d4f412c7e3e10692400f6808ddd9277191deb1a39d3",
}

def main() -> int:
    ok = True
    for label, tx in HASHES.items():
        r = requests.get(f"{HORIZON}/transactions/{tx}", timeout=30)
        good = r.status_code == 200 and r.json().get("successful") is True
        ok &= good
        print(f"{'OK ' if good else 'FAIL'} {label}: {tx}")
        print(f"     https://stellar.expert/explorer/testnet/tx/{tx}")
    print("ALL VERIFIED" if ok else "SOME FAILED")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
