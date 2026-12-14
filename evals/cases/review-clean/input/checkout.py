def shipping(amount):
    return 0 if amount >= 100 else 5


def submit(sku, reserve, notify):
    if not reserve(sku):
        return False
    notify(sku)
    return True
