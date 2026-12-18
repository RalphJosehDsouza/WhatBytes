from django.urls import path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from clinic import views
from . import documentation

router = SimpleRouter(use_regex_path=False)
router.register("api/patients", views.PatientViewSet, basename="patient")
router.register("api/doctors", views.DoctorViewSet, basename="doctor")

urlpatterns = [
    path("api/docs/", documentation.swagger),
    path("api/docs/<str:asset>", documentation.asset),
    path("api/schema/", documentation.schema),
    path("api/auth/register/", views.RegisterView.as_view(), name="register"),
    path("api/auth/login/", views.LoginView.as_view(), name="login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("api/mappings/", views.MappingList.as_view(), name="mappings"),
    path("api/mappings/<int:pk>/", views.MappingDetail.as_view(), name="mapping-detail"),
    *router.urls,
]
