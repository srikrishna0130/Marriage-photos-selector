# API Specification

## Base URL

```
Development: http://localhost:5000/api
Production:  http://localhost:5000/api
```

## Common Response Format

### Success Response
```json
{
    "success": true,
    "data": { ... }
}
```

### Error Response
```json
{
    "success": false,
    "error": {
        "code": "ERROR_CODE",
        "message": "Human readable message"
    }
}
```

### Error Codes
| Code | HTTP Status | Description |
|------|-------------|-------------|
| `NOT_FOUND` | 404 | Resource not found |
| `VALIDATION_ERROR` | 400 | Invalid input |
| `SESSION_BUSY` | 409 | Session is being analyzed |
| `EXPORT_ERROR` | 500 | Export failed |
| `INTERNAL_ERROR` | 500 | Unexpected error |

---

## Sessions API

### List Sessions

```http
GET /api/sessions
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `status` | string | all | Filter by status |
| `limit` | int | 50 | Max results |
| `offset` | int | 0 | Pagination offset |

**Response:**
```json
{
    "success": true,
    "data": {
        "sessions": [
            {
                "id": "uuid-string",
                "name": "Wedding Session 1",
                "photo_dir": "C:\\Photos\\Wedding",
                "created_at": "2026-01-26T10:30:00Z",
                "updated_at": "2026-01-26T11:45:00Z",
                "status": "ready",
                "total_photos": 3452,
                "reviewed_count": 150
            }
        ],
        "total": 3
    }
}
```

---

### Create Session

```http
POST /api/sessions
```

**Request Body:**
```json
{
    "name": "Wedding Photos Review",
    "photo_dir": "C:\\Users\\srikr\\OneDrive\\Documents\\Marriage\\Marriage Photos",
    "settings": {
        "target_sample_count": 500,
        "min_per_cluster": 5,
        "blur_threshold": 100,
        "similarity_threshold": 10,
        "cluster_epsilon_minutes": 20
    }
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "id": "uuid-string",
        "name": "Wedding Photos Review",
        "status": "created",
        "message": "Session created. Call /api/sessions/{id}/analyze to start analysis."
    }
}
```

---

### Get Session

```http
GET /api/sessions/{session_id}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "id": "uuid-string",
        "name": "Wedding Photos Review",
        "photo_dir": "C:\\Photos\\Wedding",
        "created_at": "2026-01-26T10:30:00Z",
        "updated_at": "2026-01-26T11:45:00Z",
        "status": "ready",
        "total_photos": 3452,
        "reviewed_count": 150,
        "settings": {
            "target_sample_count": 500,
            "min_per_cluster": 5
        },
        "clusters": [
            {
                "id": "cluster-uuid",
                "display_name": "Bride Haldi - 10:30 AM",
                "photo_count": 456,
                "sampled_count": 65
            }
        ],
        "progress": {
            "total_photos": 3452,
            "sampled_count": 500,
            "reviewed_count": 150,
            "by_category": {
                "MUST_HAVE": 25,
                "GOOD": 45,
                "MAYBE": 30,
                "DISCARD": 50
            }
        }
    }
}
```

---

### Delete Session

```http
DELETE /api/sessions/{session_id}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "message": "Session deleted successfully"
    }
}
```

---

### Analyze Session

Triggers photo scanning, clustering, and quality analysis.

```http
POST /api/sessions/{session_id}/analyze
```

**Response (starts async job):**
```json
{
    "success": true,
    "data": {
        "status": "analyzing",
        "message": "Analysis started. Poll session status for completion."
    }
}
```

---

## Photos API

### List Photos

```http
GET /api/sessions/{session_id}/photos
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `cluster_id` | string | all | Filter by cluster |
| `sampled_only` | bool | false | Only sampled photos |
| `category` | string | all | Filter by category |
| `is_blurry` | bool | all | Filter blurry photos |
| `has_faces` | bool | all | Filter photos with faces |
| `page` | int | 1 | Page number |
| `per_page` | int | 50 | Results per page |

