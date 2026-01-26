from django.urls import path
from .views import (
    index, login_view, register,
    borrower_cart, borrower_tools, profile,
    admin_dashboard, admin_profile, borrow_requests, borrowed_tools,
    logout_view, tool_management, admin_register,reset_password, reset_password_invalid
)

from .views import owner_register

urlpatterns = [
    #path('', index, name='index'),
    #path('', owner_register, name='superuser-registration-html'),
    path('', owner_register, name='owner-register'),
    path('index.html', index, name='index-html'),
    path('login.html', login_view, name='login-html'),
    path('register.html', register, name='register-html'),

    path('borrower_cart.html', borrower_cart, name='borrower-cart'),
    path('borrower_tools.html', borrower_tools, name='borrower-tools'),
    path('profile.html', profile, name='profile-html'),

    path('logout.html', logout_view, name='logout-html'),

    # Admin / Owner pages
    path('admin_dashboard.html', admin_dashboard, name='admin-dashboard'),
    path('admin_profile.html', admin_profile, name='admin-profile-html'),
    path('borrow_requests.html', borrow_requests, name='borrow-requests-html'),
    path('borrowed_tools.html', borrowed_tools, name='borrowed-tools-html'),
    path('tool_management.html', tool_management, name='tool-management-html'),
    
    path('reset-password.html', reset_password, name='reset-password-html'),
    path('reset_password_invalid.html', reset_password_invalid, name='reset-password-invalid-html'),



    # ✅ OWNER ONLY – Admin registration
    path('admin_register.html', admin_register, name='admin-register-html'),

    
]
