from django.contrib import admin
from .models import (Address, AuditLog, Branch, Category, Company, Customer, Product, Profile, PurchaseOrder,
                     PurchaseOrderItem, Sale, StockMovement, StockTransfer, Supplier)


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "city", "created_at")
    search_fields = ("name", "city")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "sku", "branch", "price", "stock")
    list_filter = ("branch",)
    search_fields = ("name", "sku")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "branch")
    list_filter = ("role", "branch")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "username", "branch", "action", "ip_address", "details")
    list_filter = ("action", "branch")
    search_fields = ("username", "details", "ip_address")

    # Read-only, even for admins
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StockTransfer)
class StockTransferAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "quantity", "from_branch", "to_branch", "status", "requested_by", "created_at")
    list_filter = ("status", "from_branch", "to_branch")


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "phone", "email")
    search_fields = ("name",)


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "branch", "status", "created_by", "approved_by", "created_at")
    list_filter = ("status", "branch", "supplier")
    inlines = [PurchaseOrderItemInline]


@admin.register(Sale)  # STEP 16: like a till receipt, a sale can be seen but not changed
class SaleAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "branch", "product", "quantity", "unit_price", "sold_by")
    list_filter = ("branch",)
    search_fields = ("product__name", "product__sku")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ---- STEP 19 ----
admin.site.register(Company)
admin.site.register(Category)


class AddressInline(admin.TabularInline):
    model = Address
    extra = 0


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "created_at")
    search_fields = ("user__username", "user__email")
    inlines = [AddressInline]


@admin.register(StockMovement)  # inventory history is a record: read-only here
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("created_at", "branch", "product", "kind", "change", "balance_after", "user")
    list_filter = ("kind", "branch")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


# ---- STEP 20 ----
from .models import Order, OrderItem, Payment  # noqa: E402


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "product_name", "quantity", "unit_price", "unit_cost")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "branch", "status", "payment_method", "total", "created_at")
    list_filter = ("status", "branch", "payment_method")
    inlines = [OrderItemInline]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)  # payments are the transaction history: read-only here
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("reference", "order", "kind", "method", "amount", "status", "created_at")
    list_filter = ("kind", "status", "method")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ---- STEP 21 ----
from .models import Incident, Notification, SecurityTest  # noqa: E402

admin.site.register(Incident)


@admin.register(SecurityTest)  # test results are evidence: read-only here
class SecurityTestAdmin(admin.ModelAdmin):
    list_display = ("created_at", "run_id", "category", "name", "result")
    list_filter = ("result", "category")

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "kind", "title", "is_read")
    list_filter = ("kind", "is_read")
