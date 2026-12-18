from django.conf import settings


def demo(request) -> dict:
    return {"demo": settings.DEMO, "max_iteraciones": settings.MAX_ITERACIONES}
