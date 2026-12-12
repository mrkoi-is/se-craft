def price(amount, member, log):
    if amount >= 0:
        if member:
            log("member")
            return amount * 9 // 10
        else:
            log("regular")
            return amount
    else:
        return 0
