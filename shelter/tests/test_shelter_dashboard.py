import pytest
from django.urls import reverse

from shelter.models import AdoptionApplication


@pytest.mark.django_db
def test_anonymous_user_cannot_access_shelter_dashboard(client):
    response = client.get(reverse("shelter:shelter_dashboard"))

    assert response.status_code == 302
    assert "/login/" in response.url


@pytest.mark.django_db
def test_user_sees_applications_for_own_listings_only(
    client, django_user_model, animals
):
    available_dog, available_cat, pending_dog = animals

    manager = available_dog.posted_by
    other_manager = django_user_model.objects.create_user(
        username="other_manager",
        password="testpass123",
    )

    applicant_one = django_user_model.objects.create_user(
        username="applicant_one",
        password="testpass123",
    )
    applicant_two = django_user_model.objects.create_user(
        username="applicant_two",
        password="testpass123",
    )

    # An application for the manager's listing.
    own_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant_one,
    )

    # An application for another manager's listing.
    available_cat.posted_by = other_manager
    available_cat.save(update_fields=["posted_by"])

    other_application = AdoptionApplication.objects.create(
        animal=available_cat,
        applicant=applicant_two,
    )

    client.force_login(manager)

    response = client.get(reverse("shelter:shelter_dashboard"))

    assert response.status_code == 200

    applications = response.context["applications"]

    assert own_application in applications
    assert other_application not in applications


@pytest.mark.django_db
def test_dashboard_shows_all_applications_for_managers_listings(
    client, django_user_model, animals
):
    available_dog, available_cat, pending_dog = animals

    manager = available_dog.posted_by

    applicant_one = django_user_model.objects.create_user(
        username="applicant_one",
        password="testpass123",
    )
    applicant_two = django_user_model.objects.create_user(
        username="applicant_two",
        password="testpass123",
    )

    first_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant_one,
    )
    second_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant_two,
    )

    client.force_login(manager)

    response = client.get(reverse("shelter:shelter_dashboard"))

    assert response.status_code == 200

    applications = response.context["applications"]

    assert first_application in applications
    assert second_application in applications
    assert applications.count() == 2


@pytest.mark.django_db
def test_dashboard_returns_empty_applications_when_manager_has_none(
    client, django_user_model
):
    manager = django_user_model.objects.create_user(
        username="manager",
        password="testpass123",
    )

    client.force_login(manager)

    response = client.get(reverse("shelter:shelter_dashboard"))

    assert response.status_code == 200
    assert response.context["applications"].count() == 0


@pytest.mark.django_db
def test_dashboard_displays_applicant_and_household_information(
    client, django_user_model, animals
):
    available_dog, available_cat, pending_dog = animals
    manager = available_dog.posted_by

    applicant = django_user_model.objects.create_user(
        username="adopter",
        password="testpass123",
        full_name="Test Adopter",
    )

    application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="House with a fenced garden",
        has_other_pets=True,
        other_pets_description="One friendly dog",
        has_children=True,
        children_ages="8 and 12",
    )

    client.force_login(manager)

    response = client.get(reverse("shelter:shelter_dashboard"))

    assert response.status_code == 200
    content = response.content.decode()

    assert "Test Adopter" in content
    assert "adopter" in content
    assert "House with a fenced garden" in content
    assert "One friendly dog" in content
    assert "8 and 12" in content
    assert application.get_status_display() in content


@pytest.mark.django_db
def test_dashboard_does_not_display_household_details_when_not_applicable(
    client, django_user_model, animals
):
    available_dog, available_cat, pending_dog = animals
    manager = available_dog.posted_by

    applicant = django_user_model.objects.create_user(
        username="adopter",
        password="testpass123",
    )

    AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="Apartment",
        has_other_pets=False,
        other_pets_description="",
        has_children=False,
        children_ages="",
    )

    client.force_login(manager)

    response = client.get(reverse("shelter:shelter_dashboard"))

    assert response.status_code == 200

    content = response.content.decode()

    assert "Apartment" in content
    assert "Other pets:" in content
    assert "Children:" in content
    assert "One friendly dog" not in content