**Response:**
```json
{
    "success": true,
    "data": {
        "photos": [
            {
                "id": "photo-uuid",
                "filename": "IMG_1234.JPG",
                "folder": "bride haldi",
                "timestamp": "2026-01-15T10:30:00Z",
                "cluster_id": "cluster-uuid",
                "thumbnail_url": "/api/photos/photo-uuid/thumbnail",
                "analysis": {
                    "blur_score": 234.5,
                    "is_blurry": false,
                    "face_count": 3,
                    "quality_score": 78.5,
                    "similar_group_id": "group-uuid"
                },
                "selection": {
                    "category": "GOOD",
                    "is_sampled": true,
                    "is_reviewed": true
                }
            }
        ],
        "total": 300,
        "page": 1,
        "per_page": 50
    }
}
```

---

### Get Photo

```http
GET /api/photos/{photo_id}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "id": "photo-uuid",
        "file_path": "C:\\Photos\\bride haldi\\IMG_1234.JPG",
        "filename": "IMG_1234.JPG",
        "folder": "bride haldi",
        "timestamp": "2026-01-15T10:30:00Z",
        "file_size": 4523456,
        "width": 4000,
        "height": 3000,
        "camera_model": "Canon EOS R5",
        "cluster_id": "cluster-uuid",
        "analysis": { ... },
        "selection": { ... },
        "similar_photos": [
            { "id": "similar-1", "thumbnail_url": "...", "quality_score": 75.2 },
            { "id": "similar-2", "thumbnail_url": "...", "quality_score": 82.1 }
        ]
    }
}
```

---

### Get Thumbnail

```http
GET /api/photos/{photo_id}/thumbnail
```

**Response:** Binary JPEG image (300x300)

**Headers:**
```
Content-Type: image/jpeg
Cache-Control: max-age=86400
```

---

### Get Full Image

```http
GET /api/photos/{photo_id}/full
```

**Response:** Binary JPEG image (original size)

---

### Update Photo Category

```http
PUT /api/photos/{photo_id}/category
```

**Request Body:**
```json
{
    "category": "MUST_HAVE",
    "notes": "Great shot of the ceremony"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "photo_id": "photo-uuid",
        "category": "MUST_HAVE",
        "reviewed_at": "2026-01-26T12:30:00Z"
    }
}
```

---

## Clusters API

### List Clusters

```http
GET /api/sessions/{session_id}/clusters
```

**Response:**
```json
{
    "success": true,
    "data": {
        "clusters": [
            {
                "id": "cluster-uuid",
                "name": null,
                "auto_name": "Bride Haldi - 10:30 AM",
                "display_name": "Bride Haldi - 10:30 AM",
                "start_time": "2026-01-15T10:30:00Z",
                "end_time": "2026-01-15T11:45:00Z",
                "duration_minutes": 75,
                "photo_count": 456,
                "sampled_count": 65,
                "importance_score": 0.18,
                "folder_source": "bride haldi"
            }
        ],
        "total": 10
    }
}
```

---

### Update Cluster Name

```http
PUT /api/clusters/{cluster_id}/name
```

**Request Body:**
```json
{
    "name": "Bride's Haldi Ceremony"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "cluster_id": "cluster-uuid",
        "name": "Bride's Haldi Ceremony",
        "display_name": "Bride's Haldi Ceremony"
    }
}
```

---

### Get Cluster Photos

