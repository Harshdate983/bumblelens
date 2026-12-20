# Software Requirements Specification (SRS)
## Face & Emotion Detection System

**Project Version:** 1.0  
**Date:** December 2026  
**Author:** Portfolio Project  
**Status:** Draft for Development

---

## 1. Introduction

### 1.1 Purpose
This document defines the software requirements for the **Face & Emotion Detection System**, a web-based application that detects human emotions from facial images using computer vision and deep learning. The system supports user registration/login, personal emotion history, administrative oversight, image storage, and analytics dashboards.

### 1.2 Scope
The system allows registered users to:
- Sign up and log in securely
- Capture photos via webcam (mobile and desktop compatible)
- Receive emotion analysis results with confidence scores and face bounding boxes
- View personal history of all analyzed images
- View personal analytics (emotion distribution over time)

Administrators can:
- View all users and their emotion logs
- Access global analytics across all users
- Manage user roles (user/admin)

The system is designed for **zero-cost deployment** using free-tier cloud services and must be **responsive on mobile devices**.

### 1.3 Definitions, Acronyms, and Abbreviations

| Term | Definition |
|------|------------|
| SRS | Software Requirements Specification |
| API | Application Programming Interface |
| RLS | Row Level Security (database-level access control) |
| UI | User Interface |
| UX | User Experience |
| JWT | JSON Web Token (authentication mechanism) |
| SPA | Single Page Application |
| MVP | Minimum Viable Product |
| HF | Hugging Face (cloud platform for ML models) |
| R2/S3 | Object storage service |

---

## 2. Overall Description

### 2.1 Product Perspective
The Face & Emotion Detection System is a standalone web application composed of three main services:
1. **Frontend:** Streamlit-based web UI (hosted on Streamlit Cloud)
2. **Backend API:** Python FastAPI service using DeepFace library (hosted on Hugging Face Spaces)
3. **Database & Auth:** Supabase (PostgreSQL + Authentication + Storage)

### 2.2 User Classes and Characteristics

| User Type | Description | Privileges |
|-----------|-------------|------------|
| **Guest** | Unauthenticated visitor | Can view landing page, sign up, or log in |
| **Registered User** | Authenticated user with `role = 'user'` | Take photos, view personal history, view personal analytics, delete own logs |
| **Administrator** | Authenticated user with `role = 'admin'` | All user privileges + view all users' data, global analytics, manage roles |

### 2.3 Operating Environment

| Component | Technology | Hosting Platform | Cost |
|-----------|------------|------------------|------|
| Frontend | Python, Streamlit | Streamlit Cloud | Free |
| Backend API | Python, FastAPI, DeepFace, OpenCV | Hugging Face Spaces | Free |
| Database | PostgreSQL | Supabase (Free Tier) | Free |
| Authentication | Supabase Auth | Supabase | Free |
| File Storage | Supabase Storage | Supabase (1 GB free) | Free |
| Emotion AI Models | DeepFace (pre-trained) | Downloaded at runtime | Free |

### 2.4 Design and Implementation Constraints
- **Zero budget:** All services must use free tiers only
- **Mobile-first responsive design:** Must function on smartphones and tablets
- **Data privacy:** Users cannot view other users' photos or emotion data
- **Stateless backend:** API must be horizontally scalable
- **Snapshot-based capture:** Continuous video streaming is not required; photo capture per request is sufficient
- **CPU-only inference:** No GPU assumed on free hosting tiers

### 2.5 Assumptions and Dependencies
- Users have devices with working cameras and browser camera permissions
- Internet connectivity is available for all users
- DeepFace model weights (~200–500 MB) download on first API invocation
- Supabase free tier limits: 500 MB database, 1 GB storage, 50,000 monthly active users
- Streamlit Cloud free tier has resource limits and may spin down after inactivity

---

## 3. Functional Requirements

### 3.1 User Authentication (FR-01 to FR-04)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | System shall provide a sign-up page where users can register with email and password | High |
| FR-02 | System shall provide a login page for registered users | High |
| FR-03 | System shall authenticate users via Supabase Auth and issue session tokens | High |
| FR-04 | System shall provide password reset functionality via email | Medium |

