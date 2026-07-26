# Booties Haven — Django Shoe Boutique eCommerce

A clean, scalable Django eCommerce backend and frontend for a shoe store, with strong product organization, image management, offer handling, sold-out logic, and size-based inventory control.

## Features

### Authentication
- **SMS OTP login & registration** — customers enter their phone number, receive a 6-digit code, and verify to sign in or create an account.
- **Continue with Google** — Google OAuth login via OpenID Connect.
- **Account linking** — a phone-based account and a Google login can be linked to the same user. A logged-in user can link their Google account from the profile page.

### Product management (admin)
Each product supports:
- Product name, SKU, category, brand, description
- Regular price, offer price, offer active/inactive
- Overall status: active / inactive

### Shoe-specific inventory
- Multiple sizes per product, each with its own stock quantity
- Individual sizes can be marked sold out
- A product is automatically shown as **sold out** when every size is out of stock

### Product images
- One primary image + multiple secondary/gallery images
- Upload multiple images, choose the primary, reorder the gallery, remove unwanted images
- Image preview in the admin before saving
- Images are auto-organized as `products/<category-slug>/<product-slug>/` — the admin never manages folders manually
- The database (not file names) determines which image is primary, which are secondary, and the display order

### Frontend
- Listing pages show the primary image
- Product detail page shows the primary image first, then gallery images in admin-defined order
- Size selection with live stock display; sold-out sizes are disabled
- Shopping bag (cart)

## Tech stack
- Django 6, SQLite (swap for Postgres in production), Pillow for image handling
- Custom user model (phone-based) with Google OAuth linking
- Stock CSS/JS (no build step) with a Fraunces/Inter type pairing

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install django pillow
python manage.py migrate
python manage.py createsuperuser   # or use the script below
python manage.py seed              # optional: load sample shoes + images
python manage.py runserver
```

### Superuser (quick)
```bash
python -c "import os,django; os.environ['DJANGO_SETTINGS_MODULE']='booties_haven.settings'; django.setup()
from accounts.models import User
User.objects.create_superuser(phone='+15550000000', email='admin@bootieshaven.com', password='admin123', full_name='Store Admin')"
```

Admin login: `/admin/` with phone `+15550000000` / password `admin123`.

### Google OAuth
Set these environment variables before running:
```
GOOGLE_OAUTH_CLIENT_ID=...
GOOGLE_OAUTH_CLIENT_SECRET=...
```
Until set, the Google button shows a friendly "not configured" message. SMS OTP login works regardless.

### SMS gateway
The default `console` gateway prints OTP codes to the server terminal. To use a real gateway, implement `_send_sms` in `accounts/views.py` with Twilio/Vonage/etc.

## Project structure
```
booties_haven/      # project settings, urls
accounts/           # custom user, OTP, Google OAuth, account linking
products/           # Category, Brand, Product, ProductImage, ProductSize + admin
store/              # frontend: home, shop, product detail, cart
templates/          # base + all pages
static/             # css, js
media/products/     # auto-organized images: <category>/<product>/
```
