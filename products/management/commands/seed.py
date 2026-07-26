"""Seed Booties Haven with sample categories, brands, products, sizes and Pexels images."""
import os
import io
import urllib.request
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from products.models import Category, Brand, Product, ProductImage, ProductSize


PEXELS = {
    "boot": "https://images.pexels.com/photos/13062486/pexels-photo-13062486.jpeg?auto=compress&cs=tinysrgb&w=900",
    "sneaker": "https://images.pexels.com/photos/2529148/pexels-photo-2529148.jpeg?auto=compress&cs=tinysrgb&w=900",
    "heel": "https://images.pexels.com/photos/336372/pexels-photo-336372.jpeg?auto=compress&cs=tinysrgb&w=900",
    "sandal": "https://images.pexels.com/photos/1456706/pexels-photo-1456706.jpeg?auto=compress&cs=tinysrgb&w=900",
    "loafer": "https://images.pexels.com/photos/298863/pexels-photo-298863.jpeg?auto=compress&cs=tinysrgb&w=900",
    "flat": "https://images.pexels.com/photos/267301/pexels-photo-267301.jpeg?auto=compress&cs=tinysrgb&w=900",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; BootiesHavenSeeder/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ContentFile(r.read())


class Command(BaseCommand):
    help = "Seed sample shoe boutique data."

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write("Products already exist — skipping seed.")
            return

        brands = {n: Brand.objects.create(name=n) for n in ["Haven Originals", "Marais", "Cobblestone", "Vellum"]}
        cats = {n: Category.objects.create(name=n, description=f"{n} for every occasion.") for n in
                ["Boots", "Sneakers", "Heels", "Sandals", "Loafers", "Flats"]}

        products = [
            ("Willow Ankle Boot", "Boots", "Haven Originals", "HAV-WIL-001", 189.00, 149.00, True,
             [("6", 5), ("7", 8), ("8", 0), ("9", 3)], "boot", "Crafted from supple leather, the Willow is your go-to ankle boot for crisp mornings and long walks."),
            ("Ridge Hiking Boot", "Boots", "Cobblestone", "COB-RDG-014", 240.00, None, False,
             [("8", 4), ("9", 6), ("10", 2), ("11", 0)], "boot", "Rugged, waterproof, and ready for the trail."),
            ("Cloud Runner Sneaker", "Sneakers", "Vellum", "VEL-CLD-220", 129.00, 99.00, True,
             [("7", 10), ("8", 12), ("9", 8), ("10", 0), ("11", 5)], "sneaker", "Lightweight knit upper with responsive cushioning."),
            ("Court Classic", "Sneakers", "Haven Originals", "HAV-CRT-100", 110.00, None, False,
             [("6", 6), ("7", 4), ("8", 9), ("9", 7)], "sneaker", "A timeless court silhouette in full-grain leather."),
            ("Aria Stiletto", "Heels", "Marais", "MAR-ARI-330", 165.00, 119.00, True,
             [("5", 3), ("6", 5), ("7", 0), ("8", 2)], "heel", "Elegant 4-inch stiletto with padded insole comfort."),
            ("Belle Block Heel", "Heels", "Marais", "MAR-BEL-331", 145.00, None, False,
             [("6", 4), ("7", 6), ("8", 3)], "heel", "Walk-all-day block heel in soft suede."),
            ("Tide Slide Sandal", "Sandals", "Vellum", "VEL-TID-410", 89.00, 69.00, True,
             [("6", 8), ("7", 10), ("8", 0), ("9", 0)], "sandal", "Minimalist slides with contoured footbed."),
            ("Harbour Mule", "Loafers", "Cobblestone", "COB-HAR-520", 135.00, None, False,
             [("7", 5), ("8", 7), ("9", 4)], "loafer", "Slip-on mule with a polished penny profile."),
            ("Day Ballet Flat", "Flats", "Haven Originals", "HAV-DAY-610", 95.00, 75.00, True,
             [("5", 6), ("6", 8), ("7", 0), ("8", 0)], "flat", "Soft-as-butter ballet flats for everyday ease."),
            ("Step Loafer", "Loafers", "Vellum", "VEL-STP-521", 125.00, None, False,
             [("6", 4), ("7", 6), ("8", 5), ("9", 3)], "loafer", "A modern take on the classic penny loafer."),
        ]

        for name, cat_name, brand_name, sku, reg, offer, offer_on, sizes, img_key, desc in products:
            product = Product.objects.create(
                name=name, sku=sku, category=cats[cat_name], brand=brands[brand_name],
                description=desc, regular_price=reg,
                offer_price=offer, offer_active=offer_on, status="active",
            )
            for size, stock in sizes:
                ProductSize.objects.create(product=product, size=size, stock=stock)
            # primary image
            img = ProductImage(product=product, role=ProductImage.Role.PRIMARY, order=0,
                               alt_text=f"{name} — main")
            img.image.save(f"{product.slug}-primary.jpg", fetch(PEXELS[img_key]))
            img.save()
            # one gallery image
            gal = ProductImage(product=product, role=ProductImage.Role.SECONDARY, order=1,
                               alt_text=f"{name} — detail")
            gal.image.save(f"{product.slug}-gallery.jpg", fetch(PEXELS["flat"]))
            gal.save()

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(products)} products across {len(cats)} categories."))

        # Category cover images (used by the homepage "shop by category" strip)
        cat_img_keys = {
            "Boots": "boot", "Sneakers": "sneaker", "Heels": "heel",
            "Sandals": "sandal", "Loafers": "loafer", "Flats": "flat",
        }
        for cat_name, img_key in cat_img_keys.items():
            cat = cats[cat_name]
            cat.image.save(f"{cat.slug}-cover.jpg", fetch(PEXELS[img_key]), save=True)

        # Homepage hero slides
        from gallery.models import HeroSlide
        hero_seed = [
            ("Step Into Your Shoe Clinic", "Welcome",
             "Hand-picked footwear for every step — fresh arrivals, honest prices, real comfort.",
             "Shop Now", "/shop/", PEXELS["sneaker"]),
            ("New Season Boots Just Landed", "New Drop",
             "Freshly stocked and ready to wear.", "Shop Boots", "/products/category/boots/", PEXELS["boot"]),
            ("Heels For Every Occasion", "Trending",
             "Elegant silhouettes, all-day comfort.", "Shop Heels", "/products/category/heels/", PEXELS["heel"]),
        ]
        for i, (title, kicker, subtitle, cta_text, cta_url, img_url) in enumerate(hero_seed):
            slide = HeroSlide(title=title, kicker=kicker, subtitle=subtitle,
                               cta_text=cta_text, cta_url=cta_url, order=i)
            slide.image.save(f"hero-{i}.jpg", fetch(img_url), save=True)

        self.stdout.write(self.style.SUCCESS("Seeded category cover images and hero slides."))
