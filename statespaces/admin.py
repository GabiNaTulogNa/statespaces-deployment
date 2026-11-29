from django.contrib import admin
from .models import (Amenity, Assignment, Building, Customer,
                     Employee, Reservation, Venue)

for model in (Building, Venue, Amenity, Employee, Assignment, Customer, Reservation):
    admin.site.register(model)

#Renovation is left out because Django 5.2's admin may not support composite-key models. Add Renovation rows from python manage.py shell instead.