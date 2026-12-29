from app import create_app
from app.extensions import db

app = create_app({
    "TESTING": True,
    "SQLALCHEMY_DATABASE_URI": "sqlite://"
})

with app.app_context():
    db.create_all()

    client = app.test_client()

    # Registration test
    register_response = client.post(
        "/api/auth/register",
        json={
            "name": "Test Student",
            "email": "test@example.com",
            "password": "Test@12345"
        }
    )

    print("REGISTER:", register_response.status_code)
    print(register_response.get_json())

    # Login test
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "test@example.com",
            "password": "Test@12345"
        }
    )

    print("LOGIN:", login_response.status_code)
    print(login_response.get_json())

    db.drop_all()

    login_data = login_response.get_json()
token = login_data["access_token"]

print("JWT TOKEN GENERATED:", bool(token))

# Test without token
unauthorized_response = client.get("/api/auth/profile")
print("PROFILE WITHOUT TOKEN:", unauthorized_response.status_code)

# Test with token
profile_response = client.get(
    "/api/auth/profile",
    headers={"Authorization": f"Bearer {token}"}
)

print("PROFILE WITH TOKEN:", profile_response.status_code)
print(profile_response.get_json())