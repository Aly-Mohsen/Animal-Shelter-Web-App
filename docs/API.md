# Animal Shelter REST API

## 1. Overview

The Animal Shelter REST API provides read-only access to publicly available animal listings.

The API is built using Django REST Framework and exposes endpoints for retrieving animal collections and individual animal details.

### Base URL

```text
http://127.0.0.1:8000/api/
```

### Current capabilities

- Retrieve available animals.
- Filter animals by animal type.
- Retrieve individual animal details.
- Access nested animal type, breed, and photo information.
- Public access without authentication.

### API characteristics

| Property | Value |
|---|---|
| Framework | Django REST Framework |
| Data format | JSON |
| Authentication | Not required |
| Permissions | AllowAny |
| HTTP methods | GET, HEAD, OPTIONS |
| Write operations | Not supported |
| Pagination | Not currently configured |

---

## 2. Endpoints

### 2.1 List Animals

Retrieves animals currently available for adoption.

**Endpoint**

```http
GET /api/animals/
```

**Example request**

```http
GET http://127.0.0.1:8000/api/animals/
```

**Successful response: 200 OK**

```json
[
    {
        "id": 1,
        "name": "Buddy",
        "animal_type": {
            "id": 1,
            "name": "Dog"
        },
        "breed": {
            "id": 2,
            "name": "Golden Retriever"
        },
        "gender": "M",
        "age": 3,
        "weight": "12.50",
        "description": "Friendly and energetic dog.",
        "status": "available",
        "photos": [
            {
                "id": 1,
                "photo": "http://127.0.0.1:8000/media/animals/buddy.png",
                "uploaded_at": "2026-12-28T12:00:00Z"
            }
        ]
    }
]
```

The example values are illustrative.

**Behavior**

- Only animals with `status="available"` are returned.
- Results follow the model's default ordering, newest arrival date first.
- Animal type, breed, and photos are included in the response.
- An empty collection returns HTTP 200 with an empty JSON array.

**Empty response**

```json
[]
```

### 2.2 Filter Animals by Type

The animal listing endpoint supports filtering by animal type ID.

**Endpoint**

```http
GET /api/animals/?animal_type=<id>
```

**Example request**

```http
GET /api/animals/?animal_type=1
```

Returns available animals belonging to animal type ID `1`.

**Invalid filter**

```http
GET /api/animals/?animal_type=abc
```

Response:

```http
200 OK
```

```json
[]
```

**Unknown animal type ID**

```http
GET /api/animals/?animal_type=999999
```

Response:

```http
200 OK
```

```json
[]
```

The current implementation returns an empty collection for non-numeric and unknown animal type IDs rather than returning a validation error.

### 2.3 Retrieve Animal Details

Retrieves detailed information about a specific available animal.

**Endpoint**

```http
GET /api/animals/<id>/
```

**Example request**

```http
GET http://127.0.0.1:8000/api/animals/1/
```

**Successful response: 200 OK**

The response contains a single animal object with the same fields and nested relationships described in the listing endpoint.

**Animal not found or unavailable**

```http
GET /api/animals/99999/
```

Response:

```http
404 Not Found
```

```json
{
    "detail": "No Animal matches the given query."
}
```

The detail endpoint only retrieves animals whose status is `available`. Pending, adopted, and medically held animals are not accessible through this public endpoint.

---

## 3. Response Schema

### Animal

| Field | Type | Description |
|---|---|---|
| id | Integer | Animal identifier |
| name | String | Animal name |
| animal_type | Object | Nested animal type information |
| breed | Object or null | Nested breed information |
| gender | String | `M` or `F` |
| age | Integer | Animal age |
| weight | Decimal string | Animal weight in kilograms |
| description | String or null | Animal description |
| status | String | Animal availability status |
| photos | Array | Associated animal photos |

### Animal Type

| Field | Type | Description |
|---|---|---|
| id | Integer | Animal type identifier |
| name | String | Animal type name |

### Breed

| Field | Type | Description |
|---|---|---|
| id | Integer | Breed identifier |
| name | String | Breed name |

### Animal Photo

| Field | Type | Description |
|---|---|---|
| id | Integer | Photo identifier |
| photo | String | Photo URL |
| uploaded_at | DateTime | Upload timestamp |

### Nullable and empty relationships

Animals without an assigned breed return:

```json
"breed": null
```

Animals without photos return:

```json
"photos": []
```

---

## 4. HTTP Status Codes

| Status Code | Meaning | Scenario |
|---|---|---|
| 200 | OK | Successful listing or detail retrieval |
| 404 | Not Found | Animal does not exist or is unavailable |
| 405 | Method Not Allowed | Unsupported HTTP method |

---

## 5. Permissions and Security

The current animal API is publicly accessible.

Authentication is not required to retrieve animal listings or details.

The API uses Django REST Framework's `AllowAny` permission class.

### Read-only access

The endpoints use:

- `ListAPIView`
- `RetrieveAPIView`

These generic views provide read operations only.

The following methods are not supported:

- POST
- PUT
- PATCH
- DELETE

Requests using unsupported methods return:

```http
405 Method Not Allowed
```

### Data exposure

The public animal serializer intentionally excludes internal fields, including:

- Owner information
- Listing creator information
- Adoption date
- Other internal model fields not required by the public API

Only explicitly selected fields are exposed.

---

## 6. Query Optimization

The API uses Django ORM query optimization to reduce unnecessary database queries.

```python
.select_related("animal_type", "breed")
.prefetch_related("photos")
```

- `select_related()` retrieves foreign-key relationships through SQL joins.
- `prefetch_related()` retrieves related photos separately and associates them with their animals.

Automated query-count tests verify that both listing and detail requests execute within two database queries under the current test configuration.

---

## 7. Running the API Locally

### Requirements

- Python
- Django
- Django REST Framework
- PostgreSQL database configured for the project

### Start the development server

```bash
python manage.py runserver
```

### Available endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/animals/` | List available animals |
| GET | `/api/animals/?animal_type=1` | Filter animals by type |
| GET | `/api/animals/1/` | Retrieve an available animal |

The Django REST Framework browsable API can also be used through a browser during development.

---

## 8. Automated Testing

API tests are located in:

```text
shelter/tests/test_api_animals.py
```

The test suite uses:

- pytest
- pytest-django
- Django URL reversing
- Django REST Framework APIClient
- Database query capture

### Run API tests

```bash
pytest shelter/tests/test_api_animals.py -v
```

### Run the complete test suite

```bash
pytest -v
```

### Current API test coverage

- Available animal listing.
- Animal type filtering.
- Invalid and unknown filter handling.
- Animal detail retrieval.
- Missing and unavailable animal handling.
- Public endpoint access.
- Internal field exposure prevention.
- Breed serialization.
- Photo serialization.
- Empty relationships.
- Unsupported HTTP methods.
- Database query efficiency.

---

## 9. Current Limitations and Future Improvements

The current API is intentionally read-only and limited to animal browsing.

Potential future improvements include:

1. Pagination for larger animal collections.
2. Additional filtering options, such as gender, age, and breed.
3. Search functionality.
4. API documentation using OpenAPI and Swagger UI.
5. Adoption application API endpoints.
6. Authentication and permission controls for protected operations.
7. More comprehensive validation and API error responses.

These features are not currently implemented.

---

**Project:** Animal Shelter Web Application  
**API Version:** Initial implementation  
**Framework:** Django REST Framework  
**Last Updated:** December 2026