### 3.2 User Role Management (FR-05 to FR-07)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-05 | System shall assign a default role of `'user'` to all new registrations | High |
| FR-06 | System shall support an `'admin'` role assigned manually via database | High |
| FR-07 | System shall restrict admin-only pages to users with `role = 'admin'` | High |

### 3.3 Emotion Detection Workflow (FR-08 to FR-14)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-08 | Authenticated users shall access a camera interface to capture photos | High |
| FR-09 | System shall upload captured images to private user storage folders | High |
| FR-10 | System shall send images to the DeepFace Emotion API for analysis | High |
| FR-11 | API shall detect all faces in an image using OpenCV Haar Cascades | High |
| FR-12 | API shall classify emotion for each detected face using DeepFace | High |
| FR-13 | System shall display annotated images with green bounding boxes and emotion labels (e.g., "Happy (87%)") | High |
| FR-14 | System shall save each analysis result to the database with timestamp, image URL, emotion, and confidence | High |

### 3.4 Personal Data & History (FR-15 to FR-18)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-15 | Users shall view a list of their own past emotion analyses (history) | High |
| FR-16 | History shall include thumbnail image, date/time, dominant emotion, and confidence | High |
| FR-17 | Users shall view only their own data; Row Level Security (RLS) shall enforce this at the database level | High |
| FR-18 | Users shall delete their own emotion log entries | Medium |

### 3.5 Analytics (FR-19 to FR-21)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-19 | Users shall view personal analytics: pie/bar chart of emotion distribution | Medium |
| FR-20 | Users shall view personal analytics: timeline of emotions over time | Medium |
| FR-21 | Administrators shall view global analytics across all users | Medium |

### 3.6 Administrative Features (FR-22 to FR-25)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-22 | Administrators shall view a dashboard with total users, total photos, and global emotion distribution | Medium |
| FR-23 | Administrators shall view a table of all emotion logs across all users | Medium |
| FR-24 | Administrators shall view any user's photo and analysis details | Medium |
| FR-25 | Administrators shall change user roles (promote/demote to admin) | Low |

### 3.7 Mobile Responsiveness (FR-26 to FR-28)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-26 | UI shall adapt to screen sizes from 320px (mobile) to 1920px (desktop) | High |
| FR-27 | Camera interface shall be accessible on mobile browsers | High |
| FR-28 | Buttons and touch targets shall be minimum 44px for mobile usability | Medium |

---

## 4. Non-Functional Requirements

### 4.1 Performance

| ID | Requirement |
|----|-------------|
| NFR-01 | Emotion analysis API response time shall be under 5 seconds per image (after model warm-up) |
| NFR-02 | Page load time shall be under 3 seconds on 4G mobile networks |
| NFR-03 | System shall support at least 50 concurrent users on free-tier infrastructure |

### 4.2 Security

| ID | Requirement |
|----|-------------|
| NFR-04 | Passwords shall be hashed and managed by Supabase Auth (not stored in plain text) |
| NFR-05 | Row Level Security shall prevent users from accessing other users' data |
| NFR-06 | Image storage buckets shall be private; access only via authenticated API |
| NFR-07 | API endpoints shall require valid authentication tokens |

### 4.3 Reliability & Availability

| ID | Requirement |
|----|-------------|
| NFR-08 | System shall handle DeepFace model cold-start gracefully with loading indicators |
| NFR-09 | Failed emotion analysis shall show user-friendly error messages without crashing |
| NFR-10 | Database shall have automated backups via Supabase |

### 4.4 Scalability

| ID | Requirement |
|----|-------------|
| NFR-11 | Backend API shall be stateless to allow horizontal scaling |
| NFR-12 | Images shall be compressed (max 800px width, JPEG quality 75) before upload to minimize storage and bandwidth |
| NFR-13 | Database queries on emotion_logs shall be indexed by `user_id` and `created_at` |

### 4.5 Usability

| ID | Requirement |
|----|-------------|
| NFR-14 | Interface shall provide clear feedback during upload and processing (spinners, toasts) |
| NFR-15 | Error messages shall be non-technical and actionable |
| NFR-16 | System shall work without requiring users to install any software (browser-only) |

---

## 5. System Architecture

