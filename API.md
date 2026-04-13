# API Documentation

## AI Drawing Validation & BOM System

### Authentication

All authenticated endpoints require a JWT token in the Authorization header:
```
Authorization: Bearer <token>
```

---

## Public Endpoints

### POST /auth/login
Login to the system.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "name": "John Doe",
    "email": "user@example.com",
    "role": "user",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00"
  }
}
```

---

## Protected Endpoints (Require JWT)

### GET /auth/me
Get current user info.

**Response:**
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "user@example.com",
  "role": "user",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00"
}
```

---

## Admin Endpoints (Admin Only)

### GET /admin/users
Get all users. Requires admin role.

**Response:**
```json
[
  {
    "id": 1,
    "name": "Admin User",
    "email": "admin@example.com",
    "role": "admin",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00"
  },
  {
    "id": 2,
    "name": "Regular User",
    "email": "user@example.com",
    "role": "user",
    "is_active": true,
    "created_at": "2024-01-02T00:00:00"
  }
]
```

### POST /admin/users
Create a new user. Requires admin role.

**Request:**
```json
{
  "name": "New User",
  "email": "newuser@example.com",
  "password": "password123",
  "role": "user"
}
```

**Response:**
```json
{
  "id": 3,
  "name": "New User",
  "email": "newuser@example.com",
  "role": "user",
  "is_active": true,
  "created_at": "2024-01-03T00:00:00"
}
```

### PUT /admin/users/{user_id}
Update a user. Requires admin role.

**Request:**
```json
{
  "name": "Updated Name",
  "role": "admin",
  "is_active": false,
  "password": "newpassword123"
}
```

### DELETE /admin/users/{user_id}
Delete a user. Requires admin role.

---

## Drawing Endpoints (All Authenticated Users)

### POST /drawings/
Create a new drawing.

### GET /drawings/
Get all drawings.

### GET /drawings/{id}
Get a specific drawing with BOMs.

### PUT /drawings/{id}
Update a drawing.

### DELETE /drawings/{id}
Delete a drawing.

---

## BOM Endpoints (All Authenticated Users)

### POST /boms/
Create a new BOM item.

### GET /boms/
Get all BOM items.

### GET /boms/drawing/{drawing_id}
Get BOM items for a specific drawing.

### PUT /boms/{id}
Update a BOM item.

### DELETE /boms/{id}
Delete a BOM item.

---

## Upload Endpoints (All Authenticated Users)

### POST /upload
Upload a file (PDF or image).

### POST /upload/ocr
Process OCR on an image file.

### DELETE /upload/{filename}
Delete an uploaded file.

---

## Process Endpoints (All Authenticated Users)

### POST /process/ocr
Process OCR text with AI analysis.

### POST /process/file
Process an image file with OCR and AI.

### GET /process/export/excel
Export analysis results to Excel.

### POST /process/export/excel
Export analysis results to Excel.

---

## User Roles

| Role  | Access Level                           |
|-------|----------------------------------------|
| admin | Full access to all endpoints including user management |
| user  | Access to upload, process, download-bom endpoints only |

---

## Error Responses

### 401 Unauthorized
- Invalid or missing JWT token
- Invalid email or password

### 403 Forbidden
- User account is inactive
- Admin access required

### 404 Not Found
- Resource not found

### 422 Validation Error
- Invalid input data
