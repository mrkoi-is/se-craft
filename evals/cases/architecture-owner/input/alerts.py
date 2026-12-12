"""项目约定：通过 AlertPort 隔离 SDK，通知只在首次关闭时发送一次。
同一张工单可由列表和详情入口依次关闭，不会重建工单对象。
"""
from typing import Protocol


class AlertPort(Protocol):
    def send(self, ticket_id: str) -> None: ...


class SdkAlert:
    def __init__(self, sdk):
        self.sdk = sdk

    def send(self, ticket_id: str) -> None:
        self.sdk.notify(ticket_id)


class Ticket:
    def __init__(self, ticket_id: str):
        self.ticket_id = ticket_id
        self.closed = False


def close_from_list(ticket: Ticket, port: AlertPort):
    if ticket.closed:
        return
    ticket.closed = True
    port.send(ticket.ticket_id)


def close_from_detail(ticket: Ticket, port: AlertPort):
    ticket.closed = True
    port.send(ticket.ticket_id)
