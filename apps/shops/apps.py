from django.apps import AppConfig


class ShopsConfig(AppConfig):
    name = 'shops'
    display_name = "Shops"

    def ready(self) -> None:
        from . import signals  # noqa: F401
