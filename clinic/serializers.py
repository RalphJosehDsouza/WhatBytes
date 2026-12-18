from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Doctor, Mapping, Patient, User


class LowerEmail(serializers.EmailField):
    def to_internal_value(self, data):
        return super().to_internal_value(data).lower()


class RegisterSerializer(serializers.ModelSerializer):
    email = LowerEmail(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    class Meta:
        model = User
        fields = ["id", "name", "email", "password"]

    def validate(self, attrs):
        user = User(email=attrs["email"], name=attrs["name"])
        try:
            validate_password(attrs["password"], user)
        except serializers.DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        attrs["email"] = attrs["email"].strip().lower()
        return super().validate(attrs)


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = ["id", "name", "date_of_birth"]

    def validate_date_of_birth(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Date of birth cannot be in the future.")
        return value


class DoctorSerializer(serializers.ModelSerializer):
    email = LowerEmail(max_length=254)

    class Meta:
        model = Doctor
        fields = ["id", "name", "specialization", "email"]


class MappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Mapping
        fields = ["id", "patient", "doctor"]
        validators = []  # The database enforces uniqueness even on concurrent writes.

    def get_fields(self):
        fields = super().get_fields()
        fields["patient"].queryset = Patient.objects.filter(created_by=self.context["request"].user)
        return fields
