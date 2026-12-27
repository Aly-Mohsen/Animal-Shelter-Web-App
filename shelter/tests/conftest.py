import pytest

from shelter.models import Animal, AnimalType, AdoptionApplication


@pytest.fixture
def animal_types(db):
    dog_type = AnimalType.objects.create(name="Dog")
    cat_type = AnimalType.objects.create(name="Cat")
    return dog_type, cat_type


@pytest.fixture
def animals(db, animal_types, django_user_model):
    dog_type, cat_type = animal_types

    poster = django_user_model.objects.create_user(
        username="test_poster",
        password="test-password",
    )

    available_dog = Animal.objects.create(
        name="Buddy",
        posted_by=poster,
        animal_type=dog_type,
        age=3,
        weight="12.50",
        status="available",
    )
    available_cat = Animal.objects.create(
        name="Mittens",
        posted_by=poster,
        animal_type=cat_type,
        age=2,
        weight="4.20",
        status="available",
    )
    pending_dog = Animal.objects.create(
        name="Rex",
        posted_by=poster,
        animal_type=dog_type,
        age=5,
        weight="20.00",
        status="pending",
    )

    return available_dog, available_cat, pending_dog


@pytest.fixture
def valid_signup_data():
    return {
        "account_type": "individual",
        "username": "test_adopter",
        "email": "adopter@example.com",
        "full_name": "Test Adopter",
        "phone": "1001234567",
        "governorate": "alexandria",
        "address": "Alexandria, Egypt",
        "password1": "SafeTestPassword!739",
        "password2": "SafeTestPassword!739",
    }


@pytest.fixture
def valid_adoption_data():
    return {
        "living_situation": "I live in a spacious apartment.",
        "has_other_pets": "False",
        "other_pets_description": "",
        "has_children": "False",
        "children_ages": "",
    }


@pytest.fixture
def adoption_applications(animals, django_user_model):
    available_dog, _, _ = animals

    applicants = [
        django_user_model.objects.create_user(
            username=f"applicant_{i}",
            password="test-password",
        )
        for i in range(3)
    ]

    applications = [
        AdoptionApplication.objects.create(
            animal=available_dog,
            applicant=applicant,
            living_situation="I live in a suitable home.",
        )
        for applicant in applicants
    ]

    return available_dog, applications
