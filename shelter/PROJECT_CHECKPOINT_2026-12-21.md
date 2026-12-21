# Animal Shelter Project – Development Checkpoint

**Date:** December 21, 2026  
**Project:** Animal Shelter Web Application  
**Current milestone:** Adoption application submission and database integrity  
**Next milestone:** Adoption application management and adoption lifecycle

---

## 1. Current project status

The application is built with Django and PostgreSQL.

Development environment:
- Python 3.13.16
- Django 5.2.6
- PostgreSQL
- pytest 9.1.1
- pytest-django 4.14.0
- Playwright plugin installed

Django applications:
- `shelter`
- `chatbot` (currently outside our development scope)

### Completed functionality

- Animal browsing and filtering.
- Animal detail pages.
- User registration and authentication.
- Individual and shelter account types.
- Animal listing creation.
- Animal listing form validation, including breed/type consistency.
- Adoption application submission.
- Conditional adoption form validation.
- Authentication enforcement for adoption applications.
- Duplicate application prevention.
- Withdrawal and reapplication rules.
- Database-level conditional uniqueness constraint.
- PostgreSQL row locking using `select_for_update()`.
- Integrity error handling.
- PostgreSQL concurrency testing.

### Current QA results

**Last complete regression run:**

```text
pytest shelter/tests.py -v

39 passed in 36.68s
```

All 39 tests passed on December 21, 2026.

Important: Rerun the suite when development resumes. Do not assume the previous result guarantees the current working tree is unchanged.

---

## 2. Important files

| File | Responsibility |
|---|---|
| `shelter/models.py` | Application models and relationships |
| `shelter/views.py` | Existing application views |
| `shelter/forms.py` | Animal listing and adoption forms |
| `shelter/urls.py` | Application URL configuration |
| `shelter/admin.py` | Django admin configuration |
| `shelter/tests.py` | Current pytest suite |
| `templates/shelter/` | Application templates |
| `pytest.ini` | pytest configuration |

### Database migration

The following migration was created and successfully applied:

```text
shelter/0006_adoptionapplication_unique_non_withdrawn_application_per_applicant_animal
```

It introduces a conditional unique constraint preventing multiple non-withdrawn applications for the same applicant and animal.

Withdrawn applications remain in the database and allow reapplication.

---

## 3. Confirmed business rules

These decisions have already been agreed upon. Do not redesign them without discussing it first.

### Animal ownership

The `Animal` model has two important relationships:

- `posted_by`: User who created and manages the animal listing.
- `owner`: Actual owner of the animal, assigned when adoption is finalized.

Application management authorization should use:

```python
application.animal.posted_by == request.user
```

Shelter verification requirements must also be enforced where applicable.

### Adoption application lifecycle

**Stage 1: Submission**

- Application status: `pending`
- Animal status: `available`
- Multiple applicants can apply for the same animal.
- An applicant cannot have multiple non-withdrawn applications for the same animal.

**Stage 2: Approval**

- Selected application becomes `approved`.
- Animal status becomes `pending`.
- All other pending applications for that animal automatically become `rejected`.
- Animal owner remains unchanged.

**Stage 3: Finalization**

- Animal status becomes `adopted`.
- Animal owner becomes the selected applicant.
- Animal `adoption_date` is recorded.
- Approved application remains `approved` as the historical selection record.

All approval and finalization operations must use database transactions and appropriate row locking.

### Withdrawal

- Applicants can withdraw their own pending applications.
- Withdrawn applications remain stored.
- Applicants can reapply after withdrawal.

---

## 4. Next development steps

Work through these steps in order. Do not implement everything at once.

### Step 1 – Audit the current implementation

First, inspect:

- Complete `shelter/views.py`
- Current `shelter/models.py`
- Current `shelter/urls.py`
- Relevant templates
- Existing tests

Identify existing functionality and authorization rules before modifying anything.

**First action next session:** Share the complete current `shelter/views.py`.

### Step 2 – Applicant dashboard

Implement a dashboard where authenticated applicants can:

- View their submitted applications.
- See application status.
- Access relevant animal details.
- Withdraw pending applications.

Tests:
- Anonymous users cannot access the dashboard.
- Applicants only see their own applications.
- Applicants cannot withdraw another user's application.
- Applicants cannot withdraw approved or rejected applications.
- Successful withdrawal updates the application status.

### Step 3 – Shelter application management dashboard

Implement a dashboard where authorized listing managers can:

- View applications for their animals.
- Filter applications by status.
- Inspect applicant information.
- Review household information.
- Access animal details.

Tests:
- Only authorized listing managers can access applications.
- Users cannot view applications for unrelated listings.
- Filtering works correctly.
- Unauthorized access is rejected.

### Step 4 – Application approval and rejection

Implement controlled approval and rejection operations.

Approval must:
1. Verify authorization.
2. Lock the relevant animal and application rows.
3. Confirm the animal is available.
4. Confirm the selected application is pending.
5. Approve the selected application.
6. Reject all other pending applications for that animal.
7. Change animal status to `pending`.
8. Commit everything in one transaction.

Tests:
- Successful approval.
- Unauthorized approval.
- Approval of an already processed application.
- Approval when the animal is unavailable.
- Automatic rejection of other pending applications.
- Transaction rollback when an operation fails.
- Concurrent approval attempts.

Rejection must only change an eligible pending application to rejected. It must not change the animal's ownership or adoption status.

### Step 5 – Adoption finalization

Implement a separate operation to complete the adoption.

It must:
1. Verify authorization.
2. Lock the animal and approved application.
3. Confirm the animal is pending.
4. Confirm the application is approved.
5. Assign the applicant to `animal.owner`.
6. Change animal status to `adopted`.
7. Set `adoption_date`.
8. Save all changes atomically.

Tests:
- Successful finalization.
- Unauthorized finalization.
- Finalization without an approved application.
- Finalization of an already adopted animal.
- Ownership assignment.
- Adoption date persistence.
- Transaction rollback.

### Step 6 – Full regression testing

After completing the adoption management workflow:

```powershell
pytest shelter/tests.py -v
```

Then review the complete suite and identify missing edge cases.

---

## 5. Engineering rules for future development

- Preserve the existing architecture.
- Inspect before changing.
- Avoid unnecessary dependencies and abstractions.
- Use PostgreSQL-aware tests for database behavior.
- Use `transaction.atomic()` for operations involving related model updates.
- Use `select_for_update()` where concurrent state changes could cause inconsistent data.
- Enforce permissions server-side, never just through frontend controls.
- Never trust user-submitted ownership, status, or applicant identifiers.
- Test positive, negative, boundary, and concurrency scenarios.
- Never claim a test passed without seeing its output.

---

## 6. After adoption management

Once the adoption lifecycle is complete, return to the remaining MVP requirements.

Suggested order:

1. Enforce animal listing permissions, including verified shelter requirements.
2. Review animal detail and photo functionality.
3. Review authorization and security across the application.
4. Improve dashboard and frontend usability.
5. Add Playwright end-to-end tests.
6. Improve README and project documentation.
7. Configure GitHub Actions CI.
8. Prepare deployment configuration.

Do not start payment integration or advanced chatbot development before the core MVP is stable.

---

## 7. How to resume the project in a new ChatGPT session

Start a new conversation in the Animal Shelter project and paste this document.

Then write:

"I want to continue my Animal Shelter Development + QA Automation project from this checkpoint. First, let's audit the current implementation. I will share my complete shelter/views.py. Preserve the existing architecture, verify the current code, and guide me incrementally. Do not generate implementation code before reviewing the existing files."

**Immediate next task: Audit `shelter/views.py` and begin the applicant dashboard.**