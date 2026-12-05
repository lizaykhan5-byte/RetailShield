from django.conf import settings
from django.db import models
from django.utils import timezone


class Company(models.Model):
    """STEP 19: the company that owns all branches (one row)."""
    name = models.CharField(max_length=150)
    legal_name = models.CharField(max_length=200, blank=True)
    registration_no = models.CharField(max_length=50, blank=True)  # e.g. SECP / NTN number
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=255, blank=True)
    website = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "companies"

    def __str__(self):
        return self.name


class Branch(models.Model):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, null=True, blank=True, related_name="branches")
    name = models.CharField(max_length=100, unique=True)
    city = models.CharField(max_length=100)
    address = models.CharField(max_length=255, blank=True)  # STEP 19
    phone = models.CharField(max_length=30, blank=True)     # STEP 19
    is_active = models.BooleanField(default=True)           # STEP 19: a closed branch can't log in or sell
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.city})"


class Profile(models.Model):
    """Extra info for each user: their role and their branch."""
    SUPER_ADMIN = "super_admin"
    BRANCH_ADMIN = "branch_admin"
    STAFF = "staff"
    CUSTOMER = "customer"  # STEP 19: online shop customers (no branch)
    ROLE_CHOICES = [
        (SUPER_ADMIN, "Super Admin"),
        (BRANCH_ADMIN, "Branch Admin"),
        (STAFF, "Staff"),
        (CUSTOMER, "Customer"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=STAFF)
    # Super Admin has no branch (sees all). Everyone else must have one.
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, null=True, blank=True, related_name="users")

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


class Category(models.Model):
    """STEP 19: product groups like "Dairy" or "Personal care", shared by all branches."""
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="products")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="products")  # STEP 19
    name = models.CharField(max_length=150)
    sku = models.CharField(max_length=50)
    description = models.TextField(blank=True)                              # STEP 19
    image = models.FileField(upload_to="products/", blank=True)             # STEP 19 (checked in images.py)
    is_active = models.BooleanField(default=True)                           # STEP 19: shown in the online shop
    price = models.DecimalField(max_digits=10, decimal_places=2)  # sale price (what the customer pays)
    # STEP 16: what the shop paid the supplier for one unit, used to work out profit
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stock = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("branch", "sku")

    def __str__(self):
        return f"{self.name} [{self.branch.name}]"


class AuditLog(models.Model):
    """Read-only record of every important action. Nobody may edit or delete it."""
    timestamp = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    username = models.CharField(max_length=150)  # kept even if the user is deleted
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=50)     # e.g. LOGIN_SUCCESS, PRODUCT_CREATE
    details = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]

    def save(self, *args, **kwargs):
        if self.pk:  # an existing log is being changed
            raise PermissionError("Audit logs are read-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Audit logs cannot be deleted.")

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M} {self.username} {self.action}"


class StockTransfer(models.Model):
    """NEW MODULE: move stock from one branch to another."""
    PENDING = "pending"
    RECEIVED = "received"
    REJECTED = "rejected"
    STATUS_CHOICES = [(PENDING, "Pending"), (RECEIVED, "Received"), (REJECTED, "Rejected")]

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="transfers_out")
    from_branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="transfers_sent")
    to_branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="transfers_received")
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    note = models.CharField(max_length=255, blank=True)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="transfers_requested")
    handled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="transfers_handled")
    created_at = models.DateTimeField(auto_now_add=True)
    handled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.quantity} x {self.product.name}: {self.from_branch.name} -> {self.to_branch.name} ({self.status})"


class Supplier(models.Model):
    """Suppliers are shared by all branches."""
    name = models.CharField(max_length=150, unique=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)

    def __str__(self):
        return self.name


