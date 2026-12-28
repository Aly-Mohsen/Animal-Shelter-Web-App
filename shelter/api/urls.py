
from django.urls import path

from .views import AnimalListAPIView, AnimalDetailAPIView


urlpatterns = [
    path("animals/", AnimalListAPIView.as_view(), name="animal-list"),
    path("animals/<int:pk>/", AnimalDetailAPIView.as_view(), name="animal-detail"),
]
