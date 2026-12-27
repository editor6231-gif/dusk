"""
DUSK - Core Discount Calculation Engine
Beginner-friendly rule-based pricing logic using basic Python
(if-elif-else, lists, dictionaries, and simple functions).
"""

# Valid product categories supported by DUSK
VALID_PRODUCT_TYPES = ["perishable", "semi-perishable", "packaged"]

# Allowed discount range (in percent)
MIN_DISCOUNT = 0
MAX_DISCOUNT = 70


def calculate_dusk_discount(price, days_left, quantity, product_type):
    """
    Calculate the best expiry discount and sales estimate for a food item.

    Parameters:
        price (float): Original price per item in rupees (must be > 0).
        days_left (int): Days remaining until expiry (<= 0 means expired).
        quantity (int): Current stock quantity on shelf (must be >= 1).
        product_type (str): "perishable", "semi-perishable", or "packaged".

    Returns:
        dict: Recommendation details ready to send as JSON to the frontend.
    """
    # Normalize text so uppercase/extra spaces do not break comparisons
    clean_type = str(product_type).strip().lower()

    # Step 1: Expired product check (do not sell expired food)
    if days_left <= 0:
        return {
            "status": "EXPIRED",
            "discount": 0,
            "final_price_per_item": 0.00,
            "expected_units_sold": 0,
            "est_revenue_saved": 0,
            "sales_boost": "0%",
            "reason": "Product is expired. Remove from shelf."
        }

    # Keep a list of simple text notes so we can build a clear 1-line reason
    rules_applied = []

    # Step 2: Base expiry tier discount
    if days_left <= 2:
        discount = 50
        status = "CRITICAL"
        boost_percent = 72
        sell_rate = 0.90
        day_word = "day" if days_left == 1 else "days"
        rules_applied.append(f"{days_left} {day_word} left (50% critical base)")
    elif days_left <= 5:
        discount = 30
        status = "HIGH URGENCY"
        boost_percent = 48
        sell_rate = 0.72
        rules_applied.append(f"{days_left} days left (30% high urgency base)")
    elif days_left <= 10:
        discount = 15
        status = "MEDIUM"
        boost_percent = 24
        sell_rate = 0.45
        rules_applied.append(f"{days_left} days left (15% medium base)")
    else:
        discount = 0
        status = "FRESH"
        boost_percent = 0
        sell_rate = 0.20
        rules_applied.append(f"{days_left} days left (0% fresh base)")

    # Step 3: Product type modifier
    if clean_type == "perishable":
        # Milk, Bread, Paneer spoil fast when close to expiry
        if days_left <= 5:
            discount = discount + 10
            boost_percent = boost_percent + 8
            rules_applied.append("+ 10% perishable urgency")
        else:
            rules_applied.append("+ 0% perishable (>5 days left)")
    elif clean_type == "semi-perishable":
        # Yogurt, Cheese, Juice get no extra category adjustment
        rules_applied.append("+ 0% semi-perishable")
    elif clean_type == "packaged":
        # Biscuits, Chips, Noodles hold shelf value better
        if discount >= 10:
            discount = discount - 5
            boost_percent = max(0, boost_percent - 4)
            rules_applied.append("- 5% packaged stability")
        else:
            rules_applied.append("+ 0% packaged")

    # Step 4: Stock / quantity modifier
    if days_left <= 5 and quantity > 20:
        discount = discount + 10
        boost_percent = boost_percent + 12
        rules_applied.append(f"+ 10% high stock ({quantity} units)")

    # Step 5: Clamp discount strictly between 0% and 70%
    raw_discount = discount
    if discount < MIN_DISCOUNT:
        discount = MIN_DISCOUNT
    elif discount > MAX_DISCOUNT:
        discount = MAX_DISCOUNT

    # Step 6: Calculate exact final price per item (rounded to 2 decimals)
    final_price_per_item = round(price - (price * discount / 100), 2)

    # Step 7: Calculate realistic expected units sold and revenue saved
    expected_units_sold = round(quantity * sell_rate)
    if expected_units_sold > quantity:
        expected_units_sold = quantity

    est_revenue_saved = round(final_price_per_item * expected_units_sold, 2)
    # Keep whole-number rupees clean (e.g., 510 instead of 510.0)
    if est_revenue_saved == int(est_revenue_saved):
        est_revenue_saved = int(est_revenue_saved)

    # Format sales boost text
    if boost_percent > 0:
        sales_boost = f"+{boost_percent}%"
    else:
        sales_boost = "0%"

    # Build a clear 1-line explanation listing every rule applied
    reason = " ".join(rules_applied)
    if raw_discount > MAX_DISCOUNT:
        reason = reason + f", capped at {MAX_DISCOUNT}% max."
    elif discount == MAX_DISCOUNT and raw_discount == MAX_DISCOUNT:
        reason = reason + f" (hits {MAX_DISCOUNT}% max)."
    else:
        reason = reason + "."

    return {
        "status": status,
        "discount": discount,
        "final_price_per_item": final_price_per_item,
        "expected_units_sold": expected_units_sold,
        "est_revenue_saved": est_revenue_saved,
        "sales_boost": sales_boost,
        "reason": reason
    }