class PurchaseOrder(models.Model):
    """NEW MODULE: Procurement. A branch orders stock from a supplier."""
    DRAFT = "draft"
    APPROVED = "approved"
    RECEIVED = "received"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [(DRAFT, "Draft"), (APPROVED, "Approved"), (RECEIVED, "Received"), (CANCELLED, "Cancelled")]

    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="purchase_orders")
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=DRAFT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="pos_created")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="pos_approved")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def total(self):
        return sum(item.quantity * item.unit_cost for item in self.items.all())

    def __str__(self):
        return f"PO-{self.id} {self.supplier.name} [{self.branch.name}] {self.status}"


class PurchaseOrderItem(models.Model):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"


class Sale(models.Model):
    """NEW MODULE (Step 16): Sales. One row = one product sold at a branch's till.
    The price and cost are COPIED from the product at the moment of sale, so later
    price changes do not change old sales (and the browser cannot choose the price)."""
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="sales")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="sales")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    sold_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def total(self):
        return self.quantity * self.unit_price

    @property
    def profit(self):
        return self.quantity * (self.unit_price - self.unit_cost)

    def __str__(self):
        return f"{self.quantity} x {self.product.name} [{self.branch.name}]"


class Customer(models.Model):
    """STEP 19: extra details of an online customer. Login, name, email and the
    active/blocked switch live on the normal User; the role "customer" is on Profile."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="customer")
    phone = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


class Address(models.Model):
    """STEP 19: a customer's delivery address."""
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=40, default="Home")
    line = models.CharField(max_length=255)
    city = models.CharField(max_length=80)
    phone = models.CharField(max_length=30, blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "id"]

    def __str__(self):
        return f"{self.label}: {self.line}, {self.city}"


class StockMovement(models.Model):
    """STEP 19: inventory history. Every change of stock writes one row, so we can see
    stock-in, stock-out and adjustments, and the balance after each change."""
    OPENING, ADJUSTMENT, SALE, TRANSFER_IN, TRANSFER_OUT, PURCHASE = (
        "opening", "adjustment", "sale", "transfer_in", "transfer_out", "purchase")
    ORDER, ORDER_CANCEL = "order", "order_cancel"
    KIND_CHOICES = [(OPENING, "Opening stock"), (ADJUSTMENT, "Adjustment"), (SALE, "Sale"),
                    (TRANSFER_IN, "Transfer in"), (TRANSFER_OUT, "Transfer out"), (PURCHASE, "Purchase received"),
                    (ORDER, "Online order"), (ORDER_CANCEL, "Order cancelled")]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="movements")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="stock_movements")
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    change = models.IntegerField()          # + is stock in, - is stock out
    balance_after = models.PositiveIntegerField()
    note = models.CharField(max_length=255, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.product} {self.change:+d} ({self.kind})"


# ---------------- STEP 20: online shop ----------------
class CartItem(models.Model):
    """One product in a customer's shopping cart (kept on the server, so it is not lost)."""
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="+")
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("customer", "product")
        ordering = ["added_at"]


class Order(models.Model):
    """An online order. It is ASSIGNED to the branch that has the products, and that
    branch's staff process it: pending -> confirmed -> packed -> shipped -> delivered."""
    PENDING, CONFIRMED, PACKED, SHIPPED, DELIVERED, CANCELLED = (
        "pending", "confirmed", "packed", "shipped", "delivered", "cancelled")
    STATUS_CHOICES = [(PENDING, "Pending"), (CONFIRMED, "Confirmed"), (PACKED, "Packed"),
                      (SHIPPED, "Shipped"), (DELIVERED, "Delivered"), (CANCELLED, "Cancelled")]
    FLOW = [PENDING, CONFIRMED, PACKED, SHIPPED, DELIVERED]  # the order a status may move forward in
    COD, CARD_DEMO, BANK = "cod", "card_demo", "bank_transfer"
    METHOD_CHOICES = [(COD, "Cash on delivery"), (CARD_DEMO, "Card (demo, no real card)"), (BANK, "Bank transfer")]

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=PENDING)
    payment_method = models.CharField(max_length=15, choices=METHOD_CHOICES, default=COD)
    delivery_address = models.CharField(max_length=255)
    delivery_city = models.CharField(max_length=80)
    phone = models.CharField(max_length=30, blank=True)
    note = models.CharField(max_length=255, blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    cancel_reason = models.CharField(max_length=255, blank=True)
    handled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="orders_handled")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def number(self):
        return f"ORD-{self.id:05d}"

    def __str__(self):
        return f"{self.number} {self.customer} [{self.branch.name}] {self.status}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    product_name = models.CharField(max_length=150)  # copied, so old orders keep the name
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def line_total(self):
        return self.quantity * self.unit_price


