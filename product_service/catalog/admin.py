from django.contrib import admin

from catalog.infrastructure.models import BrandModel, CategoryModel, ProductModel, ProductTypeModel, VariantModel


@admin.register(CategoryModel)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug")


@admin.register(BrandModel)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "country")


@admin.register(ProductTypeModel)
class ProductTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "name")


class VariantInline(admin.TabularInline):
    model = VariantModel
    extra = 0


@admin.register(ProductModel)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "sku", "price", "stock", "category", "brand", "product_type", "is_active")
    list_filter = ("category", "brand", "product_type", "is_active")
    search_fields = ("name", "sku", "description")
    inlines = [VariantInline]
