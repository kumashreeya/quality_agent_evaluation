def calculate_price(items, customer, promos, tax, shipping):
    subtotal = 0
    for item in items:
        price = item["price"] * item["qty"]
        if customer.get("tier") == "gold":
            price *= 0.9
        elif customer.get("tier") == "platinum":
            price *= 0.85
        if item.get("category") in promos:
            promo = promos[item["category"]]
            if promo.get("type") == "percent":
                price *= (1 - promo["value"] / 100)
            elif promo.get("type") == "fixed":
                price -= promo["value"]
                if price < 0:
                    price = 0
            elif promo.get("type") == "bogo":
                if item["qty"] >= 2:
                    free = item["qty"] // 2
                    price = item["price"] * (item["qty"] - free)
        if item.get("clearance"):
            price *= 0.5
        subtotal += price
    if customer.get("coupon"):
        coupon = customer["coupon"]
        if coupon.get("type") == "percent":
            subtotal *= (1 - coupon["value"] / 100)
        elif coupon.get("type") == "fixed":
            subtotal -= coupon["value"]
    if tax.get("enabled"):
        if not customer.get("tax_exempt"):
            subtotal += subtotal * tax.get("rate", 0)
    if shipping.get("free_threshold"):
        if subtotal < shipping["free_threshold"]:
            if shipping.get("method") == "express":
                subtotal += shipping.get("express_rate", 25)
            elif shipping.get("method") == "overnight":
                subtotal += shipping.get("overnight_rate", 50)
            elif shipping.get("method") == "international":
                if shipping.get("zone") == "A":
                    subtotal += 30
                elif shipping.get("zone") == "B":
                    subtotal += 45
                elif shipping.get("zone") == "C":
                    subtotal += 60
                else:
                    subtotal += 75
            else:
                subtotal += shipping.get("flat_rate", 10)
    if customer.get("loyalty_points", 0) > 0:
        points = customer["loyalty_points"]
        if points >= 1000:
            subtotal *= 0.95
        elif points >= 500:
            subtotal *= 0.97
        elif points >= 100:
            subtotal *= 0.99
    if customer.get("membership") == "vip":
        if subtotal > 500:
            subtotal *= 0.9
        elif subtotal > 200:
            subtotal *= 0.93
    elif customer.get("membership") == "premium":
        if subtotal > 300:
            subtotal *= 0.92
    return subtotal


def format_price(amount: int) -> str:
    return f"${amount:.2f}"


result: int = format_price(19.99)