### 5.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                            │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐  │
│  │  Mobile Web  │      │  Desktop Web │      │  Tablet Web  │  │
│  │  (Browser)   │      │  (Browser)   │      │  (Browser)   │  │
│  └──────┬───────┘      └──────┬───────┘      └──────┬───────┘  │
└─────────┼─────────────────────┼─────────────────────┼────────────┘
          │ HTTPS/WSS           │ HTTPS/WSS           │ HTTPS/WSS
          ▼                     ▼                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND LAYER                           │
│              Streamlit App (Streamlit Cloud - Free)             │
│  • Login/Signup UI                                                │
│  • Camera Capture Interface                                       │
│  • Result Display (annotated images)                              │
│  • Personal History & Analytics                                   │
│  • Admin Dashboard                                                │
└─────────────────────────────────────────────────────────────────┘
          │ HTTPS REST API calls
          ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND API LAYER                          │
│             FastAPI + DeepFace (Hugging Face Space - Free)      │
│  • POST /analyze  - Receive image, return emotion JSON          │
│  • DeepFace library performs face detection + emotion classification│
└─────────────────────────────────────────────────────────────────┘
          │ SQL over HTTPS (Supabase Client)
          ▼
┌─────────────────────────────────────────────────────────────────┐
│                     DATA & AUTH LAYER                           │
│                   Supabase (Free Tier)                          │
│  • PostgreSQL Database (users, emotion_logs tables)             │
│  • Supabase Auth (login, signup, JWT sessions)                  │
│  • Supabase Storage (private image buckets per user)            │
│  • Row Level Security (data isolation policies)                 │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 Component Responsibilities

| Component | Responsibility |
|-----------|---------------|
| **Streamlit Frontend** | UI rendering, user session management, image capture, API orchestration, chart display |
| **FastAPI Backend** | Image preprocessing, face detection, DeepFace emotion inference, JSON response |
| **Supabase Auth** | User registration, login, password reset, session management |
| **Supabase Database** | Structured storage of user profiles and emotion logs |
| **Supabase Storage** | Secure binary storage of uploaded emotion photos |
| **DeepFace Models** | Pre-trained emotion classification (angry, disgust, fear, happy, sad, surprise, neutral) |

---

## 6. Database Schema

### 6.1 Tables

#### Table: `profiles`
Extends Supabase `auth.users` with role information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PK, FK → auth.users.id | User identifier |
| `email` | TEXT | UNIQUE, NOT NULL | User email |
| `username` | TEXT | UNIQUE, NOT NULL | Display username |
| `role` | TEXT | DEFAULT 'user', CHECK IN ('user','admin') | Access role |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Account creation time |

#### Table: `emotion_logs`
Stores one row per analyzed image/face session.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | DEFAULT gen_random_uuid(), PK | Log entry ID |
| `user_id` | UUID | FK → profiles(id), NOT NULL | Owner of the log |
| `image_url` | TEXT | NOT NULL | Path in Supabase Storage |
| `storage_bucket` | TEXT | DEFAULT 'emotion-photos' | Storage bucket name |
| `dominant_emotion` | TEXT | NOT NULL | e.g., 'happy' |
| `confidence` | FLOAT | NOT NULL | 0–100 percentage |
| `all_emotions` | JSONB | Nullable | Full emotion score distribution |
| `face_count` | INTEGER | DEFAULT 1 | Number of faces detected |
| `created_at` | TIMESTAMPTZ | DEFAULT NOW() | Analysis timestamp |

#### Indexes
- `idx_emotion_logs_user_id` on `(user_id)`
- `idx_emotion_logs_created_at` on `(created_at DESC)`

### 6.2 Row Level Security (RLS) Policies

| Policy Name | Table | Operation | Condition |
|-------------|-------|-----------|-----------|
| `users_view_own_profile` | profiles | SELECT | `auth.uid() = id` |
| `admins_view_all_profiles` | profiles | SELECT | `EXISTS (admin check)` |
| `users_view_own_logs` | emotion_logs | SELECT | `auth.uid() = user_id` |
| `users_insert_own_logs` | emotion_logs | INSERT | `auth.uid() = user_id` |
| `users_delete_own_logs` | emotion_logs | DELETE | `auth.uid() = user_id` |
| `admins_view_all_logs` | emotion_logs | SELECT | `EXISTS (admin check)` |

---

## 7. API Specifications

