from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def restore_activities():
    original = deepcopy(activities)
    yield
    activities.clear()
    activities.update(original)


def test_existing_participant_cannot_register_twice_case_insensitively():
    # Arrange
    client = TestClient(app)

    # Act
    first = client.post(
        "/activities/Chess Club/signup",
        params={"email": "Michael@Mergington.edu"},
    )

    # Assert
    assert first.status_code == 400
    assert first.json()["detail"] == "Student is already signed up for this activity"
    assert activities["Chess Club"]["participants"].count("michael@mergington.edu") == 1


def test_activity_rejects_an_email_after_the_first_signup():
    # Arrange
    client = TestClient(app)

    # Act
    first = client.post(
        "/activities/Chess Club/signup",
        params={"email": "new.student@mergington.edu"},
    )
    second = client.post(
        "/activities/Chess Club/signup",
        params={"email": "NEW.STUDENT@MERGINGTON.EDU"},
    )

    # Assert
    assert first.status_code == 200
    assert second.status_code == 400
    assert activities["Chess Club"]["participants"].count(
        "new.student@mergington.edu"
    ) == 1


def test_activity_rejects_signup_when_full():
    # Arrange
    activities["Chess Club"]["participants"] = [
        "student1@mergington.edu",
        "student2@mergington.edu",
    ]
    activities["Chess Club"]["max_participants"] = 2
    client = TestClient(app)

    # Act
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "student3@mergington.edu"},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Activity is full"


def test_participant_can_unregister_case_insensitively():
    # Arrange
    client = TestClient(app)

    # Act
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "MICHAEL@MERGINGTON.EDU"},
    )

    # Assert
    assert response.status_code == 200
    assert "michael@mergington.edu" not in activities["Chess Club"]["participants"]


def test_unregistration_returns_not_found_for_nonparticipant():
    # Arrange
    client = TestClient(app)

    # Act
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "unknown@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
