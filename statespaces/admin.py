from django.contrib import admin
from .models import (Amenity, Assignment, Building, Customer,
                     Employee, Reservation, Venue, Renovation)

for model in (Building, Venue, Amenity, Employee, Assignment, Customer, Reservation, Renovation):
    admin.site.register(model)
