from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Doctor, Mapping, Patient
from .serializers import (
    DoctorSerializer, LoginSerializer, MappingSerializer, PatientSerializer, RegisterSerializer,
)


def save_unique(serializer, **kwargs):
    try:
        with transaction.atomic():
            serializer.save(**kwargs)
    except IntegrityError as exc:
        if isinstance(serializer, MappingSerializer):
            raise ValidationError({"detail": "Duplicate assignment or invalid record."}) from exc
        raise ValidationError({"email": ["This email is already registered."]}) from exc


class RegisterView(generics.CreateAPIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def perform_create(self, serializer):
        save_unique(serializer)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class PatientViewSet(viewsets.ModelViewSet):
    lookup_value_converter = "int"
    serializer_class = PatientSerializer

    def get_queryset(self):
        return Patient.objects.filter(created_by=self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class DoctorAccess(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.created_by_id == request.user.pk


class DoctorViewSet(viewsets.ModelViewSet):
    lookup_value_converter = "int"
    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticated, DoctorAccess]

    def perform_create(self, serializer):
        save_unique(serializer, created_by=self.request.user)

    def perform_update(self, serializer):
        save_unique(serializer)


class MappingList(generics.ListCreateAPIView):
    serializer_class = MappingSerializer

    def get_queryset(self):
        return Mapping.objects.filter(patient__created_by=self.request.user)

    def perform_create(self, serializer):
        save_unique(serializer)


class MappingDetail(APIView):
    # The assignment uses the same path with a different ID for each method.
    def get(self, request, pk):
        patient = get_object_or_404(Patient, pk=pk, created_by=request.user)
        doctors = Doctor.objects.filter(mappings__patient=patient)
        return Response(DoctorSerializer(doctors, many=True).data)

    def delete(self, request, pk):
        mapping = get_object_or_404(Mapping, pk=pk, patient__created_by=request.user)
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
