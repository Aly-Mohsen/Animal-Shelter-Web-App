import pytest

from django.urls import reverse
from django.utils import timezone

from shelter.models import AdoptionApplication, Animal
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections
from django.test import Client

@pytest.mark.django_db
def test_listing_manager_can_finalize_approved_application(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    selected_application = applications[0]
    applicant = selected_application.applicant

    # Establish the state produced by the approval workflow.
    animal.status = "pending"
    animal.save(update_fields=["status"])

    selected_application.status = "approved"
    selected_application.save(update_fields=["status"])

    # Other applications were already rejected or withdrawn
    # during the approval process.
    applications[1].status = "rejected"
    applications[1].save(update_fields=["status"])

    applications[2].status = "withdrawn"
    applications[2].save(update_fields=["status"])

    
    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:finalize_adoption",
            kwargs={"pk": selected_application.pk},
        )
    )

    assert response.status_code == 302
    
    animal.refresh_from_db()
    
    assert animal.status == "adopted"
    assert animal.owner == applicant
    assert animal.adoption_date == timezone.localdate()
    
    selected_application.refresh_from_db()
    assert selected_application.status == "approved"
    
    # Verify other application statuses remain unchanged.
    applications[1].refresh_from_db()
    applications[2].refresh_from_db()

    assert applications[1].status == "rejected"
    assert applications[2].status == "withdrawn"


@pytest.mark.django_db
def test_another_user_cannot_finalize_adoption(
    client,
    django_user_model,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    animal.status = "pending"
    animal.save(update_fields=["status"])

    application.status = "approved"
    application.save(update_fields=["status"])

    unauthorized_user = django_user_model.objects.create_user(
        username="unauthorized_finalizer",
        password="test-password",
    )
    client.force_login(unauthorized_user)

    response = client.post(
        reverse(
            "shelter:finalize_adoption",
            kwargs={"pk": application.pk},
        )
    )

    animal.refresh_from_db()

    assert response.status_code == 404
    assert animal.status == "pending"
    assert animal.owner is None

@pytest.mark.django_db
def test_anonymous_user_cannot_finalize_adoption(
    client,
    adoption_applications,
):
    _, applications = adoption_applications
    application = applications[0]

    response = client.post(
        reverse(
            "shelter:finalize_adoption",
            kwargs={"pk": application.pk},
        )
    )

    assert response.status_code == 302
    assert "/login/" in response.url

@pytest.mark.django_db
def test_cannot_finalize_pending_application(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    animal.status = "pending"
    animal.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:finalize_adoption",
            kwargs={"pk": application.pk},
        )
    )

    animal.refresh_from_db()
    application.refresh_from_db()

    assert response.status_code == 302
    assert animal.status == "pending"
    assert animal.owner is None
    assert application.status == "pending"
    assert animal.adoption_date is None

@pytest.mark.django_db
@pytest.mark.parametrize("application_status", ["rejected", "withdrawn"])
def test_cannot_finalize_non_approved_application(
    client,
    adoption_applications,
    application_status,
):
    animal, applications = adoption_applications
    application = applications[0]

    animal.status = "pending"
    animal.save(update_fields=["status"])

    application.status = application_status
    application.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:finalize_adoption",
            kwargs={"pk": application.pk},
        )
    )

    animal.refresh_from_db()
    application.refresh_from_db()

    assert response.status_code == 302
    assert animal.status == "pending"
    assert animal.owner is None
    assert animal.adoption_date is None
    assert application.status == application_status

@pytest.mark.django_db
def test_cannot_finalize_adoption_for_available_animal(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    application.status = "approved"
    application.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    response = client.post(
        reverse(
            "shelter:finalize_adoption",
            kwargs={"pk": application.pk},
        )
    )

    animal.refresh_from_db()

    assert response.status_code == 302
    assert animal.status == "available"
    assert animal.owner is None
    assert animal.adoption_date is None

@pytest.mark.django_db
def test_repeated_finalization_does_not_change_adoption(
    client,
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]
    applicant = application.applicant

    animal.status = "pending"
    animal.save(update_fields=["status"])

    application.status = "approved"
    application.save(update_fields=["status"])

    client.force_login(animal.posted_by)

    url = reverse(
        "shelter:finalize_adoption",
        kwargs={"pk": application.pk},
    )

    first_response = client.post(url)

    animal.refresh_from_db()
    original_adoption_date = animal.adoption_date

    second_response = client.post(url)

    animal.refresh_from_db()
    application.refresh_from_db()

    assert first_response.status_code == 302
    assert second_response.status_code == 302
    assert animal.status == "adopted"
    assert animal.owner == applicant
    assert animal.adoption_date == original_adoption_date
    assert application.status == "approved"

@pytest.mark.django_db(transaction=True)
def test_concurrent_finalization_only_completes_once(
    adoption_applications,
):
    animal, applications = adoption_applications
    manager = animal.posted_by

    selected_application = applications[0]
    applicant = selected_application.applicant

    animal.status = "pending"
    animal.save(update_fields=["status"])

    selected_application.status = "approved"
    selected_application.save(update_fields=["status"])

    barrier = Barrier(2)

    def finalize_adoption(application_id):
        close_old_connections()

        try:
            client = Client()
            client.force_login(manager)

            url = reverse(
                "shelter:finalize_adoption",
                kwargs={"pk": application_id},
            )

            barrier.wait(timeout=10)

            response = client.post(url)
            return response.status_code

        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(
                finalize_adoption,
                selected_application.pk,
            )
            for _ in range(2)
        ]

        response_statuses = [
            future.result(timeout=20)
            for future in futures
        ]

    animal.refresh_from_db()
    selected_application.refresh_from_db()

    assert all(status == 302 for status in response_statuses)
    assert animal.status == "adopted"
    assert animal.owner == applicant
    assert animal.adoption_date is not None
    assert selected_application.status == "approved"