class Payment(models.Model):
    """Payment and refund records (transaction history). No real card details are ever saved."""
    PAYMENT, REFUND = "payment", "refund"
    KIND_CHOICES = [(PAYMENT, "Payment"), (REFUND, "Refund")]
    PENDING, PAID, FAILED, REFUNDED = "pending", "paid", "failed", "refunded"
    STATUS_CHOICES = [(PENDING, "Pending"), (PAID, "Paid"), (FAILED, "Failed"), (REFUNDED, "Refunded")]

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=PAYMENT)
    method = models.CharField(max_length=15, choices=Order.METHOD_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    reference = models.CharField(max_length=40, unique=True)  # transaction id, e.g. TXN-3F9A12C0
    note = models.CharField(max_length=255, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.reference} {self.kind} {self.amount} {self.status}"


# ---------------- STEP 21: notifications and security center ----------------
class Notification(models.Model):
    """A message in the bell menu for ONE user (new order, low stock, transfer, backup, security alert...)."""
    ORDER, STOCK, TRANSFER, BACKUP, SECURITY, ACCOUNT = "order", "stock", "transfer", "backup", "security", "account"
    KIND_CHOICES = [(ORDER, "Order"), (STOCK, "Low stock"), (TRANSFER, "Transfer"), (BACKUP, "Backup"),
                    (SECURITY, "Security"), (ACCOUNT, "Account")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    title = models.CharField(max_length=120)
    message = models.CharField(max_length=255, blank=True)
    link = models.CharField(max_length=80, blank=True)  # a page in the website, e.g. /orders
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class SecurityTest(models.Model):
    """Security Testing module: one test that was run (by our self-check, the attack tool, or by hand)."""
    PASSED, FAILED, WARNING = "passed", "failed", "warning"
    RESULT_CHOICES = [(PASSED, "Passed (protected)"), (FAILED, "Failed (vulnerable)"), (WARNING, "Warning")]
    CATEGORY_CHOICES = [("config", "Configuration"), ("auth", "Login / passwords"), ("access", "Access control"),
                        ("injection", "SQL injection"), ("xss", "XSS"), ("data", "Data & backups"), ("other", "Other")]
    run_id = models.CharField(max_length=20, db_index=True)  # tests run together share a run id
    target = models.CharField(max_length=120, default="RetailShield (this server)")
    category = models.CharField(max_length=12, choices=CATEGORY_CHOICES, default="other")
    name = models.CharField(max_length=150)
    result = models.CharField(max_length=8, choices=RESULT_CHOICES)
    evidence = models.TextField(blank=True)  # what we saw, e.g. "HTTP 403 returned"
    source = models.CharField(max_length=20, default="self-check")  # self-check, attack tool, manual
    tested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at", "id"]


class Incident(models.Model):
    """Security Monitoring & Recovery: a written record of a security incident and how it was handled."""
    LOW, MEDIUM, HIGH, CRITICAL = "low", "medium", "high", "critical"
    SEVERITY_CHOICES = [(LOW, "Low"), (MEDIUM, "Medium"), (HIGH, "High"), (CRITICAL, "Critical")]
    OPEN, INVESTIGATING, RESOLVED = "open", "investigating", "resolved"
    STATUS_CHOICES = [(OPEN, "Open"), (INVESTIGATING, "Investigating"), (RESOLVED, "Resolved")]
    title = models.CharField(max_length=150)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default=MEDIUM)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=OPEN)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField()  # what happened
    action_taken = models.TextField(blank=True)  # e.g. "Blocked the user, restored backup of 4 Dec"
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="+")
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
