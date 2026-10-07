from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import View

from .models import Product, ProductImage, Shop, ShopComment, ShopRating


class IsShopOwner(BasePermission):
    def has_object_permission(  # type:ignore
        self,
        request: Request,
        view: View,
        obj: Shop
    ) -> bool:
        return obj.owner == request.user


class IsProductOwner(BasePermission):
    def has_object_permission(  # type:ignore
        self,
        request: Request,
        view: View,
        obj: Product
    ) -> bool:
        return obj.shop.owner == request.user


class IsProductImageOwner(BasePermission):
    def has_object_permission(  # type:ignore
        self,
        request: Request,
        view: View,
        obj: ProductImage
    ) -> bool:
        return obj.product.shop.owner == request.user


class IsShopRatingAuthor(BasePermission):
    def has_object_permission(  # type:ignore
        self,
        request: Request,
        view: View,
        obj: ShopRating
    ) -> bool:
        return obj.author == request.user
