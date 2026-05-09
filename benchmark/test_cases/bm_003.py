def process_order(order, inventory, payment, shipping):
    result = {"status": "unknown"}
    if order is not None:
        if order.get("type") == "standard":
            if order.get("items"):
                for item in order["items"]:
                    if item["id"] in inventory:
                        if inventory[item["id"]] >= item["qty"]:
                            if payment.get("method") == "card":
                                if payment.get("verified"):
                                    if payment["amount"] >= order["total"]:
                                        if shipping.get("address"):
                                            if shipping.get("method") == "express":
                                                if order["total"] > 100:
                                                    result["shipping"] = 0
                                                else:
                                                    result["shipping"] = 15
                                            elif shipping.get("method") == "standard":
                                                result["shipping"] = 5
                                            result["status"] = "approved"
                                        else:
                                            result["status"] = "needs_address"
                                    else:
                                        result["status"] = "insufficient_payment"
                                else:
                                    result["status"] = "unverified"
                            elif payment.get("method") == "invoice":
                                if order.get("customer_type") == "business":
                                    if order["total"] < 10000:
                                        result["status"] = "approved"
                                    else:
                                        result["status"] = "needs_approval"
                        else:
                            result["status"] = "out_of_stock"
        elif order.get("type") == "subscription":
            if order.get("plan") in ["basic", "pro", "enterprise"]:
                if payment.get("recurring"):
                    result["status"] = "active"
        elif order.get("type") == "wholesale":
            if order.get("quantity", 0) >= 100:
                if payment.get("method") == "wire":
                    if payment.get("verified"):
                        if order.get("contract_id"):
                            result["status"] = "approved"
                            if order["quantity"] >= 1000:
                                result["discount"] = 0.15
                            elif order["quantity"] >= 500:
                                result["discount"] = 0.10
                            else:
                                result["discount"] = 0.05
                        else:
                            result["status"] = "needs_contract"
                    else:
                        result["status"] = "wire_unverified"
                elif payment.get("method") == "credit":
                    if order["total"] < 50000:
                        result["status"] = "approved"
                    else:
                        result["status"] = "needs_review"
            else:
                result["status"] = "below_minimum"
        elif order.get("type") == "return":
            if order.get("reason"):
                if order["reason"] in ["defective", "wrong_item"]:
                    result["status"] = "approved"
                    result["refund_type"] = "full"
                elif order["reason"] == "changed_mind":
                    if order.get("days_since_purchase", 99) <= 30:
                        result["status"] = "approved"
                        result["refund_type"] = "partial"
                    else:
                        result["status"] = "denied"
                else:
                    result["status"] = "review"
            else:
                result["status"] = "needs_reason"
    return result
