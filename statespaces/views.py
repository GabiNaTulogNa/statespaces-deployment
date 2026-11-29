from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import RegisterForm, ReservationForm, VenueSearchForm
from .models import Customer, Reservation


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            customer = form.save()
            messages.success(
                request,
                f'Registered Successfully. Your Customer ID is {customer.customer_id}. Use it to log in.',
            )
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def reserve_view(request):
    customer = get_object_or_404(Customer, user=request.user)
    form = None
    no_results = False

    if request.method == 'POST':
        search = VenueSearchForm(request.POST)
        if not search.is_valid():
            messages.error(request, 'Please search for a time slot again.')
            return redirect('reserve')
        form = ReservationForm(request.POST, venues=search.search())
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.customer = customer
            reservation.save()
            messages.success(request, 'Your reservation has been saved.')
            return redirect('reservation_confirmation', pk=reservation.pk)
    else:
        search = VenueSearchForm(request.GET or None)
        if search.is_bound and search.is_valid():
            venues = search.search()
            if venues.exists():
                form = ReservationForm(venues=venues, initial={
                    'start_date_time': search.cleaned_data['start_date_time'],
                    'end_date_time': search.cleaned_data['end_date_time'],
                })
            else:
                no_results = True

    building = search.cleaned_data.get('building') if search.is_valid() else None
    return render(request, 'statespaces/reserve.html', {
        'customer': customer,
        'search': search,
        'form': form,
        'no_results': no_results,
        'building': building,
        'slot': search.cleaned_data if search.is_valid() else None,
    })


@login_required
def reservation_confirmation(request, pk):
    customer = get_object_or_404(Customer, user=request.user)
    reservation = get_object_or_404(
        Reservation.objects.select_related('venue__building')
        .prefetch_related('venue__assignments__employee'),
        pk=pk, customer=customer)
    return render(request, 'statespaces/reservation_confirmation.html',
                  {'reservation': reservation})


@login_required
@require_POST
def reservation_delete(request, pk):
    customer = get_object_or_404(Customer, user=request.user)
    reservation = get_object_or_404(Reservation, pk=pk, customer=customer)
    reservation.delete()
    messages.success(request, 'Your reservation has been deleted.')
    return redirect('home')


@login_required
def reservation_summary(request):
    customer = get_object_or_404(Customer, user=request.user)
    reservations = (
        Reservation.objects.filter(customer=customer)
        .select_related('venue__building')
        .prefetch_related('venue__assignments__employee')
        .order_by('start_date_time'))
    return render(request, 'statespaces/reservation_summary.html',
                  {'customer': customer, 'reservations': reservations})
