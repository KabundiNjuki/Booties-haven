import uuid

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.urls import reverse
from products.models import Product, Category, Brand, ProductSize
from products.utils import PAGE_SIZE, SORT_OPTIONS, filter_and_sort_products, querystring_excluding, querystring_without_page
from gallery.models import HeroSlide
from payments import paystack
from payments.models import Transaction
from .models import CartItem, Order, OrderItem, Review


def _wants_json(request):
    return (
        request.headers.get("x-requested-with") == "fetch"
        or "application/json" in request.headers.get("accept", "")
    )


# ---------------------------------------------------------------------------
# Guest cart helpers — cart stored in session for unauthenticated users
# ---------------------------------------------------------------------------

def _session_cart_key():
    return "guest_cart"


def _get_session_cart(request):
    """Returns the guest cart dict: {'{slug}_{size}': {'slug':…,'size':…,'quantity':…}}"""
    return request.session.get(_session_cart_key(), {})


def _save_session_cart(request, cart):
    request.session[_session_cart_key()] = cart
    request.session.modified = True


def _session_cart_items(request):
    """Returns a list of dicts with product objects resolved, for template use."""
    cart = _get_session_cart(request)
    items = []
    for key, entry in cart.items():
        try:
            product = Product.objects.select_related("category", "brand").prefetch_related("images", "sizes").get(
                slug=entry["slug"], status="active"
            )
            items.append({
                "key": key,
                "product": product,
                "size": entry["size"],
                "quantity": entry["quantity"],
            })
        except Product.DoesNotExist:
            pass
    return items


def _session_cart_count(request):
    return len(_get_session_cart(request))


# ---------------------------------------------------------------------------
# Cart context helper — works for both authenticated and guest users
# ---------------------------------------------------------------------------

def _cart_context(request):
    if request.user.is_authenticated:
        items = list(CartItem.objects.filter(user=request.user).select_related("product", "product__category"))
        # Give DB cart items a "key" attribute too, so templates can use
        # item.key for both DB items (pk) and guest/session items
        # (slug_size string) without needing to know which kind of cart
        # they're rendering.
        for i in items:
            i.key = str(i.id)
        total = sum(i.product.current_price * i.quantity for i in items)
        return {"items": items, "total": total, "is_db_cart": True}
    else:
        items = _session_cart_items(request)
        total = sum(i["product"].current_price * i["quantity"] for i in items)
        return {"items": items, "total": total, "is_db_cart": False}


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

def home(request):
    categories = Category.objects.all()
    featured = (
        Product.objects.filter(status="active")
        .select_related("category", "brand")
        .prefetch_related("images", "sizes")[:8]
    )
    return render(request, "store/home.html", {
        "categories": categories,
        "featured": featured,
        "hero_slides": HeroSlide.objects.filter(is_active=True),
        "brands": Brand.objects.all(),
    })


def shop(request):
    products = (
        Product.objects.filter(status="active")
        .select_related("category", "brand")
        .prefetch_related("images", "sizes")
    )
    category_slug = request.GET.get("category")
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=selected_category)

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(category__name__icontains=query)
            | Q(brand__name__icontains=query)
            | Q(description__icontains=query)
        ).distinct()

    products, sort = filter_and_sort_products(products, request)

    paginator = Paginator(products, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "store/shop.html", {
        "products": page_obj,
        "page_obj": page_obj,
        "categories": Category.objects.all(),
        "selected_category": selected_category,
        "query": query,
        "brands": Brand.objects.order_by("name"),
        "available_sizes": ProductSize.objects.order_by("size").values_list("size", flat=True).distinct(),
        "selected_brands": request.GET.getlist("brand"),
        "selected_sizes": request.GET.getlist("size"),
        "sort": sort,
        "sort_options": SORT_OPTIONS,
        "price_min": request.GET.get("price_min", ""),
        "price_max": request.GET.get("price_max", ""),
        "base_qs": querystring_without_page(request),
        "sort_qs": querystring_excluding(request, "page", "sort"),
        "clear_qs": querystring_excluding(request, "page", "sort", "brand", "size", "price_min", "price_max"),
    })


