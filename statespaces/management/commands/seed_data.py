from datetime import date, datetime

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from statespaces.models import (
    Amenity, Assignment, Building, Customer, Employee,
    Renovation, Reservation, Venue,
)


def dt(y, m, d, h=0, mi=0):
    return timezone.make_aware(datetime(y, m, d, h, mi))


class Command(BaseCommand):
    help = 'Load sample data for the State Spaces prototype.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='Delete existing data first, then reload.')

    def handle(self, *args, **options):
        if options['reset']:
            self.clear()
        elif Building.objects.exists():
            self.stdout.write(self.style.WARNING(
                'Data already exists. Run with --reset to reload.'))
            return

        B = {}
        for key, name, street, district in [
            ('revana', 'Revana Peak', '81st Street', '3rd District'),
            ('mavia', 'Mavia Center', 'Maker Street', '4th District'),
        ]:
            B[key] = Building.objects.create(
                building_name=name, street=street, district=district,
                city='Metro City')

        V = {}
        for key, name, vtype, bkey, floor, area, cap in [
            ('agila', 'Agila Room', 'Meeting room', 'revana', '6F', 30, 22),
            ('lumina', 'Lumina Workstation', 'Computer workstations', 'revana', '5F', 156, 50),
            ('pantry', 'White Table Pantry', 'Pantry', 'revana', '5F', 82, 59),
            ('maestro', 'Maestro Cuisina', 'Banquet hall', 'revana', 'GF', 69, 48),
            ('lancasteria', 'Lancasteria Study Halls', 'Study area', 'mavia', '2F', 67, 2),
        ]:
            V[key] = Venue.objects.create(
                venue_name=name, venue_type=vtype, building=B[bkey],
                floor=floor, floor_area=area, capacity=cap)

        for vkey, atype, desc, qty in [
            ('agila', 'LCD TV', '45" widescreen Samsung TV LCD screen', 1),
            ('agila', 'Table', '8ft x 3ft wooden table with glass top', 1),
            ('agila', 'Chair', 'Micaiah C33 office chair', 22),
            ('lumina', 'PC workstation', '', 50),
            ('pantry', 'Microwave oven', '', 2),
            ('pantry', 'Coffee press', '', 1),
            ('pantry', 'Sink', '', 2),
            ('pantry', 'Plate', '', 50),
            ('pantry', 'Utensil set', '', 80),
            ('pantry', 'Long table', '', 6),
            ('pantry', 'Round table', '', 4),
            ('pantry', 'Chair', '', 65),
        ]:
            Amenity.objects.create(
                venue=V[vkey], amenity_type=atype,
                amenity_description=desc, quantity=qty)

        luke = Employee.objects.create(first_name='Luke', last_name='Mendoza', building=B['revana'])
        giulio = Employee.objects.create(first_name='Giulio', last_name='Zamora', building=B['revana'])
        rebecca = Employee.objects.create(first_name='Rebecca', last_name='Miller', building=B['mavia'])

        today = date.today()
        for emp, vkey in [
            (luke, 'agila'),
            (luke, 'lumina'),
            (luke, 'pantry'),
            (giulio, 'maestro'),
            (rebecca, 'lancasteria'),
        ]:
            Assignment.objects.create(
                employee=emp, venue=V[vkey], date_of_assignment=today)

        Renovation.objects.create(
            venue=V['agila'], start_date=today, end_date=None,
            renovation_description='')

        C = {}
        for last, first, mi, birth in [
            ('Reyes', 'Colleen', 'L', date(2002, 7, 17)),
            ('Linchangco', 'Ricki Rose', 'B', date(2005, 1, 30)),
            ('Lovenia', 'Frederick Fil', 'A', date(2005, 2, 27)),
            ('Martin', 'Nathan Gabryll', 'C', date(2005, 3, 24)),
            ('Torres', 'Sofia Dion', 'Y', date(2005, 4, 20)),
            ('Watanabe', 'Yuuki Watanabe', 'S', date(2005, 5, 17)),
        ]:
            c = Customer.objects.create(
                last_name=last, first_name=first,
                middle_initial=mi, birth_date=birth)
            c.user = User.objects.create_user(
                username=str(c.customer_id), password='password123')
            c.save()
            C[last] = c

        for cust, vkey, n, start, end in [
            ('Reyes', 'lumina', 25, dt(2024, 8, 24, 9), dt(2024, 8, 25, 17)),
            ('Reyes', 'pantry', 25, dt(2024, 8, 24, 11), dt(2024, 8, 25, 19)),
            ('Reyes', 'maestro', 48, dt(2024, 8, 25, 19, 30), dt(2024, 8, 25, 23)),
            ('Reyes', 'lancasteria', 2, dt(2024, 9, 1, 10), dt(2024, 9, 1, 17)),
            ('Linchangco', 'maestro', 25, dt(2024, 8, 24, 9), dt(2024, 8, 25, 17)),
            ('Lovenia', 'lumina', 48, dt(2024, 8, 25, 19, 30), dt(2024, 8, 25, 23)),
            ('Martin', 'pantry', 2, dt(2024, 9, 1, 10), dt(2024, 9, 1, 17)),
            ('Torres', 'lancasteria', 2, dt(2024, 8, 24, 11), dt(2024, 8, 25, 19)),
            ('Watanabe', 'lumina', 25, dt(2024, 9, 1, 10), dt(2024, 9, 1, 17)),
        ]:
            r = Reservation(
                customer=C[cust], venue=V[vkey], participant_count=n,
                start_date_time=start, end_date_time=end)
            r.full_clean()      
            r.save()

        self.stdout.write(self.style.SUCCESS('Sample data loaded.'))
        for c in C.values():
            self.stdout.write(
                f"{c.first_name} {c.last_name}: log in with Customer ID "
                f"{c.customer_id}, password 'password123'.")

    def clear(self):
        Reservation.objects.all().delete()
        Assignment.objects.all().delete()
        Amenity.objects.all().delete()
        Renovation.objects.all().delete()
        Venue.objects.all().delete()
        Employee.objects.all().delete()
        Building.objects.all().delete()
        User.objects.filter(customer__isnull=False).delete()   