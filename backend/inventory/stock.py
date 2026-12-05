from rest_framework.exceptions import ValidationError

from .models import StockMovement


def move_stock(product, change, kind, user=None, note=""):
    """Add (change > 0) or remove (change < 0) units, save the product, write the history row."""
    if change == 0:
        return None
    if product.stock + change < 0:
        raise ValidationError({"quantity": [f"Only {product.stock} of {product.name} in stock."]})
    before = product.stock
    product.stock += change
    product.save(update_fields=["stock", "updated_at"])
    if change < 0:  # STEP 21: tell the branch when stock runs low
        from .notify import low_stock
        low_stock(product, before)
    return StockMovement.objects.create(
        product=product, branch_id=product.branch_id, kind=kind, change=change,
        balance_after=product.stock, note=note[:255], user=user if user and user.is_authenticated else None)
