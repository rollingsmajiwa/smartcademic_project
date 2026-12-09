from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password as run_password_validators
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import UserProfile


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Embeds the user's role in the JWT, using the same logic as the views."""

    @classmethod
    def get_token(cls, user):
        from .views import get_user_role

        token = super().get_token(user)
        token['role'] = get_user_role(user)
        token['username'] = user.username
        return token


class AdminUserManagementSerializer(serializers.ModelSerializer):
    """Used by admins to list, create, and update users with role & approval state."""

    role = serializers.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        source='profile.role',
        required=False,
    )
    is_admin_approved = serializers.BooleanField(
        source='profile.is_admin_approved',
        required=False,
    )
    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        style={'input_type': 'password'},
    )

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'is_active',
            'password',
            'role',
            'is_admin_approved',
        )
        read_only_fields = ('id',)

    def validate_email(self, value):
        cleaned = (value or '').strip().lower()
        if cleaned:
            qs = User.objects.filter(email__iexact=cleaned)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError('A user with this email already exists.')
        return cleaned

    def validate_password(self, value):
        if not value:
            return value
        try:
            run_password_validators(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def validate(self, attrs):
        profile_data = attrs.get('profile') or {}
        role = profile_data.get('role')
        request = self.context.get('request')

        if self.instance is None and not attrs.get('password'):
            raise serializers.ValidationError(
                {'password': 'Password is required when creating a user.'}
            )

        if role == 'admin' and not (request and request.user.is_superuser):
            raise serializers.ValidationError(
                {'role': 'Only superusers can assign the admin role.'}
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        from .views import attach_role_profiles

        profile_data = validated_data.pop('profile', {})
        role = profile_data.get('role', 'student')
        approved = profile_data.get('is_admin_approved', True)

        try:
            user = User.objects.create_user(
                username=validated_data['username'],
                email=validated_data.get('email', ''),
                first_name=validated_data.get('first_name', ''),
                last_name=validated_data.get('last_name', ''),
                password=validated_data['password'],
            )
            attach_role_profiles(user, role, is_admin_approved=approved)
            user._state.fields_cache.pop('profile', None)
            user.refresh_from_db()
            return user
        except IntegrityError as exc:
            raise serializers.ValidationError({'detail': str(exc)}) from exc

    @transaction.atomic
    def update(self, instance, validated_data):
        from .views import attach_role_profiles, get_user_role

        profile_data = validated_data.pop('profile', {})
        password = validated_data.pop('password', None)

        for attr, val in validated_data.items():
            setattr(instance, attr, val)

        if password:
            instance.set_password(password)

        try:
            instance.save()
        except IntegrityError as exc:
            raise serializers.ValidationError({'detail': str(exc)}) from exc

        existing_profile = UserProfile.objects.filter(user=instance).first()
        resolved_role = (
            profile_data.get('role')
            or (existing_profile.role if existing_profile else None)
            or get_user_role(instance)
            or 'student'
        )
        approved = profile_data.get(
            'is_admin_approved',
            existing_profile.is_admin_approved if existing_profile is not None else True,
        )

        try:
            attach_role_profiles(instance, resolved_role, is_admin_approved=approved)
        except IntegrityError as exc:
            raise serializers.ValidationError({'detail': str(exc)}) from exc

        instance._state.fields_cache.pop('profile', None)
        instance.refresh_from_db()
        return instance