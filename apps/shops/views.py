from django.db.models import OuterRef, QuerySet, Subquery
from django.db.transaction import atomic
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.status import HTTP_200_OK

from .filters import ProductFilter, ShopFilter
from .models import Color, Product, ProductImage, Shop, ShopComment, ShopRating
from .permissions import (
    IsProductImageOwner,
    IsProductOwner,
    IsShopOwner,
    IsShopRatingAuthor,
)
from .serializers import (
    ColorSerializer,
    ProductImageOrderSerializer,
    ProductImageSerializer,
    ProductSerializer,
    ShopCommentSerializer,
    ShopRatingRetrieveSerializer,
    ShopRatingSerializer,
    ShopSerializer,
)

# Create your views here.


def compact_product_image_positions(product_id: int) -> None:
    images = ProductImage.objects.filter(product_id=product_id).order_by(
        "position", "pk"
    )

    for position, image in enumerate(images):
        if image.position != position:
            image.position = position
            image.save(update_fields=["position"])


class ColorListView(ListAPIView):
    queryset = Color.objects.all()
    serializer_class = ColorSerializer


class ShopListCreateView(ListCreateAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer
    filterset_class = ShopFilter

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [IsAuthenticated()]

        return [AllowAny()]


class ShopDetailView(RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete"]
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method in ["PATCH", "DELETE"]:
            return [IsAuthenticated(), IsShopOwner()]

        return [AllowAny()]


class ShopMyView(ListAPIView):
    permission_classes = IsAuthenticated,
    serializer_class = ShopSerializer

    def get_queryset(self) -> QuerySet[Shop]:  # type:ignore
        if getattr(self, "swagger_fake_view", False):
            return Shop.objects.all()

        return Shop.objects.filter(owner=self.request.user)


class ShopProductListCreateView(ListCreateAPIView):
    serializer_class = ProductSerializer
    filterset_class = ProductFilter

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [IsAuthenticated(), IsShopOwner()]

        return [AllowAny()]

    def get_queryset(self) -> QuerySet[Product]:  # type: ignore
        queryset: QuerySet[Product]

        if getattr(self, "swagger_fake_view", False):
            queryset = Product.objects.all()
        else:
            queryset = Product.objects.filter(shop=self.kwargs["pk"])

        return queryset.select_related("shop").prefetch_related("colors", "images")

    def perform_create(self, serializer: ProductSerializer) -> None:
        shop: Shop = get_object_or_404(klass=Shop, pk=self.kwargs["pk"])
        self.check_object_permissions(request=self.request, obj=shop)
        serializer.save(shop=shop)


class ProductListView(ListAPIView):
    queryset = Product.objects\
        .select_related("shop")\
        .prefetch_related("colors", "images")
    serializer_class = ProductSerializer
    filterset_class = ProductFilter


class ProductDetailView(RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete"]
    queryset = Product.objects\
        .select_related("shop")\
        .prefetch_related("colors", "images")
    serializer_class = ProductSerializer

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method in ["PATCH", "DELETE"]:
            return [IsAuthenticated(), IsProductOwner()]

        return [AllowAny()]


class ProductProductImageListCreateOrderView(ListCreateAPIView):
    http_method_names = ["get", "post", "put"]
    serializer_class = ProductImageSerializer

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method in ["POST", "PUT"]:
            return [IsAuthenticated(), IsProductOwner()]

        return [AllowAny()]

    def get_queryset(self) -> QuerySet[ProductImage]:  # type:ignore
        if getattr(self, "swagger_fake_view", False):
            return ProductImage.objects.all()

        return ProductImage.objects.filter(product=self.kwargs["pk"])

    @extend_schema(request=ProductImageOrderSerializer, responses=ProductImageSerializer(many=True))
    def put(self, request: Request, *args, **kwargs) -> Response:
        with atomic():
            product: Product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=self.kwargs["pk"],
            )
            self.check_object_permissions(request=self.request, obj=product)

            serializer = ProductImageOrderSerializer(
                data=request.data,
                context={"product": product}
            )
            serializer.is_valid(raise_exception=True)

            image_ids: list[int] = \
                serializer.validated_data["images"]  # type:ignore

            images: list[ProductImage] = list(
                self.get_queryset().select_for_update().order_by("position", "pk")
            )
            images_by_id: dict[int, ProductImage] = {
                image.pk: image for image in images
            }

            offset = max((image.position for image in images), default=-1) + 1
            for image in images:
                image.position += offset

            ProductImage.objects.bulk_update(
                objs=images,
                fields=["position"]
            )

            for position, image_id in enumerate(image_ids):
                images_by_id[image_id].position = position

            ProductImage.objects.bulk_update(
                objs=images,
                fields=["position"],
            )

            ordered_images: QuerySet[ProductImage] = self.get_queryset().order_by(
                "position", "pk"
            )
            data = ProductImageSerializer(instance=ordered_images, many=True).data

        return Response(data=data, status=HTTP_200_OK)

    def perform_create(self, serializer: ProductImageSerializer):
        with atomic():
            product: Product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=self.kwargs["pk"],
            )
            self.check_object_permissions(request=self.request, obj=product)

            compact_product_image_positions(product_id=product.pk)
            position: int = product.images.count()
            if position >= 3:
                raise ValidationError(
                    "A product can have a maximum of 3 images."
                )

            serializer.save(product=product, position=position)


class ProductImageDetailView(RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete"]
    queryset = ProductImage.objects.all()
    serializer_class = ProductImageSerializer

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method in ["PATCH", "DELETE"]:
            return [IsAuthenticated(), IsProductImageOwner()]

        return [AllowAny()]

    def perform_destroy(self, instance: ProductImage) -> None:
        with atomic():
            product: Product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=instance.product_id,
            )
            locked_image = ProductImage.objects.select_for_update().filter(
                pk=instance.pk,
                product=product,
            ).first()
            if locked_image is not None:
                locked_image.delete()
                compact_product_image_positions(product_id=product.pk)


class ShopRatingRetrieveCreateView(CreateAPIView):
    http_method_names = ["get", "post"]
    queryset = ShopRating.objects.all()
    serializer_class = ShopRatingSerializer

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [IsAuthenticated()]

        return [AllowAny()]

    @extend_schema(responses=ShopRatingRetrieveSerializer)
    def get(self, request: Request, *args, **kwargs) -> Response:
        shop: Shop = get_object_or_404(klass=Shop, pk=kwargs["pk"])

        return Response(data={"rating": shop.rating}, status=HTTP_200_OK)

    def perform_create(self, serializer: ShopRatingSerializer):
        with atomic():
            shop: Shop = get_object_or_404(klass=Shop.objects.select_for_update(), pk=self.kwargs["pk"])

            already_rated = ShopRating.objects.filter(
                shop=shop,
                author=self.request.user
            ).exists()

            if already_rated:
                raise ValidationError({
                    "rating": ["You have already rated this shop."]
                })

            serializer.save(shop=shop)


class ShopRatingDetailView(RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete"]
    serializer_class = ShopRatingSerializer
    lookup_url_kwarg = "rating_pk"

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method in ["PATCH", "DELETE"]:
            return [IsAuthenticated(), IsShopRatingAuthor()]

        return [AllowAny()]

    def get_queryset(self) -> QuerySet[ShopRating]:  # type:ignore
        return ShopRating.objects.filter(shop_id=self.kwargs["pk"])


class ShopCommentListCreateView(ListCreateAPIView):
    serializer_class = ShopCommentSerializer

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [IsAuthenticated()]

        return [AllowAny()]

    def get_queryset(self) -> QuerySet[ShopComment]:  # type:ignore
        if getattr(self, "swagger_fake_view", False):
            return ShopComment.objects.all()

        rating_subquery = ShopRating.objects.filter(
            shop=OuterRef("shop"),
            author=OuterRef("author"),
        ).values("rating")[:1]

        return (
            ShopComment.objects
            .filter(shop_id=self.kwargs["pk"])
            .annotate(comment_rating=Subquery(rating_subquery))
            .select_related("author")
        )

    def perform_create(self, serializer: ShopCommentSerializer):
        shop: Shop = get_object_or_404(klass=Shop, pk=self.kwargs["pk"])
        serializer.save(shop=shop)
