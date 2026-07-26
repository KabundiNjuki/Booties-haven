from django.db.models import Case, DecimalField, F, When

SORT_OPTIONS = {
    "newest": "Newest",
    "price_asc": "Price: Low to High",
    "price_desc": "Price: High to Low",
    "name_asc": "Name: A to Z",
}

_ORDER_BY = {
    "newest": ("-created_at",),
    "price_asc": ("effective_price", "-created_at"),
    "price_desc": ("-effective_price", "-created_at"),
    "name_asc": ("name",),
}

PAGE_SIZE = 12


def annotate_effective_price(queryset):
    """Adds `effective_price` -- the offer price when a valid offer is
    active, otherwise the regular price -- so we can filter/sort by "the
    price the customer actually pays" in the database."""
    return queryset.annotate(
        effective_price=Case(
            When(
                offer_active=True,
                offer_price__isnull=False,
                offer_price__lt=F("regular_price"),
                then=F("offer_price"),
            ),
            default=F("regular_price"),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        )
    )


def filter_and_sort_products(products, request):
    """Applies brand/size/price filters and sorting from GET params to a
    Product queryset. Returns (queryset, sort_key) -- the caller still
    needs to paginate it.

    Supported GET params: brand (repeatable), size (repeatable),
    price_min, price_max, sort.
    """
    products = annotate_effective_price(products)

    brands = request.GET.getlist("brand")
    if brands:
        products = products.filter(brand__slug__in=brands)

    sizes = request.GET.getlist("size")
    if sizes:
        products = products.filter(sizes__size__in=sizes, sizes__stock__gt=0).distinct()

    price_min = request.GET.get("price_min", "").strip()
    if price_min:
        try:
            products = products.filter(effective_price__gte=float(price_min))
        except ValueError:
            pass

    price_max = request.GET.get("price_max", "").strip()
    if price_max:
        try:
            products = products.filter(effective_price__lte=float(price_max))
        except ValueError:
            pass

    sort = request.GET.get("sort", "newest")
    if sort not in _ORDER_BY:
        sort = "newest"
    products = products.order_by(*_ORDER_BY[sort])

    return products, sort


def querystring_excluding(request, *keys):
    """The current GET querystring with the given params stripped out, so
    links can append their own version of just those params without
    duplicating them."""
    qs = request.GET.copy()
    for key in keys:
        qs.pop(key, None)
    return qs.urlencode()


def querystring_without_page(request):
    """Shortcut for pagination links: keep filters/sort, drop only `page`."""
    return querystring_excluding(request, "page")
