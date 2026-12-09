# NovaMart — Simple E-Commerce Store (Django + HTML/CSS/JS)

A full-stack e-commerce web application built with **Django**, **SQLite**, **HTML5**, **CSS3**, and **vanilla JavaScript**.

## Features
- **Product Listings & Discovery**: Browse products with live search, category filtering, and sorting (featured, price low-to-high, high-to-low, newest).
- **Product Details Page**: Full product description, SKU, highlights, live inventory status, quantity stepper, and related category products.
- **Shopping Cart (AJAX + Progressive Fallback)**: Session-backed shopping cart with a slide-over cart drawer on every page, dedicated `/cart/` page, stock-aware quantity updates, and free-shipping threshold tracking ($75+).
- **User Registration & Login**: Account creation, login, logout, and automatic preservation of guest cart items across sign-in.
- **Order Processing & History**: Transactional checkout (`@transaction.atomic`) that validates and deducts stock, persists `Order` and `OrderItem` records in SQLite, displays order confirmation receipts, and provides per-user order history (`/orders/`).
- **Admin Dashboard**: Manage categories, products, users, and orders at `/admin/`.

## Quick Start

```powershell
# 1. Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Run database migrations
python manage.py migrate

# 3. Seed sample categories, products, and demo customer (username: demo, password: DemoUser123!)
python manage.py seed_store

# 4. Run the automated test suite
python manage.py test

# 5. Start the development server
python manage.py runserver
```

Visit **http://127.0.0.1:8000/** in your browser.
