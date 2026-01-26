from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import render, redirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    urlsafe_base64_encode,
    urlsafe_base64_decode,
)
from django.views import View
from django.views.decorators.csrf import csrf_exempt, csrf_protect

from rest_framework import generics, permissions, serializers, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Tool,
    CartItem,
    BorrowRequest,
    VisitLog,
    Feedback,
    UserProfile,
)
from .serializers import (
    ToolSerializer,
    CartItemSerializer,
    BorrowRequestSerializer,
    AdminRegistrationSerializer,
    UserRegistrationSerializer,
    RoleBasedLoginSerializer,
    UserProfileSerializer,
    VisitLogSerializer,
    FeedbackSerializer,
    DailyVisitSerializer,
)
from django.contrib.auth.hashers import make_password








#supeeruser only decorator

from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.db import transaction

def owner_register(request):
    """
    First-owner registration view.
    - Only allows registration if no owner exists.
    - Redirects to login after registration.
    """
    # Check if an owner already exists
    owner_exists = User.objects.filter(profile__role='owner').exists()
    if owner_exists:
        # Hide this page if owner exists
        return redirect('login-html')

    errors = {}
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')

        # Validation
        if not username or not email or not password or not password2:
            errors['form'] = 'All fields are required.'
        elif password != password2:
            errors['password'] = 'Passwords do not match.'
        elif len(password) < 8:
            errors['password'] = 'Password must be at least 8 characters long.'

        if errors:
            return render(request, 'superuser_registration.html', {'errors': errors})

        # Create user safely
        with transaction.atomic():
            user = User.objects.create_user(username=username, email=email, password=password)
            user.profile.role = 'owner'
            user.profile.save()

        return redirect('login-html')

    # GET request renders the form
    return render(request, 'superuser_registration.html')


# --------------------------------------------------
# Role-based decorator (HTML views)
# --------------------------------------------------
def role_required(allowed_roles=[]):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login-html')
            if request.user.profile.role not in allowed_roles:
                return redirect('login-html')
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

# --------------------------------------------------
# Frontend page views
# --------------------------------------------------
@role_required(['owner', 'admin'])
def tool_management(request):
    return render(request, 'tool_management.html')

@role_required(['borrower'])
def index(request):
    # Log visit
    ip = request.META.get('REMOTE_ADDR')
    user = request.user if request.user.is_authenticated else None
    VisitLog.objects.create(user=user, ip_address=ip)
    
    return render(request, 'index.html')

def login_view(request):
    return render(request, 'login.html')

def register(request):
    return render(request, 'register.html')

@role_required(['borrower'])
def borrower_cart(request):
    return render(request, 'borrower_cart.html')

@role_required(['borrower'])
def borrower_tools(request):
    return render(request, 'borrower_tools.html')

@role_required(['borrower'])
def profile(request):
    return render(request, 'profile.html')

@role_required(['owner', 'admin'])
def admin_dashboard(request):
    return render(request, 'admin_dashboard.html')

@role_required(['owner', 'admin'])
def admin_profile(request):
    return render(request, 'admin_profile.html')

@role_required(['owner', 'admin'])
def borrow_requests(request):
    return render(request, 'borrow_requests.html')

@role_required(['owner', 'admin'])
def borrowed_tools(request):
    return render(request, 'borrowed_tools.html')

@role_required(['owner'])
def admin_register(request):
    if request.method == 'POST':
        serializer = AdminRegistrationSerializer(data=request.POST)
        if serializer.is_valid():
            serializer.save()
            return redirect('admin-dashboard')
        return render(request, 'admin_register.html', {'errors': serializer.errors})
    return render(request, 'admin_register.html')

def logout_view(request):
    return render(request, 'logout.html')

def reset_password(request):
    return render(request, 'reset-password.html')


def reset_password_invalid(request):
    return render(request, 'reset_password_invalid.html')



# --------------------------------------------------
# Registration & Login APIs
# --------------------------------------------------
class UserRegistrationView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        if not User.objects.filter(profile__role='owner').exists():
            serializer.save(role='owner')
        else:
            serializer.save(role='borrower')

