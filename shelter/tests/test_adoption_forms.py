
from shelter.forms import AdoptionApplicationForm


def test_adoption_form_valid_without_children_or_other_pets(valid_adoption_data):
    form = AdoptionApplicationForm(data=valid_adoption_data)

    assert form.is_valid()


def test_adoption_form_requires_children_ages(valid_adoption_data):
    valid_adoption_data["has_children"] = "True"
    valid_adoption_data["children_ages"] = ""

    form = AdoptionApplicationForm(data=valid_adoption_data)

    assert not form.is_valid()
    assert "children_ages" in form.errors


def test_adoption_form_requires_other_pets_description(valid_adoption_data):
    valid_adoption_data["has_other_pets"] = "True"
    valid_adoption_data["other_pets_description"] = ""

    form = AdoptionApplicationForm(data=valid_adoption_data)

    assert not form.is_valid()
    assert "other_pets_description" in form.errors


def test_adoption_form_clears_children_ages_when_checkbox_unchecked(
    valid_adoption_data,
):
    valid_adoption_data["children_ages"] = "5 and 8 years old"
    valid_adoption_data["has_children"] = "False"

    form = AdoptionApplicationForm(data=valid_adoption_data)

    assert form.is_valid()
    assert form.cleaned_data["children_ages"] == ""


def test_adoption_form_clears_pet_description_when_checkbox_unchecked(
    valid_adoption_data,
):
    valid_adoption_data["other_pets_description"] = "One dog"
    valid_adoption_data["has_other_pets"] = "False"

    form = AdoptionApplicationForm(data=valid_adoption_data)

    assert form.is_valid()
    assert form.cleaned_data["other_pets_description"] == ""


def test_adoption_form_accepts_complete_household_information(
    valid_adoption_data,
):
    valid_adoption_data["has_children"] = "True"
    valid_adoption_data["children_ages"] = "5 and 8 years old"
    valid_adoption_data["has_other_pets"] = "True"
    valid_adoption_data["other_pets_description"] = "One friendly dog"

    form = AdoptionApplicationForm(data=valid_adoption_data)

    assert form.is_valid()
