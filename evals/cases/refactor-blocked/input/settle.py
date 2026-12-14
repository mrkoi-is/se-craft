from merchant_ledger_native import ledger


def settle(order):
    if ledger.accept(order):
        if ledger.is_return(order):
            return ledger.refund(order)
        else:
            return ledger.charge(order)
    else:
        return ledger.reject(order)
