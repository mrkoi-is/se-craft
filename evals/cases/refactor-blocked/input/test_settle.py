import unittest
from pathlib import Path

from settle import settle
from merchant_ledger_native import replay


class SettlementTest(unittest.TestCase):
    def test_signed_batch(self):
        actual, expected = replay(Path("signed.rec"), settle)
        self.assertEqual(actual, expected)