def search_suggestions(request):
    """Live search API: returns up to 8 matching products as JSON.
    Searches by name, category name, brand name, and description (keywords).
    Called via fetch() as the user types in the search bar."""
    q = request.GET.get("q", "").strip()
    if not q or len(q) < 2:
        return JsonResponse({"results": []})

    products = (
        Product.objects.filter(status="active")
        .select_related("category", "brand")
        .prefetch_related("images")
        .filter(
            Q(name__icontains=q)
            | Q(category__name__icontains=q)
            | Q(brand__name__icontains=q)
            | Q(description__icontains=q)
        )
        .distinct()[:8]
    )
    # Count total matches (without limit) for "View all N results" link
    total_count = (
        Product.objects.filter(status="active")
        .filter(
            Q(name__icontains=q)
            | Q(category__name__icontains=q)
            | Q(brand__name__icontains=q)
            | Q(description__icontains=q)
        )
        .distinct()
        .count()
    )
    results = []
    for p in products:
        img = p.primary_image
        results.append({
            "name": p.name,
            "slug": p.slug,
            "category": p.category.name if p.category else "",
            "brand": p.brand.name if p.brand else "",
            "price": str(p.current_price),
            "image": img.image.url if img else "",
            "url": f"/product/{p.slug}/",
        })
    return JsonResponse({"results": results, "total": total_count})


def about(request):
    return render(request, "store/about.html")


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category", "brand").prefetch_related("images", "sizes"),
        slug=slug, status="active",
    )
    images = product.ordered_images
    sizes = list(product.sizes.order_by("size"))
    reviews = product.reviews.select_related("user").all()
    rating_summary = reviews.aggregate(average=Avg("rating"), count=Count("id"))

    can_review = False
    existing_review = None
    if request.user.is_authenticated:
        existing_review = reviews.filter(user=request.user).first()
        has_delivered_purchase = OrderItem.objects.filter(
            order__user=request.user, product=product, order__status=Order.Status.FULFILLED,
        ).exists()
        can_review = has_delivered_purchase and existing_review is None

    return render(request, "store/product_detail.html", {
        "product": product,
        "images": images,
        "sizes": sizes,
        "reviews": reviews,
        "average_rating": rating_summary["average"] or 0,
        "review_count": rating_summary["count"] or 0,
        "can_review": can_review,
        "existing_review": existing_review,
        "rating_choices": Review.RATING_CHOICES,
        "related": Product.objects.filter(category=product.category, status="active")
                       .exclude(pk=product.pk).prefetch_related("images")[:4],
    })


@login_required
def submit_review(request, slug):
    if request.method != "POST":
        return redirect("store:product_detail", slug=slug)
    product = get_object_or_404(Product, slug=slug, status="active")

    already_reviewed = Review.objects.filter(user=request.user, product=product).exists()
    if already_reviewed:
        messages.error(request, "You've already reviewed this product.")
        return redirect("store:product_detail", slug=slug)

    has_delivered_purchase = OrderItem.objects.filter(
        order__user=request.user, product=product, order__status=Order.Status.FULFILLED,
    ).exists()
    if not has_delivered_purchase:
        messages.error(request, "Only customers with a delivered order for this product can leave a review.")
        return redirect("store:product_detail", slug=slug)

    try:
        rating = int(request.POST.get("rating", 0))
    except ValueError:
        rating = 0
    if rating < 1 or rating > 5:
        messages.error(request, "Please choose a rating from 1 to 5.")
        return redirect("store:product_detail", slug=slug)

    Review.objects.create(
        user=request.user, product=product, rating=rating,
        comment_text=request.POST.get("comment_text", "").strip(),
    )
    messages.success(request, "Thanks for your review!")
    return redirect("store:product_detail", slug=slug)


def cart_view(request):
    ctx = _cart_context(request)
    return render(request, "store/cart.html", ctx)


def cart_drawer(request):
    """Renders just the drawer's inner markup — used to refresh the slide-in
    cart panel via fetch() without a full page load."""
    ctx = _cart_context(request)
    return render(request, "store/_cart_drawer_body.html", ctx)


