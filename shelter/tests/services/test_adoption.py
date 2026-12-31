
import pytest

from django.utils import timezone

from shelter.services.adoption import (
    approve_application,
    finalize_adoption,
    AnimalNotAvailableError,
    ApplicationNotPendingError,
    UnauthorizedAdoptionActionError,
    AnimalNotPendingError,
    ApplicationNotApprovedError,
)


@pytest.mark.django_db
def test_approve_application_updates_related_records(
    adoption_applications,
):
    animal, applications = adoption_applications
    selected_application = applications[0]
    original_owner = animal.owner

    result = approve_application(
        application_id=selected_application.pk,
        acting_user=animal.posted_by,
    )

    animal.refresh_from_db()
    selected_application.refresh_from_db()

    assert result.pk == selected_application.pk
    assert selected_application.status == "approved"
    assert animal.status == "pending"
    assert animal.owner == original_owner

    for application in applications[1:]:
        application.refresh_from_db()
        assert application.status == "rejected"


@pytest.mark.django_db
def test_approve_application_rejects_unauthorized_user(
    adoption_applications,
    django_user_model,
):
    animal, applications = adoption_applications

    unauthorized_user = django_user_model.objects.create_user(
        username="unauthorized_service_user",
        password="test-password",
    )

    with pytest.raises(UnauthorizedAdoptionActionError):
        approve_application(
            application_id=applications[0].pk,
            acting_user=unauthorized_user,
        )


@pytest.mark.django_db
def test_approve_application_rejects_unavailable_animal(
    adoption_applications,
):
    animal, applications = adoption_applications

    animal.status = "pending"
    animal.save(update_fields=["status"])

    with pytest.raises(AnimalNotAvailableError):
        approve_application(
            application_id=applications[0].pk,
            acting_user=animal.posted_by,
        )


@pytest.mark.django_db
def test_approve_application_rejects_non_pending_application(
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    application.status = "rejected"
    application.save(update_fields=["status"])

    with pytest.raises(ApplicationNotPendingError):
        approve_application(
            application_id=application.pk,
            acting_user=animal.posted_by,
        )


@pytest.mark.django_db
def test_finalize_adoption_updates_animal(
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    animal.status = "pending"
    animal.save(update_fields=["status"])

    application.status = "approved"
    application.save(update_fields=["status"])

    result = finalize_adoption(
        application_id=application.pk,
        acting_user=animal.posted_by,
    )

    animal.refresh_from_db()

    assert result.pk == animal.pk
    assert animal.status == "adopted"
    assert animal.owner == application.applicant
    assert animal.adoption_date == timezone.localdate()


@pytest.mark.django_db
def test_finalize_adoption_rejects_unauthorized_user(
    adoption_applications,
    django_user_model,
):
    animal, applications = adoption_applications

    unauthorized_user = django_user_model.objects.create_user(
        username="unauthorized_finalize_user",
        password="test-password",
    )

    with pytest.raises(UnauthorizedAdoptionActionError):
        finalize_adoption(
            application_id=applications[0].pk,
            acting_user=unauthorized_user,
        )


@pytest.mark.django_db
def test_finalize_adoption_rejects_non_pending_animal(
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    application.status = "approved"
    application.save(update_fields=["status"])

    with pytest.raises(AnimalNotPendingError):
        finalize_adoption(
            application_id=application.pk,
            acting_user=animal.posted_by,
        )


@pytest.mark.django_db
def test_finalize_adoption_rejects_non_approved_application(
    adoption_applications,
):
    animal, applications = adoption_applications
    application = applications[0]

    animal.status = "pending"
    animal.save(update_fields=["status"])

    with pytest.raises(ApplicationNotApprovedError):
        finalize_adoption(
            application_id=application.pk,
            acting_user=animal.posted_by,
        )
