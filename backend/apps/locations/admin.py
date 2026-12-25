from django.contrib import admin

from .models import District, IndianState, Pincode

admin.site.register(IndianState)
admin.site.register(District)
admin.site.register(Pincode)
