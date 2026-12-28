
from rest_framework import serializers

from shelter.models import Animal, AnimalPhoto, AnimalType, Breed


class AnimalTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnimalType
        fields = ("id", "name")
        read_only_fields = fields


class BreedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Breed
        fields = ("id", "name")
        read_only_fields = fields


class AnimalPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnimalPhoto
        fields = ("id", "photo", "uploaded_at")
        read_only_fields = fields


class AnimalSerializer(serializers.ModelSerializer):
    animal_type = AnimalTypeSerializer(read_only=True)
    breed = BreedSerializer(read_only=True)
    photos = AnimalPhotoSerializer(many=True, read_only=True)

    class Meta:
        model = Animal
        fields = (
            "id",
            "name",
            "animal_type",
            "breed",
            "gender",
            "age",
            "weight",
            "description",
            "status",
            "photos",
        )
        read_only_fields = fields
