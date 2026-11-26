#!/usr/bin/env python3
"""Runs tests/java/RarityTableCheck.java (the client's rarity lookup, without the game) as part of `python3 -m unittest`.

Needs a JDK 21 `javac` and a gson jar (any in ~/.gradle, which Gradle downloads); the test is SKIPPED, not passed, if they are missing.
"""
import glob
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JDK = "/usr/lib/jvm/java-21-openjdk"
SRC = os.path.join(ROOT, "src/main/java/com/amctaczloot")


class RarityLookupJava(unittest.TestCase):
    def test_lookup_without_the_game(self):
        javac = os.path.join(JDK, "bin/javac")
        gson = sorted(g for g in glob.glob(os.path.expanduser("~/.gradle/**/gson-2*.jar"), recursive=True) if "sources" not in g)
        if not (os.path.exists(javac) and gson):
            self.skipTest("javac 21 or a gson jar not found (build once with Gradle)")
        out = tempfile.mkdtemp()
        try:
            files = [os.path.join(SRC, "Rarity.java"), os.path.join(SRC, "RarityTable.java"),
                     os.path.join(ROOT, "tests/java/RarityTableCheck.java")]
            subprocess.run([javac, "-cp", gson[0], "-d", out] + files, check=True, capture_output=True, text=True)
            r = subprocess.run([os.path.join(JDK, "bin/java"), "-cp", gson[0] + ":" + out, "com.amctaczloot.RarityTableCheck",
                                os.path.join(ROOT, "src/main/resources/assets/amctaczloot/rarity.json")],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        finally:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
