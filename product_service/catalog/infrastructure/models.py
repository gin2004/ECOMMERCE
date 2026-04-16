from django.db import models


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class CategoryModel(TimestampedModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        db_table = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class BrandModel(TimestampedModel):
    name = models.CharField(max_length=100, unique=True)
    country = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "brands"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ProductTypeModel(TimestampedModel):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "product_types"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ProductModel(TimestampedModel):
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    image = models.URLField(max_length=500, blank=True, null=True)
    category = models.ForeignKey(CategoryModel, on_delete=models.PROTECT, related_name="products")
    brand = models.ForeignKey(BrandModel, on_delete=models.PROTECT, related_name="products")
    product_type = models.ForeignKey(ProductTypeModel, on_delete=models.PROTECT, related_name="products")
    attributes = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "products"
        ordering = ["id"]

    def __str__(self):
        return self.name


class VariantModel(TimestampedModel):
    product = models.ForeignKey(ProductModel, on_delete=models.CASCADE, related_name="variants")
    name = models.CharField(max_length=120)
    sku = models.CharField(max_length=64, unique=True)
    extra_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    attributes = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "variants"
        ordering = ["id"]

    def __str__(self):
        return f"{self.product.name} - {self.name}"