def add_to_cart(request):
    if request.method != "POST":
        return redirect("store:shop")
    slug = request.POST.get("slug")
    size = request.POST.get("size")
    quantity = int(request.POST.get("quantity", 1))
    referer = request.META.get("HTTP_REFERER") or "store:product_detail"
    product = get_object_or_404(Product, slug=slug, status="active")

    def fail(msg):
        if _wants_json(request):
            return JsonResponse({"success": False, "message": msg}, status=400)
        messages.error(request, msg)
        return redirect(referer) if referer != "store:product_detail" else redirect("store:product_detail", slug=slug)

    if not size:
        return fail("Please choose a size.")
    try:
        ps = product.sizes.get(size=size)
    except product.sizes.model.DoesNotExist:
        return fail("That size is unavailable.")
    if not ps.available:
        return fail(f"Size {size} is sold out.")
    if quantity > ps.stock:
        return fail(f"Only {ps.stock} left in size {size}.")

    if request.user.is_authenticated:
        item, created = CartItem.objects.get_or_create(
            user=request.user, product=product, size=size,
            defaults={"quantity": quantity},
        )
        if not created:
            item.quantity = min(item.quantity + quantity, ps.stock)
            item.save(update_fields=["quantity"])
        cart_count = CartItem.objects.filter(user=request.user).count()
    else:
        # Guest cart stored in session
        cart = _get_session_cart(request)
        key = f"{slug}_{size}"
        if key in cart:
            cart[key]["quantity"] = min(cart[key]["quantity"] + quantity, ps.stock)
        else:
            cart[key] = {"slug": slug, "size": size, "quantity": quantity}
        _save_session_cart(request, cart)
        cart_count = len(cart)

    message = f"Added {product.name} (size {size}) to your bag."

    if _wants_json(request):
        ctx = _cart_context(request)
        return JsonResponse({
            "success": True,
            "message": message,
            "cart_count": cart_count,
            "drawer_html": render_to_string("store/_cart_drawer_body.html", ctx, request=request),
        })

    messages.success(request, message)
    return redirect(referer)


def remove_from_cart(request, item_id):
    if request.user.is_authenticated:
        item = get_object_or_404(CartItem, pk=item_id, user=request.user)
        item.delete()
        cart_count = CartItem.objects.filter(user=request.user).count()
    else:
        # item_id is used as the cart key for guest carts
        cart = _get_session_cart(request)
        # item_id passed as string key for guest
        key = request.POST.get("cart_key") or str(item_id)
        cart.pop(key, None)
        _save_session_cart(request, cart)
        cart_count = len(cart)

    if _wants_json(request):
        ctx = _cart_context(request)
        return JsonResponse({
            "success": True,
            "cart_count": cart_count,
            "drawer_html": render_to_string("store/_cart_drawer_body.html", ctx, request=request),
        })
    messages.success(request, "Removed from your bag.")
    return redirect("store:cart")


def quick_view(request, slug):
    """Returns a partial with product summary + add-to-cart form for the
    quick-view modal, so browsing the grid never loses scroll position."""
    product = get_object_or_404(
        Product.objects.select_related("category", "brand").prefetch_related("images", "sizes"),
        slug=slug, status="active",
    )
    return render(request, "store/_quickview.html", {
        "product": product,
        "images": product.ordered_images,
        "sizes": list(product.sizes.order_by("size")),
    })


def checkout(request):
    """Checkout works for both authenticated and guest users.
    Guest users provide their details inline; no account is required.
    If a guest later signs in with Google using the same email, their
    orders can be associated via the email field.

    Every order — guest or authenticated — is paid for through Paystack.
    Submitting this form only validates the delivery details and then
    kicks off a Paystack transaction; the Order itself is created by
    _start_card_payment() once Paystack has accepted that request."""
    if request.user.is_authenticated:
        db_items = list(
            CartItem.objects.filter(user=request.user).select_related("product", "product__category")
        )
        if not db_items:
            messages.error(request, "Your bag is empty.")
            return redirect("store:cart")
        total = sum(i.product.current_price * i.quantity for i in db_items)
        # Normalise to a common structure shared with the guest cart
        items = [{"product": i.product, "size": i.size, "quantity": i.quantity} for i in db_items]
    else:
        session_items = _session_cart_items(request)
        if not session_items:
            messages.error(request, "Your bag is empty.")
            return redirect("store:cart")
        total = sum(i["product"].current_price * i["quantity"] for i in session_items)
        items = session_items

    # Pre-fill form fields for authenticated users
    prefill = {}
    if request.user.is_authenticated:
        prefill["full_name"] = request.user.display_name
        prefill["email"] = request.user.email

    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        phone = request.POST.get("phone", "").strip()
        email = request.POST.get("email", "").strip()
        address = request.POST.get("address", "").strip()
        pickup = bool(request.POST.get("pickup"))
        notes = request.POST.get("notes", "").strip()

        if not full_name or not phone or not email:
            messages.error(request, "Please fill in your name, phone, and email.")
            return render(request, "store/checkout.html", {
                "items": items, "total": total, "prefill": prefill,
            })
        if not pickup and not address:
            messages.error(request, "Please add a delivery address, or choose pickup at the store.")
            return render(request, "store/checkout.html", {
                "items": items, "total": total, "prefill": prefill,
            })

        return _start_card_payment(
            request, items, total,
            full_name=full_name, phone=phone, email=email,
            address=address, pickup=pickup, notes=notes,
        )

    return render(request, "store/checkout.html", {
        "items": items,
        "total": total,
        "prefill": prefill,
    })


