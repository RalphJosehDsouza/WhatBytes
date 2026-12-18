from rest_framework.test import APITestCase

from .models import User


class HealthcareTests(APITestCase):
    account = {"email": "Sam@example.org", "name": "Sam", "password": "Forest-824!Rain"}
    patient = {"name": "Alex", "date_of_birth": "1998-06-14"}
    doctor = {"name": "Dr Lee", "specialization": "Cardiology", "email": "lee@example.org"}

    def call(self, method, path, expected, data=None):
        result = getattr(self.client, method)("/api/" + path, data=data, format="json")
        self.assertEqual(result.status_code, expected, result.content)
        return result.data

    def sign_in(self, account):
        registered = self.call("post", "auth/register/", 201, account)
        self.assertNotIn("password", registered)
        tokens = self.call("post", "auth/login/", 200, {
            "email": account["email"].upper(), "password": account["password"],
        })
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + tokens["access"])
        return tokens

    def test_authentication(self):
        tokens = self.sign_in(self.account)
        user = User.objects.get(email="sam@example.org")
        self.assertTrue(user.check_password(self.account["password"]))
        self.assertIn("access", self.call("post", "auth/refresh/", 200, {"refresh": tokens["refresh"]}))
        self.call("post", "auth/register/", 400, dict(self.account, email="sam@example.org"))
        self.call("post", "auth/login/", 401, dict(self.account, password="wrong"))
        self.call("post", "auth/refresh/", 401, {"refresh": "invalid"})

    def test_invalid_registration(self):
        for overrides in ({"password": "123"}, {"email": "bad"}, {"name": " "}):
            self.call("post", "auth/register/", 400, dict(self.account, **overrides))
        self.assertFalse(User.objects.exists())

    def test_auth_required(self):
        for path in ("patients/", "doctors/", "mappings/"):
            self.call("get", path, 401)
            self.call("post", path, 401, {})
            self.call("get", path + "1/", 401)
            self.call("delete", path + "1/", 401)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        self.call("get", "patients/", 401)

    def test_records(self):
        self.sign_in(self.account)
        for path, body in (("patients/", self.patient), ("doctors/", self.doctor)):
            record = self.call("post", path, 201, body)
            url = f"{path}{record['id']}/"
            self.assertEqual(self.call("get", path, 200), [record])
            self.assertEqual(self.call("get", url, 200), record)
            changed = dict(body, name="New name")
            self.call("put", url, 200, changed)
            self.assertEqual(self.call("get", url, 200)["name"], "New name")
            self.call("delete", url, 204)
            self.call("get", url, 404)

    def test_invalid_records(self):
        self.sign_in(self.account)
        self.call("post", "patients/", 400, dict(self.patient, date_of_birth="2999-01-01"))
        self.call("post", "doctors/", 400, dict(self.doctor, specialization=" "))
        self.call("post", "doctors/", 201, self.doctor)
        self.call("post", "doctors/", 400, dict(self.doctor, email="LEE@example.org"))
        self.call("post", "mappings/", 400, {"patient": 999, "doctor": 999})

    def test_assignment_lifecycle(self):
        self.sign_in(self.account)
        self.call("post", "patients/", 201, self.patient)
        patient = self.call("post", "patients/", 201, self.patient)["id"]
        doctor = self.call("post", "doctors/", 201, self.doctor)
        body = {"patient": patient, "doctor": doctor["id"]}
        link = self.call("post", "mappings/", 201, body)
        self.call("post", "mappings/", 400, body)
        self.assertEqual(self.call("get", "mappings/", 200), [link])
        self.assertEqual(self.call("get", f"mappings/{patient}/", 200), [doctor])
        self.call("delete", f"mappings/{link['id']}/", 204)
        self.assertEqual(self.call("get", f"mappings/{patient}/", 200), [])
        self.call("post", "mappings/", 201, body)
        self.call("delete", f"patients/{patient}/", 204)
        self.assertEqual(self.call("get", "mappings/", 200), [])

    def test_account_isolation(self):
        self.sign_in(self.account)
        patient = self.call("post", "patients/", 201, self.patient)["id"]
        doctor = self.call("post", "doctors/", 201, self.doctor)
        body = {"patient": patient, "doctor": doctor["id"]}
        link = self.call("post", "mappings/", 201, body)
        self.sign_in(dict(self.account, email="second@example.org"))
        for path in ("patients/", "mappings/"):
            self.assertEqual(self.call("get", path, 200), [])
            self.call("get", f"{path}{patient}/", 404)
        self.call("put", f"patients/{patient}/", 404, self.patient)
        self.call("delete", f"patients/{patient}/", 404)
        self.call("delete", f"mappings/{link['id']}/", 404)
        self.call("post", "mappings/", 400, body)
        self.assertEqual(self.call("get", "doctors/", 200), [doctor])
        self.call("put", f"doctors/{doctor['id']}/", 403, self.doctor)
        self.call("delete", f"doctors/{doctor['id']}/", 403)
        own = self.call("post", "patients/", 201, self.patient)
        self.call("post", "mappings/", 201, dict(body, patient=own["id"]))
