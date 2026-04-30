"""
URL configuration for Marketplace project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from accounts.views import homefn,signupfn,signinfn,customer_dashboard,admin_dashboard,service_detail,add_service,public_profile,user_profile,vendor_dashboard,service_listfn,logoutfn,cancel_booking,edit_service,delete_service,book_service,create_payment,verify_payment,accept_booking,reject_booking
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('',homefn),
    path('signup/',signupfn),
    path('signin/',signinfn),
    path('logout/',logoutfn),
    path('customer_dashboard/',customer_dashboard),
    path('service/<int:id>/', service_detail),
    path('book_service/<int:service_id>/',book_service),
    path('vendor_dashboard/',vendor_dashboard),
    path('admin_dashboard/',admin_dashboard),
    path('add_service/',add_service),
    path('service_list/',service_listfn),
    path('profile/',user_profile),
    path('vendor/<int:user_id>/',public_profile, name='vendor_profile'),
    path('cancel_booking/<int:id>/',cancel_booking, name='cancel_booking'),
    path('edit_service/<int:id>/',edit_service),
    path('delete_service/<int:id>/',delete_service),
    path('payment/<int:booking_id>/', create_payment, name='payment'),
    path('verify_payment/', verify_payment, name='verify_payment'),
    path('accept_booking/<int:id>/', accept_booking),
    path('reject_booking/<int:id>/', reject_booking)



]+static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)
