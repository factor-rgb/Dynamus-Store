import random
from .models import advertisement

def advertisement_context(request):
    ads = list(advertisement.objects.all())
    ad = random.choice(ads) if ads else None

    return {
        "advertisement": ad
    }