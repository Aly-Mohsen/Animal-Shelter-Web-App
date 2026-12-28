
from rest_framework import generics
from rest_framework.permissions import AllowAny

from shelter.models import Animal
from .serializers import AnimalSerializer


class AnimalListAPIView(generics.ListAPIView):
    serializer_class = AnimalSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = (
            Animal.objects
            .filter(status="available")
            .select_related("animal_type", "breed")
            .prefetch_related("photos")
        )

        animal_type_id = self.request.query_params.get("animal_type")

        if animal_type_id:
            if not animal_type_id.isdigit():
                return queryset.none()

            queryset = queryset.filter(
                animal_type_id=animal_type_id
            )

        return queryset


class AnimalDetailAPIView(generics.RetrieveAPIView):
    serializer_class = AnimalSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return (
            Animal.objects
            .filter(status="available")
            .select_related("animal_type", "breed")
            .prefetch_related("photos")
        )
