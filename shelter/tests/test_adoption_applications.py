
import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.db import IntegrityError, close_old_connections, transaction
from django.test import Client
from django.urls import reverse

from shelter.models import AdoptionApplication


def test_anonymous_user_cannot_submit_adoption_application(client, animals):
    available_dog, _, _ = animals

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": available_dog.pk},
    )

    response = client.post(url)

    assert response.status_code == 302
    assert "/login/" in response.url
    assert AdoptionApplication.objects.count() == 0


def test_adoption_application_page_loads(client, django_user_model, animals):
    available_dog, _, _ = animals

    user = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    client.force_login(user)

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": available_dog.pk},
    )

    response = client.get(url)

    assert response.status_code == 200
    assert "form" in response.context
    assert response.context["animal"] == available_dog


def test_successful_adoption_application_creation(
    client, django_user_model, animals, valid_adoption_data
):
    available_dog, _, _ = animals

    user = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    client.force_login(user)

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": available_dog.pk},
    )

    response = client.post(url, valid_adoption_data)

    assert response.status_code == 302
    assert AdoptionApplication.objects.count() == 1

    application = AdoptionApplication.objects.get()

    assert application.animal == available_dog
    assert application.applicant == user
    assert application.status == "pending"


def test_invalid_adoption_application_is_not_saved(
    client, django_user_model, animals, valid_adoption_data
):
    available_dog, _, _ = animals

    user = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    client.force_login(user)

    invalid_data = valid_adoption_data.copy()
    invalid_data["has_children"] = "True"

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": available_dog.pk},
    )

    response = client.post(url, invalid_data)

    assert response.status_code == 200
    assert "children_ages" in response.context["form"].errors
    assert AdoptionApplication.objects.count() == 0


def test_unavailable_animal_rejects_adoption_application(
    client, django_user_model, animals, valid_adoption_data
):
    _, _, pending_dog = animals

    user = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    client.force_login(user)

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": pending_dog.pk},
    )

    response = client.post(url, valid_adoption_data)

    assert response.status_code == 302
    assert AdoptionApplication.objects.count() == 0


def test_duplicate_adoption_application_is_rejected(
    client, django_user_model, animals, valid_adoption_data
):
    available_dog, _, _ = animals

    user = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    client.force_login(user)

    AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=user,
        living_situation="I live in an apartment.",
    )

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": available_dog.pk},
    )

    response = client.post(url, valid_adoption_data)

    assert response.status_code == 302
    assert AdoptionApplication.objects.count() == 1


def test_withdrawn_application_allows_reapplication(
    client, django_user_model, animals, valid_adoption_data
):
    available_dog, _, _ = animals

    user = django_user_model.objects.create_user(
        username="applicant",
        password="test-password",
    )
    client.force_login(user)

    AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=user,
        living_situation="I live in an apartment.",
        status="withdrawn",
    )

    url = reverse(
        "shelter:adoption_application_create",
        kwargs={"pk": available_dog.pk},
    )

    response = client.post(url, valid_adoption_data)

    assert response.status_code == 302
    assert AdoptionApplication.objects.filter(
        animal=available_dog,
        applicant=user,
    ).count() == 2

    assert AdoptionApplication.objects.filter(
        animal=available_dog,
        applicant=user,
        status="pending",
    ).count() == 1


@pytest.mark.django_db
def test_database_rejects_duplicate_non_withdrawn_applications(
    animals, django_user_model
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="test_applicant",
        password="test-password",
    )

    AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="Apartment",
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            AdoptionApplication.objects.create(
                animal=available_dog,
                applicant=applicant,
                living_situation="House",
            )


@pytest.mark.django_db
def test_database_allows_reapplication_after_withdrawal(
    animals, django_user_model
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="withdrawn_applicant",
        password="test-password",
    )

    first_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="Apartment",
    )

    first_application.status = "withdrawn"
    first_application.save(update_fields=["status"])

    second_application = AdoptionApplication.objects.create(
        animal=available_dog,
        applicant=applicant,
        living_situation="House",
    )

    assert first_application.pk != second_application.pk
    assert first_application.status == "withdrawn"
    assert second_application.status == "pending"


@pytest.mark.django_db
def test_integrity_error_displays_error_message(
    client,
    django_user_model,
    animals,
    valid_adoption_data,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="integrity_applicant",
        password="test-password",
    )

    client.force_login(applicant)

    with patch(
        "shelter.views.AdoptionApplication.save",
        side_effect=IntegrityError,
    ):
        response = client.post(
            reverse(
                "shelter:adoption_application_create",
                args=[available_dog.pk],
            ),
            valid_adoption_data,
            follow=True,
        )

    assert response.status_code == 200
    assert any(
        "already exists" in str(message)
        for message in response.context["messages"]
    )

    assert not AdoptionApplication.objects.filter(
        animal=available_dog,
        applicant=applicant,
    ).exists()


@pytest.mark.django_db(transaction=True)
def test_concurrent_duplicate_applications_create_only_one_record(
    animals,
    django_user_model,
    valid_adoption_data,
):
    available_dog, _, _ = animals

    applicant = django_user_model.objects.create_user(
        username="concurrent_applicant",
        password="test-password",
    )

    barrier = Barrier(2)

    url = reverse(
        "shelter:adoption_application_create",
        args=[available_dog.pk],
    )

    def submit_application():
        close_old_connections()

        try:
            client = Client()
            client.force_login(applicant)

            barrier.wait(timeout=10)

            response = client.post(
                url,
                valid_adoption_data,
            )

            return response.status_code

        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(submit_application)
            for _ in range(2)
        ]

        response_statuses = [
            future.result(timeout=20)
            for future in futures
        ]

    assert response_statuses == [302, 302]

    application_count = AdoptionApplication.objects.filter(
        animal=available_dog,
        applicant=applicant,
    ).count()

    assert application_count == 1
