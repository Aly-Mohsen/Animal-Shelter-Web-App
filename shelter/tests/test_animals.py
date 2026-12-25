
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_animal_list_shows_only_available_animals(client, animals):
    response = client.get(reverse("shelter:animal_list"))

    assert response.status_code == 200

    listed_animals = list(response.context["animals"])
    assert {animal.name for animal in listed_animals} == {"Buddy", "Mittens"}


@pytest.mark.django_db
def test_animal_list_filters_by_animal_type(client, animals, animal_types):
    dog_type, _ = animal_types

    response = client.get(
        reverse("shelter:animal_list"),
        {"animal_type": str(dog_type.pk)},
    )

    assert response.status_code == 200
    assert [animal.name for animal in response.context["animals"]] == ["Buddy"]
    assert response.context["selected_animal_type"] == dog_type.pk


@pytest.mark.django_db
def test_animal_list_handles_non_numeric_type_filter(client, animals):
    response = client.get(
        reverse("shelter:animal_list"),
        {"animal_type": "abc"},
    )

    assert response.status_code == 200


@pytest.mark.django_db
def test_animal_list_handles_unknown_type_id(client, animals):
    response = client.get(
        reverse("shelter:animal_list"),
        {"animal_type": "999999"},
    )

    assert response.status_code == 200
    assert list(response.context["animals"]) == []


@pytest.mark.django_db
def test_animal_list_handles_empty_type_filter(client, animals):
    response = client.get(
        reverse("shelter:animal_list"),
        {"animal_type": ""},
    )

    assert response.status_code == 200
    assert {animal.name for animal in response.context["animals"]} == {
        "Buddy",
        "Mittens",
    }


@pytest.mark.django_db
def test_animal_detail_displays_existing_animal(client, animals):
    animal = animals[0]

    response = client.get(
        reverse("shelter:animal_detail", kwargs={"pk": animal.pk})
    )

    assert response.status_code == 200
    assert response.context["animal"].pk == animal.pk


@pytest.mark.django_db
def test_animal_detail_returns_404_for_missing_animal(client):
    response = client.get(
        reverse("shelter:animal_detail", kwargs={"pk": 999999})
    )

    assert response.status_code == 404
