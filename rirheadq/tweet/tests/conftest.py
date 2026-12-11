import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser", email="test@example.com", password="ComplexPass123!"
    )


@pytest.fixture
def another_user(db):
    return User.objects.create_user(
        username="anotheruser", email="another@example.com", password="ComplexPass123!"
    )


@pytest.fixture
def client():
    from django.test import Client
    return Client()