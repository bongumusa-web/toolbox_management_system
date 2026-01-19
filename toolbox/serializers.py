from rest_framework import serializers
from .models import (
    UserProfile,
    Tool,
    CartItem,
    BorrowRequest,
    BorrowRequestItem,
    VisitLog,
    Feedback,
)
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
import re
from django.db.models import Count
from rest_framework import serializers
from .models import VisitLog


# =====================================================
# USER REGISTRATION
# =====================================================
class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2']

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters long.")
        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError("Password must contain at least one uppercase letter.")
        if not re.search(r'[a-z]', value):
            raise serializers.ValidationError("Password must contain at least one lowercase letter.")
        if not re.search(r'\d', value):
            raise serializers.ValidationError("Password must contain at least one number.")
        if not re.search(r'[@#$!%*?&]', value):
            raise serializers.ValidationError(
                "Password must contain at least one special character (@#$!%*?&)."
            )
        return value

    def validate(self, data):
        if data.get('password') != data.get('password2'):
            raise serializers.ValidationError("Passwords do not match.")
        return data

    def create(self, validated_data):
        validated_data.pop('password2', None)

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
        )

        # Default role
        user.profile.role = 'borrower'
        user.profile.save()
        return user


# =====================================================
# ADMIN REGISTRATION (OWNER ONLY)
# =====================================================
class AdminRegistrationSerializer(UserRegistrationSerializer):
    def create(self, validated_data):
        user = super().create(validated_data)
        user.profile.role = 'admin'
        user.profile.save()
        return user


# =====================================================
# ROLE BASED LOGIN
# =====================================================
class RoleBasedLoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)
    role = serializers.ChoiceField(
        choices=[('borrower', 'Borrower'), ('admin', 'Admin'), ('owner', 'Owner')]
    )

    def validate(self, data):
        user = authenticate(
            username=data.get('username'),
            password=data.get('password'),
        )

        if not user:
            raise serializers.ValidationError("Invalid username or password.")

        if user.profile.role != data.get('role'):
            raise serializers.ValidationError(
                f"User does not have role '{data.get('role')}'."
            )

        data['user'] = user
        return data


# =====================================================
# USER PROFILE (ADMIN VIEW)
# =====================================================
class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'email', 'role']


# =====================================================
# TOOL
# =====================================================
class ToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tool
        fields = ['id', 'name', 'description', 'total_quantity', 'available_quantity']


# =====================================================
# CART ITEM
# =====================================================
class CartItemSerializer(serializers.ModelSerializer):
    tool_name = serializers.ReadOnlyField(source="tool.name")
    borrower_name = serializers.ReadOnlyField(source="user.username")

    class Meta:
        model = CartItem
        fields = ["id", "borrower_name", "tool", "tool_name", "quantity"]
        read_only_fields = ["id", "borrower_name", "tool_name", "user"]

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


# =====================================================
# BORROW REQUEST ITEM
# =====================================================
class BorrowRequestItemSerializer(serializers.ModelSerializer):
    tool_name = serializers.ReadOnlyField(source='tool.name')

    class Meta:
        model = BorrowRequestItem
        fields = ['id', 'tool', 'tool_name', 'quantity']


# =====================================================
# BORROW REQUEST
# =====================================================
class BorrowRequestSerializer(serializers.ModelSerializer):
    borrower_name = serializers.CharField(source="user.username", read_only=True)
    items = BorrowRequestItemSerializer(many=True, read_only=True)

    class Meta:
        model = BorrowRequest
        fields = [
            "id",
            "borrower_name",
            "status",
            "requested_at",
            "approved_at",
            "returned_at",
            "notes",
            "items",
        ]
        read_only_fields = [
            "status",
            "requested_at",
            "approved_at",
            "returned_at",
            "items",
            "borrower_name",
        ]


# =====================================================
# VISIT LOG (LINE CHART)
# =====================================================
class VisitLogSerializer(serializers.ModelSerializer):
    date = serializers.DateField(source='visited_at', read_only=True)

    class Meta:
        model = VisitLog
        fields = ['id', 'date']
# Serializer for aggregated daily visits (for line chart)
class DailyVisitSerializer(serializers.Serializer):
    date = serializers.DateField()
    count = serializers.IntegerField()

# =====================================================
# FEEDBACK / RATING
# =====================================================
class FeedbackSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Feedback
        fields = ['id', 'username', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'username', 'created_at']
