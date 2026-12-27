"""
DUSK - Minimal FastAPI Server
Serves the single-page frontend (code.html) and provides a fast
POST /calculate endpoint backed by dusk_logic.py.
"""

import math
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from dusk_logic import VALID_PRODUCT_TYPES, calculate_dusk_discount

# Create the FastAPI app
app = FastAPI(title="DUSK - Food Expiry & Discount Engine")

# Path to our single-page HTML file in the same folder as app.py
BASE_DIR = Path(__file__).resolve().parent
HTML_FILE = BASE_DIR / "code.html"


@app.get("/")
def serve_home():
    """Serve the main DUSK single-page web interface."""
    return FileResponse(HTML_FILE)


@app.post("/calculate")
async def calculate_discount(request: Request):
    """
    Validate product inputs and return the recommended discount as JSON.
    Uses simple if-elif checks so every validation step is easy to explain.
    """
    # Step 1: Read incoming JSON data safely
    try:
        data = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"error": "Invalid JSON request body."}
        )

    if not isinstance(data, dict):
        return JSONResponse(
            status_code=400,
            content={"error": "Request body must be a JSON object."}
        )

    # Step 2: Validate product name (reject empty string if provided)
    if "name" in data:
        name = str(data.get("name", "")).strip()
        if name == "":
            return JSONResponse(
                status_code=400,
                content={"error": "Please enter a product name."}
            )
    else:
        name = "Untitled Product"

    # Step 3: Validate product type
    product_type = str(data.get("product_type", "")).strip().lower()
    if product_type not in VALID_PRODUCT_TYPES:
        return JSONResponse(
            status_code=400,
            content={"error": "Invalid product type. Choose perishable, semi-perishable, or packaged."}
        )

    # Step 4: Validate original price (must be a positive number)
    try:
        price = float(data.get("price"))
    except (TypeError, ValueError):
        return JSONResponse(
            status_code=400,
            content={"error": "Please enter a valid number for Original Price."}
        )

    if not math.isfinite(price) or price <= 0:
        return JSONResponse(
            status_code=400,
            content={"error": "Original Price must be a valid number greater than ₹0."}
        )

    # Step 5: Validate stock quantity (must be a whole number >= 1)
    try:
        raw_qty = float(data.get("quantity"))
        if not math.isfinite(raw_qty) or raw_qty != int(raw_qty):
            return JSONResponse(
                status_code=400,
                content={"error": "Stock Quantity must be a whole number."}
            )
        quantity = int(raw_qty)
    except (TypeError, ValueError):
        return JSONResponse(
            status_code=400,
            content={"error": "Please enter a valid number for Stock Quantity."}
        )

    if quantity < 1:
        return JSONResponse(
            status_code=400,
            content={"error": "Stock Quantity must be at least 1 unit."}
        )

    # Step 6: Validate days left (can be 0 or negative for expired items)
    try:
        raw_days = float(data.get("days_left"))
        if not math.isfinite(raw_days) or raw_days != int(raw_days):
            return JSONResponse(
                status_code=400,
                content={"error": "Days left must be a whole number."}
            )
        days_left = int(raw_days)
    except (TypeError, ValueError):
        return JSONResponse(
            status_code=400,
            content={"error": "Please select a valid Expiry Date."}
        )

    # Step 7: Call our core calculation engine
    result = calculate_dusk_discount(
        price=price,
        days_left=days_left,
        quantity=quantity,
        product_type=product_type
    )

    # Combine echoed details with the calculated recommendation
    response = {
        "name": name,
        "product_type": product_type,
        "original_price": round(price, 2),
        "days_left": days_left,
        "quantity": quantity,
        "status": result["status"],
        "discount": result["discount"],
        "final_price_per_item": result["final_price_per_item"],
        "expected_units_sold": result["expected_units_sold"],
        "est_revenue_saved": result["est_revenue_saved"],
        "sales_boost": result["sales_boost"],
        "reason": result["reason"]
    }

    return JSONResponse(status_code=200, content=response)
