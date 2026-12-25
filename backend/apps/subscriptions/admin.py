from django.contrib import admin

from .models import PharmacySubscription, SubscriptionEvent, SubscriptionPayment, SubscriptionPlan

admin.site.register(SubscriptionPlan)
admin.site.register(PharmacySubscription)
admin.site.register(SubscriptionPayment)
admin.site.register(SubscriptionEvent)
