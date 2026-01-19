from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ToolViewSet,
    CartItemViewSet,
    BorrowRequestViewSet,
    UserRegistrationView,
    AdminRegistrationView,
    RoleBasedLoginView,
    BorrowerProfileView,
    AdminProfileView,
    SessionLoginView,
    UserStatisticsView,
    TopBorrowedToolsStats,
    TopBorrowersStats,

    # ✅ NEW
    DailyVisitStats,
    UserListView,
    FeedbackViewSet,
    ForgotPasswordView, ResetPasswordSimpleView
)
from rest_framework.authtoken.views import obtain_auth_token

router = DefaultRouter()
router.register('tools', ToolViewSet, basename='tool')
router.register('cart', CartItemViewSet, basename='cartitem')
router.register('borrow_requests', BorrowRequestViewSet, basename='borrowrequest')

# ✅ Feedback API
router.register('feedback', FeedbackViewSet, basename='feedback')

urlpatterns = [
    # --- Auth ---
    path('auth/register/', UserRegistrationView.as_view(), name='user-register'),
    path('admin/register/', AdminRegistrationView.as_view(), name='admin-register'),
    path('auth/role-login/', RoleBasedLoginView.as_view(), name='role-login'),
    path('auth/token/', obtain_auth_token, name='api_token_auth'),
    path('auth/session-login/', SessionLoginView.as_view(), name='session-login'),

    # --- Profiles ---
    path('profile/borrower/', BorrowerProfileView.as_view(), name='borrower-profile'),
    path('profile/admin/', AdminProfileView.as_view(), name='admin-profile'),

    # --- Admin analytics ---
    path('admin/user-stats/', UserStatisticsView.as_view(), name='user-statistics'),
    path('admin/users/', UserListView.as_view(), name='user-list'),  # 👥 users table
    path('stats/top-tools/', TopBorrowedToolsStats.as_view()),
    path('stats/top-borrowers/', TopBorrowersStats.as_view()),
    path('stats/daily-visits/', DailyVisitStats.as_view()),  # 📈 line chart
    

   
    

     path('auth/forgot-password/', ForgotPasswordView.as_view()),
    path('reset-password/', ResetPasswordSimpleView.as_view(), name='reset-password'),
    # --- Router ---
    path('', include(router.urls)),
]
