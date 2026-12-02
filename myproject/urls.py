"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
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
from django.urls import include, path

from EntrepriseApp.api_views import EntrepriseViewSet
from EntrepriseApp.views import RegistrationView
from .views import homePage, homePageWithName
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from ExpeditionApp.api_views import ExpeditionViewSet
from OffreApp.api_views import OffreViewSet
from VehiculeApp.api_views import VehiculeViewSet

router = DefaultRouter()
router.register('entreprises', EntrepriseViewSet)
router.register('expeditions', ExpeditionViewSet)
router.register('offres', OffreViewSet)
router.register('vehicules', VehiculeViewSet)
urlpatterns = [
    path("", homePage),
    # path('api/expeditions/', ExpeditionList.as_view()),
    # path('api/expeditions/<int:pk>/', ExpeditionDetail.as_view()),
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
    path('api/auth/token/', obtain_auth_token),
    path('api/auth/jwt/', TokenObtainPairView.as_view()),
    path('api/auth/jwt/refresh/', TokenRefreshView.as_view()),
    path("users/register/", RegistrationView.as_view(), name="register"),
    path("users/", include("django.contrib.auth.urls")),
    path("home/<str:name>", homePageWithName),
    path("admin/", admin.site.urls),
    path("entreprises/", include("EntrepriseApp.urls")),
    path("expeditions/", include("ExpeditionApp.urls")),
    path("offres/", include("OffreApp.urls")),
    path("vehicules/", include("VehiculeApp.urls")),
]