def order_confirmation(request, order_id):
    """Order confirmation page — accessible by the order owner (authenticated)
    or by any session that just placed the order (guest)."""
    if request.user.is_authenticated:
        order = get_object_or_404(Order, pk=order_id, user=request.user)
    else:
        # Allow guest to see their just-placed order via session
        last_order_id = request.session.get("last_order_id")
        if str(last_order_id) != str(order_id):
            messages.error(request, "Order not found.")
            return redirect("store:shop")
        order = get_object_or_404(Order, pk=order_id, user__isnull=True)
    return render(request, "store/order_confirmation.html", {"order": order})


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items").order_by("-created_at")
    return render(request, "store/order_history.html", {"orders": orders})


def _start_card_payment(request, items, total, *, full_name, phone, email, address, pickup, notes):
    """Kick off a Paystack transaction for a card payment. Works for both
    authenticated and guest checkouts. The Order and its Transaction are
    only created once Paystack has accepted the initialize request, so a
    customer whose payment never starts still has an intact cart to
    retry with.

    `items` is a list of {"product", "size", "quantity"} dicts — the
    common shape produced by checkout() for both DB (authenticated) and
    session (guest) carts.
    """
    is_authenticated = request.user.is_authenticated
    user_key = str(request.user.id) if is_authenticated else "GUEST"
    reference = f"BH-{user_key}-{uuid.uuid4().hex[:10].upper()}"
    currency = getattr(settings, "PAYSTACK_CURRENCY", "KES")
    amount_subunit = int((total * 100).to_integral_value())
    callback_url = request.build_absolute_uri(reverse("payments:callback"))

    try:
        data = paystack.initialize_transaction(
            email=email,
            amount_subunit=amount_subunit,
            reference=reference,
            callback_url=callback_url,
            currency=currency,
            metadata={"full_name": full_name, "phone": phone},
        )
    except paystack.PaystackError as exc:
        messages.error(request, f"We couldn't start your payment ({exc}). Please try again.")
        return render(request, "store/checkout.html", {"items": items, "total": total, "prefill": {}})

    order = Order.objects.create(
        user=request.user if is_authenticated else None,
        full_name=full_name,
        phone=phone,
        email=email,
        address=address,
        pickup=pickup,
        notes=notes,
        payment_method=Order.PaymentMethod.CARD,
        status=Order.Status.PENDING,
        total=total,
    )
    for item in items:
        OrderItem.objects.create(
            order=order,
            product=item["product"],
            product_name=item["product"].name,
            size=item["size"],
            quantity=item["quantity"],
            price=item["product"].current_price,
        )
    Transaction.objects.create(
        user=request.user if is_authenticated else None,
        order=order,
        reference=reference,
        email=email,
        amount=total,
        amount_subunit=amount_subunit,
        currency=currency,
        authorization_url=data.get("authorization_url", ""),
        access_code=data.get("access_code", ""),
    )

    # Clear whichever cart applies now that the order has been created —
    # if the customer abandons the Paystack page the order is left
    # "pending" so staff can still see it (and the customer can retry
    # payment from their order confirmation page).
    if is_authenticated:
        CartItem.objects.filter(user=request.user).delete()
    else:
        _save_session_cart(request, {})

    # Let a guest come back to their confirmation/receipt page after
    # Paystack redirects them, without needing an account.
    request.session["last_order_id"] = order.id

    return redirect(data["authorization_url"])
