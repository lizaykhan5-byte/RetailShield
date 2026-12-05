# RetailShield AI

**A secure multi-branch retail and inventory system.** Enterprise Systems semester project, BSIT F23.

Group **[No.]**: **[member names and roll numbers]**

RetailShield AI lets a retail chain run several branches (Lahore, Karachi, Islamabad) from one shared database. Each branch sees only its own data. The Super Admin sees everything. Every important action is logged, and the data can be backed up and restored.

---

## Features

| Area | What it does |
|---|---|
| Branches and users | Super Admin adds branches and Branch Admins. Branch Admins add Staff for their own branch only. |
| Products and stock | Cost price, sale price, margin, stock, low-stock alerts, search, filters, CSV export |
| **Module 1: Stock Transfers** | Move stock from one branch to another (request, then receive or reject) |
| **Module 2: Procurement** | Suppliers and purchase orders (draft, approved, received). Stock goes up on receive. |
| **Module 3: Sales** | Record sales. Stock goes down. Revenue, profit, top products. |
| **Module 4: Online shop** | Customer sign-up, shop with photos and categories, cart, checkout (cash on delivery, bank transfer, demo card), My orders |
| **Module 5: Orders and payments** | Staff process online orders (pending, confirmed, packed, shipped, delivered), record payments, and admins cancel or refund. Payments page. |
| Catalog and company | Categories, product photos and descriptions, company profile, branch address, phone and open/closed status |
| Inventory history | Every stock change (sale, order, transfer, purchase, adjustment) with the balance after it |
| Customers | Customer list, block or unblock, addresses, orders and money spent |
| Reports | 11 reports (sales, products, inventory, orders, payments, transfers, branches, customers, users, logs, backups), CSV export and Print/PDF |
| Notifications | Bell with new orders, low stock, transfers, backups, security alerts and order updates for customers |
| Security Center | Monitoring (failed logins, locked accounts, suspicious IPs), a built-in security self-check with evidence, and incident records |
| Dashboards | Super Admin (whole company), Branch Admin and Staff (own branch), Customer (My account) |
| Accounts | Log in with username or email, password reset by email (30-minute one-time link), profile, change password |
| Backup and restore | Backup Now, automatic daily backup in a separate folder, SHA-256 verify, safe restore |
| Audit logs | Logins, changes, sales, backups and restores, with date, user, branch and IP. Read-only. |
| Look | Modern design, dark mode, works on phones |

## Technology

* **Backend:** Python 3, Django 6.1, Django REST Framework (token login), SQLite
* **Frontend:** React + TypeScript + Vite
* **Security tool:** `attack/retailshield_attack.py` (Python standard library)

## Security

| Threat | Protection |
|---|---|
| Stolen or guessed passwords | PBKDF2-SHA256 hashed passwords, strong password rules, lockout after 5 failed logins, 20 logins per minute per IP |
| SQL injection | Django ORM parameterised queries only |
| XSS | `<` and `>` refused in text fields, React escaping, Content-Security-Policy header |
| Broken access control | Every request checks role and branch on the **server**; other branches' records return 404 |
| Price tampering | The server sets every sale and order price from the product |
| Customer becomes staff | Sign-up always gives the role "customer"; `StaffOnly` refuses a customer token on every staff API |
| Reading other customers' orders | Orders, carts and addresses are filtered by the logged-in customer (other ids give 404) |
| Malicious file upload | Product photos: JPG/PNG/WEBP only (magic bytes checked), 2 MB, random file name |
| Data loss / ransomware | Daily and manual backups, SHA-256 check, prerestore safety copy |
| Hiding tracks | Audit log is read-only in code **and** blocked by database triggers; a restore keeps newer log rows |

Attack results: 49 of 49 automated attacks blocked. See `reports/ATTACKER_REPORT.md` and `reports/DEFENDER_REPORT.md`.

---

## Update an existing install (one time)

