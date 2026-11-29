import datetime

from django.contrib.auth.models import User
from django.db import models
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from django.utils import timezone


class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True)  
    customer_id = models.BigAutoField(primary_key=True)
    last_name = models.CharField(max_length=255)
    first_name = models.CharField(max_length=255)
    middle_initial = models.CharField(max_length=1, blank=True)
    birth_date = models.DateField()

    class Meta:
        db_table = 'customer'
        constraints = [
            models.CheckConstraint(
                condition=Q(birth_date__gte=datetime.date(1900, 1, 1)),
                name='chk_customer_birth_min'),
        ]

    def __str__(self):
        return f"{self.last_name}, {self.first_name} {self.middle_initial}".strip()


class Building(models.Model):
    building_id = models.BigAutoField(primary_key=True)
    building_name = models.CharField(max_length=255)
    street = models.CharField(max_length=255)
    district = models.CharField(max_length=255)
    city = models.CharField(max_length=255)

    class Meta:
        db_table = 'building'

    def __str__(self):
        return self.building_name


class Employee(models.Model):
    employee_id = models.BigAutoField(primary_key=True)
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    building = models.ForeignKey(
        Building, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='employees')
    manager = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='subordinates')

    class Meta:
        db_table = 'employee'

    def __str__(self):
        return f"{self.last_name}, {self.first_name}"


class Venue(models.Model):
    venue_id = models.BigAutoField(primary_key=True)
    venue_name = models.CharField(max_length=255)
    floor_area = models.IntegerField()
    venue_type = models.CharField(max_length=255)
    capacity = models.IntegerField()
    floor = models.CharField(max_length=5)          # e.g. 'GF', '5F', '6F'
    in_use = models.BooleanField(default=False)
    fully_booked = models.BooleanField(default=False)
    building = models.ForeignKey(
        Building, on_delete=models.RESTRICT, related_name='venues')

    class Meta:
        db_table = 'venue'
        constraints = [
            models.CheckConstraint(condition=Q(floor_area__gt=0), name='chk_venue_area'),
            models.CheckConstraint(condition=Q(capacity__gt=0), name='chk_venue_capacity'),
        ]

    def __str__(self):
        return self.venue_name


class Assignment(models.Model):
    assignment_id = models.BigAutoField(primary_key=True)
    date_of_assignment = models.DateField()
    venue = models.ForeignKey(
        Venue, on_delete=models.RESTRICT, related_name='assignments')
    employee = models.ForeignKey(
        Employee, on_delete=models.RESTRICT, related_name='assignments')

    class Meta:
        db_table = 'assignment'
        constraints = [
            models.UniqueConstraint(fields=['venue', 'employee'], name='uq_assignment'),
        ]

    def __str__(self):
        return f"{self.employee} -> {self.venue}"


class Reservation(models.Model):
    reservation_id = models.BigAutoField(primary_key=True)
    participant_count = models.IntegerField()
    start_date_time = models.DateTimeField()
    end_date_time = models.DateTimeField()
    venue = models.ForeignKey(
        Venue, on_delete=models.RESTRICT, related_name='reservations')
    customer = models.ForeignKey(
        Customer, on_delete=models.RESTRICT, related_name='reservations')

    class Meta:
        db_table = 'reservation'
        constraints = [
            models.CheckConstraint(
                condition=Q(participant_count__gt=0), name='chk_res_count',
                violation_error_message='Participants must be at least 1.'),
            models.CheckConstraint(
                condition=Q(end_date_time__gt=F('start_date_time')), name='chk_res_times',
                violation_error_message='The end time must be after the start time.'),
        ]

    def __str__(self):
        return f"Reservation {self.reservation_id}: {self.venue}"

    def clean(self):
        super().clean()
        if not (self.venue_id and self.start_date_time and self.end_date_time):
            return
        if self.end_date_time <= self.start_date_time:
            return  

        errors = {}

        # Capacity constraint
        if self.participant_count and self.participant_count > self.venue.capacity:
            errors['participant_count'] = [
                f'This venue holds at most {self.venue.capacity} participants.']

        # No overlap constraint
        overlapping = Reservation.objects.filter(
            venue_id=self.venue_id,
            start_date_time__lt=self.end_date_time,
            end_date_time__gt=self.start_date_time,
        ).exclude(pk=self.pk)
        if overlapping.exists():
            errors.setdefault('venue', []).append(
                'This venue is already reserved for an overlapping time.')

        #Renovation Constraint
        first_day = timezone.localtime(self.start_date_time).date()
        last_day = timezone.localtime(self.end_date_time).date()
        if Renovation.objects.filter(
                venue_id=self.venue_id, start_date__lte=last_day,
        ).filter(Q(end_date__isnull=True) | Q(end_date__gte=first_day)).exists():
            errors.setdefault('venue', []).append(
                'This venue is under renovation during the selected dates.')

        if errors:
            raise ValidationError(errors)

class Amenity(models.Model):
    amenity_id = models.BigAutoField(primary_key=True)
    amenity_type = models.CharField(max_length=255)
    amenity_description = models.CharField(max_length=255, blank=True)
    quantity = models.IntegerField()
    venue = models.ForeignKey(
        Venue, on_delete=models.CASCADE, related_name='amenities')

    class Meta:
        db_table = 'amenity'
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name='chk_amenity_qty'),
        ]

    def __str__(self):
        return f"{self.amenity_type} ({self.venue})"

class Renovation(models.Model):
    venue = models.ForeignKey(
        Venue, on_delete=models.CASCADE, related_name='renovations')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)   # null = still ongoing
    renovation_description = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'renovation'
        constraints = [
            models.UniqueConstraint(
                fields=['venue', 'start_date'], name='uq_renovation_venue_start',
                violation_error_message='This venue already has a renovation starting on that date.'),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F('start_date')),
                name='chk_renovation_dates'),
        ]

    @property
    def status(self):               
        return 'Ongoing' if self.end_date is None else 'Completed'