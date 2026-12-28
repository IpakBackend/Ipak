import json
import math

from django.contrib.gis.geos import GEOSGeometry
from django.contrib.gis.geos.error import GEOSException
from drf_spectacular.utils import extend_schema_field
from rest_framework.exceptions import ValidationError
from rest_framework.serializers import (
    ChoiceField,
    Field,
    FloatField,
    IntegerField,
    ListField,
    ModelSerializer,
    Serializer,
    SerializerMethodField,
)

from .models import Color, Product, ProductImage, Shop, ShopComment, ShopRating


class GeoJSONPointSchema(Serializer):
    type = ChoiceField(choices=("Point",))
    coordinates = ListField(
        child=FloatField(),
        min_length=2,
        max_length=3,
    )


@extend_schema_field(field=GeoJSONPointSchema)
class GeoJSONPointField(Field):
    def to_internal_value(self, data):
        if not isinstance(data, dict) or data.get("type") != "Point":
            raise ValidationError("Expected a GeoJSON Point.")

        coordinates = data.get("coordinates")
        if (
            not isinstance(coordinates, (list, tuple))
            or len(coordinates) not in (2, 3)
            or any(
                isinstance(coordinate, bool)
                or not isinstance(coordinate, (int, float))
                for coordinate in coordinates
            )
        ):
            raise ValidationError(
                "Point coordinates must contain two or three finite numbers."
            )

        try:
            if not all(math.isfinite(coordinate) for coordinate in coordinates):
                raise ValidationError("Point coordinates must be finite numbers.")
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValidationError(
                "Point coordinates must be finite numbers."
            ) from exc

        longitude, latitude = coordinates[:2]
        if not -180 <= longitude <= 180:
            raise ValidationError("Longitude must be between -180 and 180.")
        if not -90 <= latitude <= 90:
            raise ValidationError("Latitude must be between -90 and 90.")

        try:
            point = GEOSGeometry(json.dumps(data), srid=4326)
        except (TypeError, ValueError, GEOSException) as exc:
            raise ValidationError("Invalid GeoJSON Point.") from exc

        if point.geom_type != "Point":
            raise ValidationError("Expected a GeoJSON Point.")

        return point

    def to_representation(self, value):
        if value is None:
            return None
        return json.loads(value.geojson)


class ColorSerializer(ModelSerializer):
    name = SerializerMethodField(method_name="get_name")

    class Meta:
        model = Color
        fields = "id", "name", "hex_value"
        read_only_fields = "id",

    def get_name(self, obj: Color) -> str:
        return str(obj)


class ShopSerializer(ModelSerializer):
    location = GeoJSONPointField()

    class Meta:
        model = Shop
        fields = "id", "name", "description", \
            "address", "phone_number", "contact_information", \
            "opening_hours", "location", "owner", "rating"
        read_only_fields = "id", "owner"

    def create(self, validated_data: dict[str, int | str]) -> Shop:
        validated_data["owner"] = self.context["request"].user
        return super().create(validated_data=validated_data)


class ProductImageSerializer(ModelSerializer):
    class Meta:
        model = ProductImage
        fields = "id", "image", "position"
        read_only_fields = "id", "position"


class ProductSerializer(ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = "id", "name", "gender", "material", "category", \
            "description", "brand", "manufacturer_country", \
            "size_system", "sizes", "colors", "shop", "is_available", "images"
        read_only_fields = "id", "shop", "images"


class ProductImageOrderSerializer(Serializer):
    images = ListField(child=IntegerField(min_value=1), min_length=1)

    def validate_images(self, value):
        product: Product = self.context["product"]

        if len(value) != product.images.count():
            raise ValidationError(
                "All product images must be included."
            )

        if len(value) != len(set(value)):
            raise ValidationError(
                "Image IDs must be unique."
            )

        actual_ids = set(
            product.images.values_list("id", flat=True)
        )

        if set(value) != actual_ids:
            raise ValidationError(
                "Invalid image IDs."
            )

        return value


class ShopRatingSerializer(ModelSerializer):
    class Meta:
        model = ShopRating
        fields = "id", "author", "rating", "created_at", "updated_at"
        read_only_fields = "id", "author", "created_at", "updated_at"

    def create(self, validated_data: dict[str, int | str]) -> ShopRating:
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data=validated_data)


class ShopRatingRetrieveSerializer(Serializer):
    rating = IntegerField(read_only=True, min_value=0, max_value=10)


class ShopCommentSerializer(ModelSerializer):
    rating = IntegerField(
        min_value=0,
        max_value=10,
        source="comment_rating",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ShopComment
        fields = "id", "author", "text", "rating", "created_at", "updated_at"
        read_only_fields = "id", "author", "rating", "created_at", "updated_at"

    def create(self, validated_data: dict[str, int | str]) -> ShopComment:
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data=validated_data)