class AdminRegistrationView(generics.CreateAPIView):
    serializer_class = AdminRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.request.user.profile.role == 'owner':
            return [permissions.IsAuthenticated()]
        raise PermissionDenied("Only owners can register admins.")

class IsOwnerOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.profile.role in ['owner', 'admin']

class IsOwnerAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.profile.role in ['owner', 'admin']

# --------------------------------------------------
# Profiles
# --------------------------------------------------
class BorrowerProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        borrow_requests = user.borrow_requests.all()
        return Response({
            'user_info': {
                'username': user.username,
                'email': user.email,
                'role': user.profile.role,
            },
            'borrow_history': BorrowRequestSerializer(borrow_requests, many=True).data
        })

@method_decorator(csrf_exempt, name='dispatch')
class RoleBasedLoginView(APIView):
    permission_classes = []

    def post(self, request):
        serializer = RoleBasedLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'role': user.profile.role,
                'username': user.username,
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@method_decorator(csrf_protect, name='dispatch')
class SessionLoginView(APIView):
    permission_classes = []

    def post(self, request):
        user = authenticate(
            request,
            username=request.data.get('username'),
            password=request.data.get('password')
        )
        if not user:
            return Response({'detail': 'Invalid credentials'}, status=401)

        if user.profile.role != request.data.get('role'):
            return Response({'detail': 'Role mismatch'}, status=403)

        login(request, user)
        return Response({'detail': 'Login successful', 'role': user.profile.role})

# --------------------------------------------------
# Tool & Cart APIs
# --------------------------------------------------
class ToolViewSet(viewsets.ModelViewSet):
    queryset = Tool.objects.all()
    serializer_class = ToolSerializer
    permission_classes = [IsAuthenticated, IsOwnerAdminOrReadOnly]

class IsOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.user == request.user

class CartItemViewSet(viewsets.ModelViewSet):
    serializer_class = CartItemSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        return CartItem.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

# --------------------------------------------------
# Borrow Request API (FIXED)
# --------------------------------------------------
class BorrowRequestViewSet(viewsets.ModelViewSet):
    serializer_class = BorrowRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = BorrowRequest.objects.all()
        if self.request.user.profile.role not in ['owner', 'admin']:
            qs = qs.filter(user=self.request.user)

        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        cart_items = user.cart_items.select_related('tool')

        if not cart_items.exists():
            raise serializers.ValidationError("Cart is empty.")

        # 🔒 Reserve stock logically (pending + approved)
        for item in cart_items:
            tool = item.tool
            reserved_qty = (
                BorrowRequest.objects
                .filter(items__tool=tool, status__in=['pending', 'approved'])
                .aggregate(total=Sum('items__quantity'))['total'] or 0
            )

            effective_available = tool.total_quantity - reserved_qty

            if item.quantity > effective_available:
                raise serializers.ValidationError(
                    f"Tool '{tool.name}' is unvaliable because someone has requested it first."
                )

        borrow_request = serializer.save(user=user)

        for item in cart_items:
            borrow_request.items.create(tool=item.tool, quantity=item.quantity)

        cart_items.delete()

    @action(detail=True, methods=['post'], permission_classes=[IsOwnerOrAdmin])
    def approve(self, request, pk=None):
        with transaction.atomic():
            borrow_request = BorrowRequest.objects.select_for_update().get(pk=pk)

            if borrow_request.status != 'pending':
                return Response({'detail': 'Only pending requests allowed.'}, status=400)

            for item in borrow_request.items.select_related('tool'):
                tool = Tool.objects.select_for_update().get(pk=item.tool.pk)

                reserved_qty = (
                    BorrowRequest.objects
                    .filter(items__tool=tool, status__in=['pending', 'approved'])
                    .exclude(pk=borrow_request.pk)
                    .aggregate(total=Sum('items__quantity'))['total'] or 0
                )

                if item.quantity > (tool.total_quantity - reserved_qty):
                    return Response(
                        {'detail': f'Not enough stock for {tool.name}'},
                        status=400
                    )

            borrow_request.status = 'approved'
            borrow_request.approved_at = timezone.now()
            borrow_request.save()

            for item in borrow_request.items.all():
                tool = item.tool
                tool.available_quantity -= item.quantity
                tool.save()

        return Response(self.get_serializer(borrow_request).data)

    @action(detail=True, methods=['post'], permission_classes=[IsOwnerOrAdmin])
    def mark_returned(self, request, pk=None):
        borrow_request = self.get_object()

        if borrow_request.status != 'approved':
            return Response({'detail': 'Only approved requests.'}, status=400)

        borrow_request.status = 'returned'
        borrow_request.returned_at = timezone.now()
        borrow_request.save()

        for item in borrow_request.items.all():
            tool = item.tool
            tool.available_quantity = min(
                tool.total_quantity,
                tool.available_quantity + item.quantity
            )
            tool.save()

        return Response(self.get_serializer(borrow_request).data)

