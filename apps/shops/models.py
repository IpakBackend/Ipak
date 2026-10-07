from typing import Any

from colorfield.fields import ColorField
from django.contrib.gis.db.models import PointField
from django.contrib.postgres.fields import ArrayField
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db.models import (
    CASCADE,
    BooleanField,
    CharField,
    DateTimeField,
    ForeignKey,
    ImageField,
    Manager,
    ManyToManyField,
    Model,
    PositiveIntegerField,
    PositiveSmallIntegerField,
    TextField,
    UniqueConstraint,
)
from django.db.models.manager import Manager
from django.db.transaction import atomic
from django_countries.fields import CountryField
from django_stubs_ext.db.models import TypedModelMeta
from phonenumber_field.modelfields import PhoneNumberField

SIZE_SYSTEM_CHOICES = [
    ("alpha", "Alpha"),
    ("numeric", "Numeric")
]

ALPHA_SIZES = {"XXS", "XS", 'S', 'M', 'L', "XL", "XXL", "3XL", "4XL"}

CATEGORY_CHOICES = [
    ("shoes", "Shoes"),
    ("tops", "Tops"),
    ("bottoms", "Bottoms"),
    ("dresses", "Dresses"),
    ("outerwear", "Outerwear"),
    ("underwear", "Underwear"),
    ("accessories", "Accessories"),
    ("others", "Others")
]

GENDER_CHOICES = [
    ("male", "Male"),
    ("female", "Female"),
    ("unisex", "Unisex")
]

# Create your models here.


class ColorManager(Manager):
    def create(self, **kwargs: Any) -> Any:
        if "name" in kwargs:
            kwargs["name"] = kwargs["name"].lower()

        if "hex_value" in kwargs:
            kwargs["hex_value"] = kwargs["hex_value"].capitalize()

        return super().create(**kwargs)


class Color(Model):
    name = CharField(max_length=24, unique=True)
    hex_value = ColorField(unique=True)
    # hex_value = CharField(
    #     max_length=6,
    #     unique=True,
    #     validators=[hexadecimal_validator]
    # )

    def __str__(self) -> str:
        return self.name.capitalize()

    class Meta(TypedModelMeta):
        ordering = "id",


class Shop(Model):
    name = CharField(max_length=64)
    description = CharField(max_length=255)
    address = CharField(max_length=128)
    phone_number = PhoneNumberField()
    contact_information = CharField(max_length=64, blank=True)
    opening_hours = CharField(max_length=128)
    location = PointField(geography=True, srid=4326)
    owner = ForeignKey(to="accounts.Account", on_delete=CASCADE)
    rating_sum = PositiveIntegerField(default=0)
    rating_count = PositiveIntegerField(default=0)

    ratings: Manager["ShopRating"]
    comments: Manager["ShopComment"]

    @property
    def rating(self) -> int:
        count: int = self.rating_count
        if count == 0:
            return 0

        return (self.rating_sum * 2 + count) // (2 * count)


class Product(Model):
    name = CharField(max_length=32)
    category = CharField(
        max_length=16,
        default="others",
        choices=CATEGORY_CHOICES
    )
    material = CharField(max_length=32, blank=True)
    gender = CharField(max_length=6, choices=GENDER_CHOICES, default="unisex")
    description = CharField(max_length=255)
    brand = CharField(max_length=32)
    manufacturer_country = CountryField(null=True)
    size_system = CharField(
        max_length=7,
        null=True,
        choices=SIZE_SYSTEM_CHOICES
    )
    sizes = ArrayField(
        base_field=CharField(max_length=8),
        null=True
    )
    colors = ManyToManyField(to=Color)
    shop = ForeignKey(to=Shop, on_delete=CASCADE)
    is_available = BooleanField(default=True)
    images: Manager["ProductImage"]


class ProductImage(Model):
    product = ForeignKey(to=Product, on_delete=CASCADE, related_name="images")
    image = ImageField(upload_to="products/")
    position = PositiveSmallIntegerField(default=0)

    class Meta(TypedModelMeta):
        constraints = [
            UniqueConstraint(
                fields=["product", "position"],
                name="unique_product_image_position"
            )
        ]
        ordering = "product", "-position"


class ShopRating(Model):
    shop = ForeignKey(to=Shop, on_delete=CASCADE, related_name="ratings")
    shop_id: int
    author = ForeignKey(
        to="accounts.Account",
        on_delete=CASCADE,
        related_name="shop_ratings"
    )
    rating = PositiveSmallIntegerField(validators=[
        MinValueValidator(limit_value=1),
        MaxValueValidator(limit_value=10)
    ])
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    def add_to_shop(self) -> None:
        shop: Shop = Shop.objects.select_for_update().get(pk=self.shop_id)

        shop.rating_sum += self.rating
        shop.rating_count += 1

        shop.save(
            update_fields=["rating_sum", "rating_count"],
        )

    def update_shop_rating(self, old_rating: int) -> None:
        shop: Shop = Shop.objects.select_for_update().get(pk=self.shop_id)

        shop.rating_sum += self.rating - old_rating

        shop.save(update_fields=["rating_sum"])

    def remove_from_shop(self) -> None:
        shop: Shop = Shop.objects.select_for_update().get(pk=self.shop_id)

        shop.rating_sum -= self.rating
        shop.rating_count -= 1

        shop.save(
            update_fields=["rating_sum", "rating_count"],
        )

    @atomic
    def save(self, *args, **kwargs) -> None:
        if self.pk is None:
            super().save(*args, **kwargs)

            self.add_to_shop()
        else:
            old_rating = ShopRating.objects.get(pk=self.pk).rating

            super().save(*args, **kwargs)

            self.update_shop_rating(old_rating=old_rating)

    @atomic
    def delete(self, *args, **kwargs) -> tuple[int, dict[str, int]]:
        self.remove_from_shop()

        return super().delete(*args, **kwargs)

    class Meta(TypedModelMeta):
        constraints = [
            UniqueConstraint(
                fields=["shop", "author"],
                name="unique_shop_rating_per_user"
            ),
        ]


class ShopComment(Model):
    shop = ForeignKey(to=Shop, on_delete=CASCADE, related_name="comments")
    author = ForeignKey(
        to="accounts.Account",
        on_delete=CASCADE,
        related_name="shop_comments"
    )
    text = TextField()
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)
    updated_at = DateTimeField(auto_now=True)
