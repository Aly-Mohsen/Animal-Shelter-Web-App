import pytest

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APIClient

from shelter.models import AnimalPhoto, Breed


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_animal_api_list_returns_only_available_animals(api_client, animals):
    response = api_client.get(reverse("animal-list"))

    assert response.status_code == status.HTTP_200_OK

    returned_names = {animal["name"] for animal in response.data}

    assert returned_names == {"Buddy", "Mittens"}
    assert "Rex" not in returned_names


@pytest.mark.django_db
def test_animal_api_list_filters_by_animal_type(
    api_client, animals, animal_types
):
    dog_type, _ = animal_types

    response = api_client.get(
        reverse("animal-list"),
        {"animal_type": dog_type.pk},
    )

    assert response.status_code == status.HTTP_200_OK
    assert [animal["name"] for animal in response.data] == ["Buddy"]


@pytest.mark.parametrize(
    "animal_type",
    ["abc", "invalid", "!@#"],
)
@pytest.mark.django_db
def test_animal_api_list_returns_empty_for_non_numeric_type(
    api_client, animals, animal_type
):
    response = api_client.get(
        reverse("animal-list"),
        {"animal_type": animal_type},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data == []


@pytest.mark.django_db
def test_animal_api_list_returns_empty_for_unknown_type_id(
    api_client, animals
):
    response = api_client.get(
        reverse("animal-list"),
        {"animal_type": 999999},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data == []


@pytest.mark.django_db
def test_animal_api_detail_returns_correct_animal(api_client, animals):
    animal = animals[0]

    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": animal.pk})
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["id"] == animal.pk
    assert response.data["name"] == animal.name
    assert response.data["animal_type"]["name"] == "Dog"


@pytest.mark.django_db
def test_animal_api_detail_returns_404_for_missing_animal(api_client):
    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": 999999})
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_animal_api_detail_returns_404_for_unavailable_animal(
    api_client, animals
):
    pending_animal = animals[2]

    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": pending_animal.pk})
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_animal_api_is_public(api_client, animals):
    response = api_client.get(reverse("animal-list"))

    assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_animal_api_does_not_expose_internal_fields(api_client, animals):
    animal = animals[0]

    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": animal.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    assert "owner" not in response.data
    assert "posted_by" not in response.data
    assert "adoption_date" not in response.data


@pytest.mark.django_db
def test_animal_api_detail_serializes_breed(api_client, animals, animal_types):
    animal = animals[0]
    dog_type, _ = animal_types

    breed = Breed.objects.create(
        name="Golden Retriever",
        animal_type=dog_type,
    )
    animal.breed = breed
    animal.save(update_fields=["breed"])

    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": animal.pk})
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["breed"] == {
        "id": breed.pk,
        "name": "Golden Retriever",
    }


@pytest.mark.django_db
def test_animal_api_detail_serializes_photo(
    api_client, animals, settings, tmp_path
):
    settings.MEDIA_ROOT = tmp_path

    animal = animals[0]

    # A valid, minimal 1x1 PNG image.
    image_content = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        b"\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde"
        b"\x00\x00\x00\x0bIDAT\x08\xd7c\xf8"
        b"\xcf\xc0\x00\x00\x03\x01\x01\x00"
        b"\xc9\xfe\x92\xef\x00\x00\x00\x00IEND"
        b"\xaeB`\x82"
    )

    photo = AnimalPhoto.objects.create(
        animal=animal,
        photo=SimpleUploadedFile(
            "buddy.png",
            image_content,
            content_type="image/png",
        ),
    )

    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": animal.pk})
    )

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data["photos"]) == 1

    serialized_photo = response.data["photos"][0]

    assert serialized_photo["id"] == photo.pk
    assert serialized_photo["photo"].endswith(photo.photo.url)
    assert serialized_photo["uploaded_at"] is not None


@pytest.mark.django_db
def test_animal_api_detail_handles_empty_relationships(api_client, animals):
    animal = animals[0]

    response = api_client.get(
        reverse("animal-detail", kwargs={"pk": animal.pk})
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["breed"] is None
    assert response.data["photos"] == []


@pytest.mark.parametrize(
    "method",
    ["post", "put", "patch", "delete"],
)
@pytest.mark.django_db
def test_animal_api_list_rejects_write_methods(
    api_client, animals, method
):
    response = getattr(api_client, method)(
        reverse("animal-list"),
        {},
        format="json",
    )

    assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED


@pytest.mark.parametrize(
    "method",
    ["post", "put", "patch", "delete"],
)
@pytest.mark.django_db
def test_animal_api_detail_rejects_write_methods(
    api_client, animals, method
):
    animal = animals[0]

    response = getattr(api_client, method)(
        reverse("animal-detail", kwargs={"pk": animal.pk}),
        {},
        format="json",
    )

    assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED




@pytest.mark.django_db
def test_animal_api_list_uses_bounded_queries(api_client, animals):
    with CaptureQueriesContext(connection) as queries:
        response = api_client.get(reverse("animal-list"))

    assert response.status_code == status.HTTP_200_OK

    # One query for animals and one for their photos.
    assert len(queries) <= 2


@pytest.mark.django_db
def test_animal_api_detail_uses_bounded_queries(api_client, animals):
    animal = animals[0]

    with CaptureQueriesContext(connection) as queries:
        response = api_client.get(
            reverse("animal-detail", kwargs={"pk": animal.pk})
        )

    assert response.status_code == status.HTTP_200_OK

    # One query for the animal and joined foreign keys,
    # one query for its photos.
    assert len(queries) <= 2
