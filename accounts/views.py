from django.shortcuts import render, redirect
from django.http import HttpResponse
from .models import *
from django.shortcuts import render, get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from .forms import ServiceForm
from django.db.models import Q
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import razorpay
from django.conf import settings
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Sum
from django.db.models.functions import TruncMonth

# Create your views here


def homefn(request):
     p= Service.objects.all()
     return render(request, "home.html", {'pqr':p})
 


def signupfn(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        role = request.POST.get('role')

        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            role=role
        )

        login(request, user)

        if request.user.role != 'admin':
         return redirect('/admin_dashboard/')
        elif role == 'vendor':
            return redirect('/vendor_dashboard/')
        elif role == 'customer':
            return redirect('/customer_dashboard/')
        
    

    return render(request, 'Signup.html')

def signinfn(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(username=username, password=password)

        if user is not None:
            login(request, user)
            
            if request.user.role != 'admin':
              return redirect('/admin_dashboard/')
            elif user.role == 'vendor':
                return redirect('/vendor_dashboard/')
            else:
                return redirect('/customer_dashboard/')

        return render(request, 'signin.html', {'error': 'Invalid credentials'})

    return render(request, 'signin.html')


def logoutfn(request):
    logout(request)
    return redirect('/signin')



@login_required
def book_service(request, service_id):

    service = Service.objects.get(id=service_id)

    if request.method == "POST":

        booking = Booking.objects.create(
            customer=request.user,
            service=service,
            date=request.POST.get('date'),
            time=request.POST.get('time')
        )

        print("Booking Created:", booking.id)  

       

    
        
        Notification.objects.create(
            user=service.vendor,
            message=f"New booking for {service.title}"
        )

        
        channel_layer = get_channel_layer()

        async_to_sync(channel_layer.group_send)(
            f"user_{service.vendor.id}",   
            {
                "type": "send_notification",
                "message": f"New booking for {service.title}"
            }
        )

        
        return redirect('/payment', booking_id=booking.id)

    return render(request, 'book_service.html', {'service': service})



@login_required
def customer_dashboard(request):

    bookings = Booking.objects.filter(customer=request.user)

    return render(request, 'customer_dashboard.html', {
        'bookings': bookings,
        'total_bookings': bookings.count(),
        'active_bookings': bookings.filter(status='pending').count()
    })
    
@login_required
def cancel_booking(request, id):

    booking = get_object_or_404(Booking, id=id, customer=request.user)

    booking.status = 'cancelled'
    booking.save()

    return redirect('/customer_dashboard')




@login_required
def add_service(request):
    if request.user.role != 'vendor':
        return redirect('home')

    if request.method == "POST":
        Service.objects.create(
            vendor=request.user,
            title=request.POST.get('title'),
            category=request.POST.get('category'),
            description=request.POST.get('description'),
            price=request.POST.get('price'),
            location=request.POST.get('location'),
            img=request.FILES.get('img')   
        )
        return redirect('/vendor_dashboard')

    return render(request, 'add_service.html')

@login_required
def vendor_dashboard(request):

    services = Service.objects.filter(vendor=request.user)
    bookings = Booking.objects.filter(service__vendor=request.user)

    total_services = services.count()
    total_bookings = bookings.count()
    total_earnings = sum([b.service.price for b in bookings if b.status == 'completed'])

    return render(request, 'vendor_dashboard.html', {
        'services': services,
        'bookings': bookings,
        'total_services': total_services,
        'total_bookings': total_bookings,
        'total_earnings': total_earnings
    })

@login_required
def admin_dashboard(request):

    if request.user.role != 'admin':
        return redirect('/admin_dashboard')

    total_users = User.objects.count()
    total_services = Service.objects.count()

    total_revenue = Booking.objects.filter(is_paid=True).aggregate(
        total=Sum('service__price')
    )['total'] or 0

    total_bookings = Booking.objects.count()
    confirmed_bookings = Booking.objects.filter(status='confirmed').count()

    booking_rate = 0
    if total_bookings > 0:
        booking_rate = int((confirmed_bookings / total_bookings) * 100)

    
    pending = Booking.objects.filter(status='pending').count()
    confirmed = Booking.objects.filter(status='confirmed').count()
    cancelled = Booking.objects.filter(status='cancelled').count()

    context = {
        'total_users': total_users,
        'total_services': total_services,
        'total_revenue': total_revenue,
        'booking_rate': booking_rate,
        'pending': pending,
        'confirmed': confirmed,
        'cancelled': cancelled,
    }

    return render(request, 'admin_dashboard.html', context)

@login_required
def edit_service(request, id):
    service = get_object_or_404(Service, id=id, vendor=request.user)

    form = ServiceForm(request.POST or None, request.FILES or None, instance=service)

    if form.is_valid():
        form.save()
        return redirect('vendor_dashboard')

    return render(request, 'edit_service.html', {'form': form})



@login_required
def delete_service(request, id):
    service = get_object_or_404(Service, id=id, vendor=request.user)

    if request.method == "POST":
        service.delete()
        return redirect('/vendor_dashboard')

    return render(request, 'delete_service.html', {'service': service})




def service_listfn(request):
    services = Service.objects.filter(is_available=True)
    query = request.GET.get('q')
    location = request.GET.get('location')

    if query:
     services = services.filter(
        Q(title__icontains=query) |
        Q(category__icontains=query)
    )
    if query:
        services = services.filter(title__icontains=query)

    if location:
        services = services.filter(location__icontains=location)

    return render(request, 'list.html', {'services': services})

def service_detail(request, id):
    service = get_object_or_404(Service, id=id)

    return render(request, 'viewpage.html', {'service': service})

@login_required
def user_profile(request):

    profile, created = Profile.objects.get_or_create(user=request.user)

    if created:
     print("New profile created")


    if request.method == "POST":

        request.user.first_name = request.POST.get('first_name')
        request.user.last_name = request.POST.get('last_name')
        request.user.email = request.POST.get('email')
        request.user.save()

        profile.phone = request.POST.get('phone')
        profile.address = request.POST.get('address')
        profile.bio = request.POST.get('bio') or ""
        profile.experience = request.POST.get('experience')

        if request.FILES.get('profile_image'):
            profile.profile_image = request.FILES['profile_image']

        profile.save()

        return redirect('/profile')
    
    unread_notifications = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()

    return render(request, 'profile.html', {
        'profile': profile,
        'unread_notifications': unread_notifications
    })

    


User = get_user_model()

def public_profile(request, user_id):

    vendor = get_object_or_404(User, id=user_id, role='vendor')
    profile, _ = Profile.objects.get_or_create(user=vendor)

    services = Service.objects.filter(vendor=vendor, is_available=True)

    return render(request, 'public_profile.html', {
        'vendor': vendor,
        'profile': profile,
        'services': services
    })



def create_payment(request, booking_id):

    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)

    client = razorpay.Client(auth=(
        settings.RAZORPAY_KEY_ID,
        settings.RAZORPAY_KEY_SECRET
    ))

    amount = int(booking.service.price * 100)  

    payment = client.order.create({
        "amount": amount,
        "currency": "INR",
        "payment_capture": 1
    })

    
    booking.order_id = payment['id']
    booking.save()
    print(settings.RAZORPAY_KEY_ID)
    print(settings.RAZORPAY_KEY_SECRET)

    return render(request, "payment.html", {
        "booking": booking,
        "payment": payment,
        "razorpay_key": settings.RAZORPAY_KEY_ID
    })



@csrf_exempt
def verify_payment(request):

    if request.method == "POST":
        data = json.loads(request.body)

        client = razorpay.Client(auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        ))

        try:
            client.utility.verify_payment_signature({
                'razorpay_order_id': data['razorpay_order_id'],
                'razorpay_payment_id': data['razorpay_payment_id'],
                'razorpay_signature': data['razorpay_signature']
            })

            booking = Booking.objects.get(order_id=data['razorpay_order_id'])
            booking.payment_id = data['razorpay_payment_id']
            booking.is_paid = True
            booking.status = "confirmed"
            booking.save()

            return JsonResponse({'status': 'success'})

        except Exception as e:
            print("Error:", e)
            return JsonResponse({'status': 'failed'})
        

@login_required
def accept_booking(request, id):
    booking = get_object_or_404(Booking, id=id, service__vendor=request.user)

    booking.status = "accepted"
    booking.save()

    return redirect('/vendor_dashboard')


@login_required
def reject_booking(request, id):
    booking = get_object_or_404(Booking, id=id, service__vendor=request.user)

    booking.status = "cancelled"
    booking.save()

    return redirect('/vendor_dashboard')







