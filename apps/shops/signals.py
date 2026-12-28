from django.db.models import F
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Shop, ShopRating


@receiver(
    post_delete,
    sender=ShopRating,
    dispatch_uid="shops.decrement_rating_totals_on_rating_delete",
)
def decrement_shop_rating_totals(
    sender,
    instance: ShopRating,
    using: str,
    **kwargs,
) -> None:
    Shop.objects.using(using).filter(pk=instance.shop_id).update(
        rating_sum=F("rating_sum") - instance.rating,
        rating_count=F("rating_count") - 1,
    )