### 7.1 DeepFace Emotion API (FastAPI on Hugging Face)

**Base URL:** `https://yourspace.hf.space`

#### POST /analyze
Analyze emotion in an uploaded image.

**Request:**
- `file`: multipart/form-data image (JPEG/PNG)

**Response (200 OK):**
```json
{
  "success": true,
  "faces": [
    {
      "face_id": 0,
      "bounding_box": {"x": 120, "y": 80, "w": 200, "h": 200},
      "dominant_emotion": "happy",
      "confidence": 87.4,
      "all_emotions": {
        "angry": 2.1,
        "disgust": 0.5,
        "fear": 1.2,
        "happy": 87.4,
        "sad": 3.1,
        "surprise": 4.8,
        "neutral": 0.9
      }
    }
  ],
  "face_count": 1,
  "processing_time_ms": 1850
}
```

**Response (400 Bad Request):**
```json
{
  "success": false,
  "error": "No face detected in image"
}
```

---

## 8. User Interface Requirements

### 8.1 Screen Inventory

| Screen | Access | Description |
|--------|--------|-------------|
| Landing Page | Public | App description, login/signup links |
| Login Page | Public | Email/password authentication |
| Signup Page | Public | New user registration |
| User Dashboard | Authenticated | Quick stats, take photo button, recent history |
| Camera Capture | Authenticated | Webcam interface, capture button, result preview |
| Result View | Authenticated | Annotated image, emotion score, save confirmation |
| Personal History | Authenticated | List of past analyses with thumbnails |
| Personal Analytics | Authenticated | Charts: emotion distribution, timeline |
| Admin Dashboard | Admin only | Global stats, all users table, system overview |
| Admin Logs | Admin only | All emotion logs across users |

### 8.2 Responsive Design Rules
- Single-column layout on screens < 768px
- Camera input full-width on mobile
- Touch targets minimum 44px × 44px
- Font size minimum 16px on mobile
- Images scale with `max-width: 100%`

---

## 9. Deployment Plan

### 9.1 Phase 1: Supabase Setup
1. Create Supabase project
2. Execute SQL schema (profiles, emotion_logs, RLS policies)
3. Create private Storage bucket `emotion-photos`
4. Configure Auth email templates

### 9.2 Phase 2: DeepFace API Deployment
1. Create Hugging Face Space (SDK: Docker or Streamlit)
2. Add `requirements.txt` (fastapi, uvicorn, deepface, opencv-python)
3. Deploy `main.py` with `/analyze` endpoint
4. Test first inference (model download will occur)

### 9.3 Phase 3: Frontend Deployment
1. Create GitHub repository with Streamlit code
2. Connect to Streamlit Cloud
3. Add secrets: `SUPABASE_URL`, `SUPABASE_KEY`, `DEEPFACE_API_URL`
4. Deploy and test on mobile/desktop

### 9.4 Phase 4: Admin Setup
1. Create admin account via signup
2. Manually update `profiles.role = 'admin'` in Supabase Table Editor
3. Verify admin pages are accessible

---

## 10. Constraints and Limitations

| Constraint | Impact | Mitigation |
|------------|--------|------------|
| Supabase free tier: 500 MB DB | Limited log history | Index old logs, store only metadata in DB |
| Supabase free storage: 1 GB | Limited photo count | Compress images, encourage users to download important photos |
| Hugging Face free tier: CPU only, spins down | First request slow (~30s) | Acceptable for portfolio; show loading spinner |
| Streamlit Cloud: No persistent file system | Cannot save files locally | All data stored in Supabase |
| No continuous video | Snapshots only | Meets MVP requirements; video streaming can be Phase 2 |

---

## 11. Future Enhancements (Post-MVP)

- Real-time video stream using `streamlit-webrtc`
- Custom-trained emotion model instead of DeepFace
- Email notifications for weekly emotion reports
- Export history to PDF
- Dark mode theme
- Multi-language support

---

## 12. Approval

| Role | Name | Signature | Date |
|------|------|-----------|------|
| Product Owner | | | |
| Lead Developer | | | |
| QA Lead | | | |

---

**End of SRS Document**

*To convert this document to PDF: Open in any Markdown editor (Typora, VS Code with Markdown PDF extension, or online converter) and export as PDF.*