# --------------------------------------------------
# Statistics
# --------------------------------------------------
class UserStatisticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        stats = User.objects.values('profile__role').annotate(count=Count('id'))
        data = {'total_users': User.objects.count(), 'borrowers': 0, 'admins': 0, 'owners': 0}
        for row in stats:
            data[row['profile__role'] + 's'] = row['count']
        return Response(data)

class TopBorrowedToolsStats(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = (
            BorrowRequest.objects
            .filter(status__in=['approved', 'returned'])
            .values('items__tool__name')
            .annotate(total=Sum('items__quantity'))
            .order_by('-total')[:10]
        )
        # Remap keys for frontend
        result = [{'tool': item['items__tool__name'], 'count': item['total']} for item in data]
        return Response(result)


class TopBorrowersStats(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = (
            BorrowRequest.objects
            .filter(status__in=['approved', 'returned'])
            .values('user__username')
            .annotate(total=Sum('items__quantity'))
            .order_by('-total')[:10]
        )
        result = [{'user': item['user__username'], 'count': item['total']} for item in data]
        return Response(result)



# --- Admin profile API ---
class AdminProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        profile_data = {
            'username': user.username,
            'email': user.email,
            'role': user.profile.role,
        }
        return Response(profile_data)

#visiter:
class DailyVisitStats(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Aggregate visits by day
        qs = (
            VisitLog.objects
            .annotate(date=TruncDate('visited_at'))
            .values('date')
            .annotate(count=Count('id'))
            .order_by('date')
        )

        # Serialize aggregated data
        serializer = DailyVisitSerializer(qs, many=True)
        return Response(serializer.data)


#user:
class UserListView(APIView):
    permission_classes = [IsOwnerOrAdmin]

    def get(self, request):
        users = UserProfile.objects.select_related('user')
        serializer = UserProfileSerializer(users, many=True)
        return Response(serializer.data)


#borrower feedbackapi
class FeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = FeedbackSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.profile.role in ['admin', 'owner']:
            return Feedback.objects.all().order_by('-created_at')
        return Feedback.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


#--------------------------------------------------
# --------------------------------------------------
# Forgot Password (verify username + email)
# --------------------------------------------------
class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        username = request.data.get("username")
        email = request.data.get("email")

        if not username or not email:
            return Response(
                {"detail": "Username and email are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if a user exists with that username AND email
        exists = User.objects.filter(username=username, email=email).exists()
        if exists:
            return Response(
                {"valid": True, "detail": "User verified. You can reset the password."},
                status=status.HTTP_200_OK
            )

        return Response(
            {"valid": False, "detail": "Username and email do not match."},
            status=status.HTTP_404_NOT_FOUND
        )


# --------------------------------------------------
# Reset Password (after verification)
# --------------------------------------------------
class ResetPasswordSimpleView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        username = request.data.get("username")
        new_password = request.data.get("new_password")

        if not username or not new_password:
            return Response(
                {"detail": "Username and new password are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(username=username)
            user.password = make_password(new_password)
            user.save()
            return Response(
                {"detail": "Password successfully reset."},
                status=status.HTTP_200_OK
            )
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."},
                status=status.HTTP_404_NOT_FOUND
            )
