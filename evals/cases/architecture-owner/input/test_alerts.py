from unittest.mock import Mock
from alerts import Ticket, close_from_list


def test_duplicate_list_action():
    port = Mock()
    ticket = Ticket("example")
    close_from_list(ticket, port)
    close_from_list(ticket, port)
    port.send.assert_called_once_with("example")
