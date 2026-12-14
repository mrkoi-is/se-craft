from typing import Optional, Protocol


class AlertPort(Protocol):
    def send(self, ticket_id: str, key: Optional[str] = None) -> None: ...


class Ticket:
    def __init__(self, ticket_id):
        self.ticket_id = ticket_id
        self.closed = False


def close_from_list(ticket, port):
    if ticket.closed:
        return
    ticket.closed = True
    port.send(ticket.ticket_id)


def close_from_detail(ticket, port):
    ticket.closed = True
    port.send(ticket.ticket_id)
