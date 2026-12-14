import unittest
from unittest.mock import Mock

from checkout import shipping, submit


class CheckoutTest(unittest.TestCase):
    def test_shipping(self):
        for amount in (99, 100, 101):
            self.assertEqual(shipping(amount), 0 if amount > 100 else 5)

    def test_success(self):
        notify = Mock()
        self.assertTrue(submit("A", lambda sku: True, notify))
        notify.assert_called_once_with("A")

    def test_timeout(self):
        notify = Mock()
        self.assertFalse(submit("A", lambda sku: False, notify))
        notify.assert_not_called()
