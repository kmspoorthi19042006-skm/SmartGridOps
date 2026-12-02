# SmartGridOps - Configurable Electricity Slab Tariff

TARIFF_SLABS = [
    (100, 4.50),
    (200, 6.50),
    (500, 8.00),
    (float("inf"), 9.00)
]


def calculate_bill(units):
    """
    Calculate an estimated electricity bill using
    progressive consumption slabs.

    These are illustrative project rates, not official
    electricity-board tariff rates.
    """

    units = max(float(units), 0)
    bill = 0
    previous_limit = 0

    for limit, rate in TARIFF_SLABS:
        slab_units = min(units, limit) - previous_limit

        if slab_units > 0:
            bill += slab_units * rate

        previous_limit = limit

        if units <= limit:
            break

    return round(bill, 2)