If RetailShield is already on your computer: copy this folder's contents over `C:\Users\hp\RetailShield` (Replace), then run `python manage.py migrate` and `python manage.py reset_demo` in `backend`. Your own Super Admin, your logs and your backups are kept.

## How to run (Windows)

You need **Python 3.12+** and **Node.js 20+**.

**1. Backend (terminal 1)**

```
cd RetailShield\backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py reset_demo
python manage.py runserver
```

* `python manage.py createsuperuser` makes your Super Admin. Then give it the super_admin role in Django admin (`/admin`) if it has none.
* `python manage.py reset_demo` loads the demo data. Type `RESET` when asked.

**2. Frontend (terminal 2)**

```
cd RetailShield\frontend
npm install
npm run dev
```

Then open **http://localhost:5173**.

**3. Daily automatic backup (optional)**

```
schtasks /create /tn "RetailShield Daily Backup" /tr "C:\Users\hp\RetailShield\backend\daily_backup.bat" /sc hourly /f
```

The task runs every hour, but only the first run each day makes a backup.

## Test logins (dummy data)

The password for all demo users is `Demo@Shield2026`.

| Role | Username | Branch | Can do |
|---|---|---|---|
| Super Admin | *(your own account)* | All | Everything: branches, all users, backups, all logs |
| Branch Admin | `lahore_admin` | RetailShield Lahore | Own branch: staff users, delete products, approve orders, logs |
| Staff | `lahore_staff` | RetailShield Lahore | Own branch: products, sales, transfers, orders |
| Staff (cashier) | `lahore_cashier` | RetailShield Lahore | Same as staff |
| Branch Admin | `karachi_admin` | RetailShield Karachi | as above |
| Staff | `karachi_staff`, `karachi_cashier` | RetailShield Karachi | as above |
| Branch Admin | `islamabad_admin` | RetailShield Islamabad | as above |
| Staff | `islamabad_staff`, `islamabad_cashier` | RetailShield Islamabad | as above |
| Customer | `ali_raza`, `zara_sheikh` (Lahore), `fatima_noor`, `omar_farooq` (Karachi), `hassan_khan`, `maryam_iqbal` (Islamabad) | Online shop | Shop, cart, own orders and addresses only |

You can also log in with an email, for example `lahore_admin@retailshield.example`. Password-reset emails are saved as files in `RetailShield\sent_emails\`.

## Run the attack tests

```
cd RetailShield\attack
python retailshield_attack.py            # 5 attacks, 49 tests
python retailshield_attack.py --damage   # insider attack for the "attack then restore" demo
```

The tool only attacks `localhost`, or a private lab VM with `--lab`. Use it only on systems you are allowed to test (PECA 2016).

## Project structure

```
RetailShield/
├── backend/            Django project "core" + app "inventory"
│   ├── core/           settings.py, urls.py
│   └── inventory/      models, views, serializers, sales, shop, orders, reports, security, backup, audit
│       └── management/commands/   reset_demo, seed_demo, daily_backup
├── frontend/src/       React pages (Dashboard, Sales, Orders, Shop, Reports, Security, Users, ...)
├── attack/             retailshield_attack.py (attacking system)
├── reports/            Project report, ER diagram, attacker and defender reports, screenshots
└── backups/            Backups (created automatically, separate from the code)
```

## Database

One shared SQLite database. Every business table has a `branch_id`. See `reports/ER_DIAGRAM.png`.

Main tables: Company, Branch, User + Profile (role, branch), Customer + Address, Category, Product, StockMovement, Sale, StockTransfer, Supplier, PurchaseOrder + PurchaseOrderItem, CartItem, Order + OrderItem, Payment, Notification, AuditLog, SecurityTest, Incident.

## Notes

* All data in this project is **dummy data**.
* On GitHub, `db.sqlite3`, `backups/` and `sent_emails/` are **not** uploaded (see `.gitignore`), because they can hold personal data. The submission zip includes the database, as the brief requires.
