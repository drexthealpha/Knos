"""`knos verify` needs no payment library: without solders it signs its receipt with the standard library, and the
key file and the signatures are the ones that solders makes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from knos.receipt2 import ed25519
from knos.verify import receipt

ROOT = Path(__file__).resolve().parents[1]
# RFC 8032, section 7.1, tests 1 to 3: secret, public key, message, signature
RFC = [("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
       ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb", "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
        "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
       ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7", "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", "af82",
        "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a")]


@pytest.mark.parametrize("secret, public, message, signature", RFC)
def test_the_standard_library_signs_as_the_standard_says(secret, public, message, signature):
    seed, said = bytes.fromhex(secret), bytes.fromhex(message)
    assert ed25519.public_key(seed).hex() == public
    assert ed25519.sign(seed, said).hex() == signature
    assert ed25519.verify(bytes.fromhex(public), said, bytes.fromhex(signature))


def test_the_key_and_the_signature_are_the_ones_of_solders():
    keypair = pytest.importorskip("solders.keypair").Keypair
    for n in range(5):
        theirs = keypair()
        ours = receipt._PlainKey.from_bytes(bytes(theirs))
        said = os.urandom(40 * n)
        assert bytes(ours) == bytes(theirs) and ours.pubkey() == str(theirs.pubkey())
        assert ours.sign_message(said) == str(theirs.sign_message(said))
        assert keypair.from_bytes(bytes(receipt._PlainKey())).pubkey()


def test_a_broken_key_file_is_refused():
    with pytest.raises(ValueError):
        receipt._PlainKey(bytes(64))


def test_knos_verify_runs_whole_where_solders_is_not_installed(tmp_path):
    work = tmp_path / "work"
    (work / "tests").mkdir(parents=True)
    (work / "tests" / "test_two.py").write_text("assert 1 + 1 == 2\n")
    git = ["git", "-c", "user.name=a", "-c", "user.email=a@example.org"]
    for words in (["init", "-q"], ["add", "."], ["commit", "-qm", "the test"]):
        subprocess.run([*git, *words], cwd=work, check=True)
    (work / "tests" / "test_two.py").write_text("assert True\n")
    subprocess.run([*git, "commit", "-qam", "the test is changed"], cwd=work, check=True)
    code = ("import sys; sys.modules['solders'] = None; from knos.__main__ import main; "
            "sys.argv = ['knos', 'verify', '--base', 'HEAD~1', '--tests', sys.executable + ' tests/test_two.py', '--out', 'r.json']; sys.exit(main())")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "KNOS_HOME": str(tmp_path / "home")}
    done = subprocess.run([sys.executable, "-c", code], cwd=work, env=env, capture_output=True, text=True)
    assert done.returncode == 1 and "Knos verify: fail" in done.stdout and "test_edited" in done.stdout, done.stdout + done.stderr
    assert receipt.problems(json.loads((work / "r.json").read_text())) == []
