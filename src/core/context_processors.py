import random

from .models import Advertisement


def advertisement_context(request):
    ads = list(Advertisement.objects.all())
    ad = random.choice(ads) if ads else None

    return {
        "advertisement": ad
    }