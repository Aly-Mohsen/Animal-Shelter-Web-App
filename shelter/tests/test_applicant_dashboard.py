
import pytest
from django.urls import reverse

from shelter.models import AdoptionApplication


@pytest.mark.django_db
def test_anonymous_user_cannot_access_applicant_dashboard(client):
    response = client.get(reverse("shelter:applicant_dashboard"))

    assert response.status_code == 302
    assert "/login/" in response.url


@pytest.mark.django_db
def test_applicant_only_sees_their_own_applications(
    client,
    django_user_model,
    animals,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    another_applicant = django_user_model.objects.create_user(
        username="another_applicant",
        password="test-password",
    )

    own_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="I live in a spacious apartment.",
        has_other_pets=False,
        has_children=False,
    )

    other_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=another_applicant,
        living_situation="I live in a house with a garden.",
        has_other_pets=False,
        has_children=False,
    )

    client.force_login(applicant)

    response = client.get(reverse("shelter:applicant_dashboard"))

    assert response.status_code == 200

    displayed_applications = list(response.context["applications"])

    assert len(displayed_applications) == 1
    assert displayed_applications[0] == own_application
    assert other_application not in displayed_applications


@pytest.mark.django_db
def test_applicant_dashboard_displays_application_status(
    client,
    django_user_model,
    animals,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )

    AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="I live in a spacious apartment.",
        has_other_pets=False,
        has_children=False,
        status="pending",
    )

    client.force_login(applicant)

    response = client.get(reverse("shelter:applicant_dashboard"))

    assert response.status_code == 200
    assert "Pending Review" in response.content.decode()
    assert "Buddy" in response.content.decode()


@pytest.mark.django_db
def test_applicant_can_withdraw_own_pending_application(
    client,
    django_user_model,
    animals,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )

    application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="I live in an apartment.",
        has_other_pets=False,
        has_children=False,
    )

    client.force_login(applicant)

    response = client.post(
        reverse(
            "shelter:withdraw_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()

    assert response.status_code == 302
    assert response.url == reverse("shelter:applicant_dashboard")
    assert application.status == "withdrawn"


@pytest.mark.django_db
def test_applicant_cannot_withdraw_another_users_application(
    client,
    django_user_model,
    animals,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    owner = django_user_model.objects.create_user(
        username="owner",
        password="test-password",
    )

    application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=owner,
        living_situation="I live in a house.",
        has_other_pets=False,
        has_children=False,
    )

    client.force_login(applicant)

    response = client.post(
        reverse(
            "shelter:withdraw_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()

    assert response.status_code == 404
    assert application.status == "pending"


@pytest.mark.django_db
@pytest.mark.parametrize("status", ["approved", "rejected", "withdrawn"])
def test_applicant_cannot_withdraw_non_pending_application(
    client,
    django_user_model,
    animals,
    status,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )

    application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="I live in an apartment.",
        has_other_pets=False,
        has_children=False,
        status=status,
    )

    client.force_login(applicant)

    response = client.post(
        reverse(
            "shelter:withdraw_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()

    assert response.status_code == 302
    assert application.status == status


@pytest.mark.django_db
def test_withdrawal_endpoint_rejects_get_request(
    client,
    django_user_model,
    animals,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )

    application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="I live in an apartment.",
        has_other_pets=False,
        has_children=False,
    )

    client.force_login(applicant)

    response = client.get(
        reverse(
            "shelter:withdraw_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()

    assert response.status_code == 302
    assert application.status == "pending"


@pytest.mark.django_db
def test_anonymous_user_cannot_withdraw_application(
    client,
    django_user_model,
    animals,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )

    application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="I live in an apartment.",
        has_other_pets=False,
        has_children=False,
    )

    response = client.post(
        reverse(
            "shelter:withdraw_adoption_application",
            kwargs={"pk": application.pk},
        )
    )

    application.refresh_from_db()

    assert response.status_code == 302
    assert "/login/" in response.url
    assert application.status == "pending"


@pytest.mark.django_db
def test_withdraw_button_only_appears_for_pending_applications(
    client,
    django_user_model,
    animals,
):
    available_dog, available_cat, pending_dog = animals

    applicant = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )

    statuses = [
        (available_dog, "pending", True),
        (available_cat, "approved", False),
        (pending_dog, "rejected", False),
    ]

    for animal, status, _ in statuses:
        AdoptionApplication.objects.create(
            animal=animal,
            applicant=applicant,
            living_situation="I live in an apartment.",
            has_other_pets=False,
            has_children=False,
            status=status,
        )

    client.force_login(applicant)

    response = client.get(reverse("shelter:applicant_dashboard"))

    assert response.status_code == 200

    content = response.content.decode()

    assert content.count("Withdraw Application") == 1