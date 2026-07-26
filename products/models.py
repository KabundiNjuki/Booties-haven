import os
import uuid
from django.db import models
from django.utils.text import slugify
from django.utils.timezone import now


def _product_image_path(instance, filename):
    """Store → Category → Product → Images: products/<category-slug>/<product-slug>/<filename>"""
    product = instance.product
    category_slug = product.category.slug if product.category else "uncategorised"
    ext = os.path.splitext(filename)[1].lower() or ".jpg"
    safe_name = f"{slugify(instance.role)}-{uuid.uuid4().hex[:8]}{ext}"
    return f"products/{category_slug}/{product.slug}/{safe_name}"


def _category_image_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower() or ".jpg"
    return f"categories/{instance.slug or slugify(instance.name)}{ext}"


def _brand_logo_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower() or ".png"
    return f"brands/{instance.slug or slugify(instance.name)}{ext}"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to=_category_image_path, blank=True, null=True,
        help_text="Shown on the homepage 'Shop by Category' strip and the category banner.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def display_image_url(self):
        """Falls back to the first product's primary image if no category image was uploaded."""
        if self.image:
            return self.image.url
        product = self.products.filter(status="active").first()
        if product and product.primary_image:
            return product.primary_image.image.url
        return None


class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    logo = models.ImageField(
        upload_to=_brand_logo_path, blank=True, null=True,
        help_text="Square logo shown in the homepage brand carousel. Optional — falls back to a text badge.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    sku = models.CharField(max_length=64, unique=True, help_text="Product ID / SKU")
    category = models.ForeignKey(Category, related_name="products", on_delete=models.PROTECT)
    brand = models.ForeignKey(Brand, related_name="products", on_delete=models.PROTECT, null=True, blank=True)
    description = models.TextField(blank=True)
    regular_price = models.DecimalField(max_digits=10, decimal_places=2)
    offer_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    offer_active = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or self.sku
            slug = base
            i = 2
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{i}"
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        if self.offer_active and self.offer_price is not None and self.offer_price < self.regular_price:
            return self.offer_price
        return self.regular_price

    @property
    def has_active_offer(self):
        return self.offer_active and self.offer_price is not None and self.offer_price < self.regular_price

    @property
    def primary_image(self):
        img = self.images.filter(is_primary=True).first()
        if img is None:
            img = self.images.order_by("order").first()
        return img

    @property
    def ordered_images(self):
        """Primary first, then secondary by admin-defined order."""
        qs = list(self.images.order_by("order"))
        primary = next((i for i in qs if i.is_primary), None)
        if primary:
            qs.remove(primary)
            return [primary] + qs
        return qs

    @property
    def is_sold_out(self):
        """Sold out when the product is active but every size has zero stock."""
        sizes = self.sizes.all()
        if not sizes.exists():
            return False
        return not sizes.filter(stock__gt=0, is_sold_out=False).exists()

    @property
    def is_listable(self):
        return self.status == self.Status.ACTIVE

    @property
    def total_stock(self):
        return sum(s.stock for s in self.sizes.all())


class ProductImage(models.Model):
    class Role(models.TextChoices):
        PRIMARY = "primary", "Primary"
        SECONDARY = "secondary", "Secondary"

    product = models.ForeignKey(Product, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to=_product_image_path, max_length=255)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.SECONDARY)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0, help_text="Display order; lower appears first.")
    alt_text = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.product.name} – {self.role} (#{self.pk})"

    def save(self, *args, **kwargs):
        # Keep `role` and `is_primary` in sync.
        self.is_primary = (self.role == self.Role.PRIMARY)
        super().save(*args, **kwargs)


class ProductSize(models.Model):
    product = models.ForeignKey(Product, related_name="sizes", on_delete=models.CASCADE)
    size = models.CharField(max_length=20, help_text="e.g. 7, 8, 9, UK 6, EU 40")
    stock = models.PositiveIntegerField(default=0)
    is_sold_out = models.BooleanField(default=False, help_text="Manually mark this size as sold out.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["size"]
        unique_together = ("product", "size")

    def __str__(self):
        return f"{self.product.name} – size {self.size}"

    @property
    def available(self):
        """A size is buyable only when not manually sold out AND stock remains."""
        return (not self.is_sold_out) and self.stock > 0

    def save(self, *args, **kwargs):
        # Auto-mark sold out when stock hits zero (unless admin explicitly reopens it).
        if self.stock == 0:
            self.is_sold_out = True
        super().save(*args, **kwargs)
