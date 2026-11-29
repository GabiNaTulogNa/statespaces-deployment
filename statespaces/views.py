from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RegisterForm, ReservationForm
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
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.customer = customer
            reservation.save()
            messages.success(request, 'Your reservation has been saved.')
            return redirect('reservation_confirmation', pk=reservation.pk)
    else:
        form = ReservationForm()
    return render(request, 'statespaces/reserve.html',
                  {'form': form, 'customer': customer})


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
def reservation_summary(request):
    customer = get_object_or_404(Customer, user=request.user)
    reservations = (
        Reservation.objects.filter(customer=customer)
        .select_related('venue__building')
        .prefetch_related('venue__assignments__employee')
        .order_by('start_date_time'))
    return render(request, 'statespaces/reservation_summary.html',
                  {'customer': customer, 'reservations': reservations})
