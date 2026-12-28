from django.urls import include, path

from .views import (
    ProductDetailView,
    ProductImageDetailView,
    ProductListView,
    ProductProductImageListCreateOrderView,
    ShopCommentListCreateView,
    ShopDetailView,
    ShopListCreateView,
    ShopMyView,
    ShopProductListCreateView,
    ShopRatingDetailView,
    ShopRatingRetrieveCreateView,
)

urlpatterns = [
    path('', ShopListCreateView.as_view()),
    path("my/", ShopMyView.as_view()),
    path("products/", include([
        path('', ProductListView.as_view()),
        path("<int:pk>/", include([
            path('', ProductDetailView.as_view()),
            path("images/", ProductProductImageListCreateOrderView.as_view())
        ])),
        path("images/<int:pk>/", ProductImageDetailView.as_view())
    ])),
    path("<int:pk>/", include([
        path('', ShopDetailView.as_view()),
        path("products/", ShopProductListCreateView.as_view()),
        path("ratings/", include([
            path('', ShopRatingRetrieveCreateView.as_view()),
            path("<int:rating_pk>/", ShopRatingDetailView.as_view())
        ])),
        path("comments/", ShopCommentListCreateView.as_view())
    ]))
]