```http
GET /api/clusters/{cluster_id}/photos
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `sampled_only` | bool | true | Only sampled photos |
| `page` | int | 1 | Page number |
| `per_page` | int | 50 | Results per page |

**Response:** Same as Photos List

---

## Sampling API

### Generate Samples

Re-run sampling algorithm with current settings.

```http
POST /api/sessions/{session_id}/sampling/generate
```

**Request Body (optional, uses session defaults if omitted):**
```json
{
    "target_count": 500,
    "min_per_cluster": 5
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "sampled_photos": ["photo-1", "photo-2", "..."],
        "total_sampled": 308,
        "cluster_breakdown": {
            "cluster-1": {
                "name": "Bride Haldi",
                "allocated": 65,
                "cluster_size": 456,
                "importance": 0.18
            },
            "cluster-2": {
                "name": "Groom Entry",
                "allocated": 45,
                "cluster_size": 321,
                "importance": 0.12
            }
        }
    }
}
```

---

### Get Sampling Stats

```http
GET /api/sessions/{session_id}/sampling/stats
```

**Response:**
```json
{
    "success": true,
    "data": {
        "total_photos": 3452,
        "sampled_count": 308,
        "reduction_percent": 91.1,
        "cluster_count": 10,
        "avg_quality_score": 72.5,
        "photos_with_faces": 2890,
        "blurry_photos_excluded": 234
    }
}
```

---

## Export API

### Export Selected Photos

```http
POST /api/sessions/{session_id}/export
```

**Request Body:**
```json
{
    "output_dir": "C:\\Users\\srikr\\Pictures\\Wedding Selected",
    "categories": ["MUST_HAVE", "GOOD"],
    "include_manifest": true,
    "folder_structure": "cluster"
}
```

**folder_structure options:**
- `cluster` - Organize by cluster names
- `original` - Maintain original folder structure
- `flat` - All photos in one folder

**Response:**
```json
{
    "success": true,
    "data": {
        "exported_count": 245,
        "output_dir": "C:\\Users\\srikr\\Pictures\\Wedding Selected",
        "manifest_path": "C:\\...\\manifest.json",
        "folders_created": [
            "Bride Haldi - 10:30 AM",
            "Groom Entry - 05:00 PM",
            "Wedding Ceremony - 07:30 PM"
        ],
        "errors": []
    }
}
```

---

### Get Export Preview

Preview what will be exported without copying files.

```http
POST /api/sessions/{session_id}/export/preview
```

**Request Body:** Same as Export

**Response:**
```json
{
    "success": true,
    "data": {
        "would_export": 245,
        "total_size_mb": 1234.5,
        "by_category": {
            "MUST_HAVE": 78,
            "GOOD": 167
        },
        "by_cluster": {
            "Bride Haldi": 45,
            "Groom Entry": 32,
            "Wedding Ceremony": 89
        }
    }
}
```

---

## Analysis API

### Get Analysis Progress

```http
GET /api/sessions/{session_id}/analysis/status
```

**Response:**
```json
{
    "success": true,
    "data": {
        "status": "analyzing",
        "progress": {
            "phase": "quality_analysis",
            "current": 1234,
            "total": 3452,
            "percent": 35.7
        },
        "phases": {
            "scanning": "complete",
            "thumbnails": "complete",
            "clustering": "complete",
            "quality_analysis": "in_progress",
            "sampling": "pending"
        }
    }
}
```

---

### Re-run Specific Analysis

```http
POST /api/sessions/{session_id}/analysis/rerun
```

**Request Body:**
```json
{
    "phases": ["clustering", "sampling"],
    "settings": {
        "cluster_epsilon_minutes": 30
    }
}
```

---

## Similar Photos API

### Get Similar Groups

```http
GET /api/sessions/{session_id}/similar-groups
```

**Response:**
```json
{
    "success": true,
    "data": {
        "groups": [
            {
                "group_id": "group-uuid",
                "photo_count": 5,
                "best_photo_id": "photo-uuid",
                "photos": [
                    { "id": "photo-1", "quality_score": 85.2, "thumbnail_url": "..." },
                    { "id": "photo-2", "quality_score": 78.1, "thumbnail_url": "..." }
                ]
            }
        ],
        "total_groups": 156
    }
}
```

---

### Select Best from Group

Auto-select best quality photo from similar group.

```http
POST /api/similar-groups/{group_id}/select-best
```

**Response:**
```json
{
    "success": true,
    "data": {
        "selected_photo_id": "photo-uuid",
        "category": "GOOD",
        "discarded_count": 4
    }
}
```

---

## WebSocket Events (Optional)

For real-time progress updates during analysis:

```
ws://localhost:5000/ws/sessions/{session_id}
```

**Events:**
```json
// Analysis progress
{
    "event": "analysis_progress",
    "data": {
        "phase": "quality_analysis",
        "current": 1234,
        "total": 3452
    }
}

// Analysis complete
{
    "event": "analysis_complete",
    "data": {
        "status": "ready",
        "clusters_created": 10,
        "photos_sampled": 308
    }
}

// Error
{
    "event": "error",
    "data": {
        "message": "Error reading EXIF from file..."
    }
}
```

---

## Rate Limits

No rate limits for local application.

## Authentication

No authentication required (local single-user app).
