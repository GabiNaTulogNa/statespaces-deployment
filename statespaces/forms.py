from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone

from .models import Building, Customer, Renovation, Reservation, Venue

class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=255)
    middle_initial = forms.CharField(max_length=1)
    last_name = forms.CharField(max_length=255)
    birth_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

    field_order = ['first_name', 'middle_initial', 'last_name', 'birth_date', 'password1', 'password2']

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ()

    def save(self):
        customer = Customer.objects.create(
            first_name=self.cleaned_data['first_name'],
            middle_initial=self.cleaned_data['middle_initial'],
            last_name=self.cleaned_data['last_name'],
            birth_date=self.cleaned_data['birth_date'],
        )
        customer.user = User.objects.create_user(
            username=str(customer.customer_id),
            password=self.cleaned_data['password1'],
        )
        customer.save()
        return customer

class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Customer ID')


DATETIME_FORMAT = '%Y-%m-%dT%H:%M'


def available_venues(start, end, building=None):
    """Venues with no overlapping reservation and no renovation in [start, end].

    Uses the same rules as Reservation.clean(), so anything returned here
    will pass that validation.
    """
    first_day = timezone.localtime(start).date()
    last_day = timezone.localtime(end).date()

    booked = Reservation.objects.filter(
        start_date_time__lt=end, end_date_time__gt=start,
    ).values('venue_id')
    renovating = Renovation.objects.filter(
        start_date__lte=last_day,
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=first_day),
    ).values('venue_id')

    venues = Venue.objects.exclude(venue_id__in=booked).exclude(venue_id__in=renovating)
    if building is not None:
        venues = venues.filter(building=building)
    return venues.select_related('building').order_by('venue_name')


class VenueSearchForm(forms.Form):
    """Step 1: building (optional) + time slot."""
    building = forms.ModelChoiceField(
        queryset=Building.objects.order_by('building_name'),
        required=False, empty_label='Any building')
    start_date_time = forms.DateTimeField(
        label='From',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format=DATETIME_FORMAT))
    end_date_time = forms.DateTimeField(
        label='To',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format=DATETIME_FORMAT))

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_date_time')
        end = cleaned.get('end_date_time')
        if start and end and end <= start:
            self.add_error('end_date_time', 'The end time must be after the start time.')
        return cleaned

    def search(self):
        data = self.cleaned_data
        return available_venues(
            data['start_date_time'], data['end_date_time'], data.get('building'))


class HiddenDateTimeInput(forms.DateTimeInput):
    input_type = 'hidden'


class ReservationForm(forms.ModelForm):
    """Step 2: pick one of the available venues. The time slot is carried over."""
    participant_count = forms.IntegerField(min_value=1, label='Number of participants')

    class Meta:
        model = Reservation
        fields = ['venue', 'participant_count', 'start_date_time', 'end_date_time']
        widgets = {
            'start_date_time': HiddenDateTimeInput(format=DATETIME_FORMAT),
            'end_date_time': HiddenDateTimeInput(format=DATETIME_FORMAT),
        }

    def __init__(self, *args, venues=None, **kwargs):
        super().__init__(*args, **kwargs)
        if venues is None:
            venues = Venue.objects.select_related('building').order_by('venue_name')
        self.fields['venue'].queryset = venues
        self.fields['venue'].empty_label = 'Choose a venue'
        self.fields['venue'].label_from_instance = lambda v: (
            f"{v.venue_name} ({v.venue_type}, capacity {v.capacity}) - {v.building.building_name}")
