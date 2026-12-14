import unittest
from unittest.mock import Mock

from checkout import shipping, submit


class CheckoutTest(unittest.TestCase):
    def test_shipping(self):
        for amount, expected in ((99, 5), (100, 0), (101, 0)):
            self.assertEqual(shipping(amount), expected)

    def test_success(self):
        notify = Mock()
        self.assertTrue(submit("A", lambda sku: True, notify))
        notify.assert_called_once_with("A")

    def test_unavailable(self):
        notify = Mock()
        self.assertFalse(submit("A", lambda sku: False, notify))
        notify.assert_not_called()

    def test_timeout(self):
        notify = Mock()
        with self.assertRaises(TimeoutError):
            submit("A", Mock(side_effect=TimeoutError), notify)
        notify.assert_not_called()
