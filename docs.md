# Product Requirements Document (PRD)

**Product Name:** AI Proctoring System (with Redis Processing & Postgres Storage)

**Version:** Draft v1.0
**Owner:** <Your name>
**Date:** <Insert date>

---

## 1. Overview

The AI Proctoring System is designed to monitor students during remote exams using webcam-based behavior detection. It will detect and flag potentially suspicious activities such as absence from camera, multiple faces, looking away, eye closure, and use of mobile devices. The system should provide real-time warnings, log all incidents in a Postgres database, and process all video analysis tasks asynchronously via Redis.

---

## 2. Goals

* Ensure integrity of remote exams through AI-powered proctoring.
* Provide reliable, low-latency detection of suspicious activities.
* Maintain robust data storage and auditing using Postgres.
* Offload all real-time computation from the main API using Redis-based workers.
* Enable administrators to review incidents and enforce exam policies.

---

## 3. Key Features

### 3.1 Detection Capabilities

* **No Face / Absent:** Detect when no face is visible for a sustained duration.
* **Multiple Faces:** Identify presence of more than one face in the frame.
* **Frequent Looking Away:** Use head pose estimation to detect when the student’s gaze deviates significantly from the screen.
* **Prolonged Eyes Closed:** Detect extended eye closure (possible sleeping or occlusion).
* **Phone / Object Detection:** Heuristic or ML-based detection of phone-like objects or large motion near the face.

### 3.2 Policy-Based Actions

Each detection triggers configurable actions:

* **Soft Warning:** On-screen and audio feedback to student.
* **Hard Warning:** Logged event and possible escalation.
* **Auto Terminate:** Ends the exam if repeated violations occur.

---

## 4. System Architecture

### 4.1 Components

1. **Client (Exam Interface):** Captures webcam feed and sends frames to the backend via Redis.
2. **Redis Processing Layer:** Handles all real-time AI analysis and event logic.
3. **Worker Services:** Consume frames from Redis, process them using OpenCV/MediaPipe, and record detections.
4. **API Layer (FastAPI):** Exposes endpoints for session creation, monitoring, and result retrieval.
5. **Postgres Database:** Stores exams, sessions, detection logs, and policy actions.
6. **Admin Dashboard (Future Scope):** Allows instructors to view live statuses and review incidents.

### 4.2 Data Flow

1. Client captures and sends webcam frames → Redis stream.
2. Worker consumes frame → performs detection → stores result in Postgres.
3. Worker may trigger warning → sends message back to client via Redis stream.
4. Admin/API retrieves session summary or event timeline from Postgres.

---

## 5. Functional Requirements

### 5.1 Exam Session Management

* Create and manage exam sessions.
* Link sessions to users and exam metadata.
* Track session status: *active*, *completed*, *terminated*.

### 5.2 Detection & Policy

* Process webcam frames and detect violations.
* Apply exam-specific thresholds and policies.
* Support configurable time and sensitivity thresholds.
* Trigger soft/hard warnings automatically.

### 5.3 Data Persistence

* Store all detections, including timestamps, severity, and metrics.
* Maintain event history for auditing.
* Store optional snapshots (if permitted by policy).

### 5.4 Real-Time Feedback

* Provide low-latency warning feedback via Redis actions.
* Show visual/audio cues for soft warnings on the client.

### 5.5 Reporting & Review

* Generate timeline of detections and actions per session.
* Summarize activity levels and risk scores.
* Export or integrate with external reporting systems.

---

## 6. Non-Functional Requirements

### 6.1 Performance

* End-to-end detection-to-warning latency ≤ 500ms on average.
* Workers handle at least 15 FPS per stream in real time.

### 6.2 Scalability

* Redis Streams enable horizontal scaling of worker nodes.
* API and workers are stateless and deployable in containers.

### 6.3 Reliability

* Redis consumers must acknowledge only after successful Postgres writes.
* Failed frames remain pending until reprocessed.

### 6.4 Security & Privacy

* Store minimal PII (no full video retention unless necessary).
* Encrypt stored images and redact non-primary faces.
* Use short-lived signed URLs for any media access.

### 6.5 Compliance

* Align with institutional data retention and privacy policies.
* Include opt-in consent for video analysis.

---

## 7. Data Model Summary

### Core Entities

* **User**: Identity of the examinee.
* **Exam**: Metadata and proctoring policy.
* **Session**: Live exam instance per user.
* **Detection**: Recorded event with metrics.
* **Policy Action**: Triggered action per rule violation.

---

## 8. Redis Integration

* **Streams:**

  * `proctor.frames`: Raw webcam frames and metadata.
  * `proctor.actions`: Server-issued commands to the client.
* **Consumer Groups:** Each worker belongs to a consumer group for balanced load.
* **Processing Logic:** Workers dequeue frames, run analysis, and enqueue warnings/actions.

---

## 9. API Requirements

### Endpoints

* **POST /v1/exams** — Create an exam and define its policy.
* **POST /v1/sessions** — Start an exam session.
* **GET /v1/sessions/{id}/timeline** — Retrieve all detections and actions.
* **GET /v1/sessions/{id}/summary** — View aggregated session summary.
* **WS /v1/sessions/{id}/stream** — Real-time feed of warnings and detections.

---

## 10. User Experience

### For Students:

* Seamless integration with exam platform.
* Transparent indication when warnings occur.
* Privacy notice and consent before camera activation.

### For Instructors:

* Dashboard to view session activity in real time.
* Ability to review flagged events and session history.

---

## 11. Success Metrics

* ≥ 95% accuracy in face presence detection under standard lighting.
* < 1s average delay between detection and client feedback.
* Zero data loss in Redis-to-Postgres pipeline.

---

## 12. Future Enhancements

* Add ML-based object detector for improved phone detection.
* Enable live invigilator dashboard.
* Implement adaptive thresholds using calibration.
* Add support for emotion analysis and anomaly scoring.

---

## 13. Open Questions

* Should we retain snapshots beyond 30 days for audit?
* How to handle multiple camera setups (e.g., front + side view)?
* Do we anonymize or hash user IDs before storage?

---

## 14. Timeline (Proposed)

| Phase    | Duration              | Deliverable                                      |
| -------- | --------------------- | ------------------------------------------------ |
| Week 1–2 | Architecture + Schema | Postgres + Redis setup, API scaffolding          |
| Week 3–4 | Detection pipeline    | Worker service with OpenCV/MediaPipe integration |
| Week 5   | Policy & Actions      | Real-time warnings, DB logging                   |
| Week 6   | Testing & QA          | End-to-end reliability tests                     |
| Week 7   | Deployment            | Docker Compose + cloud infra setup               |

---

## 15. Risks & Mitigations

| Risk                           | Impact | Mitigation                                                      |
| ------------------------------ | ------ | --------------------------------------------------------------- |
| False positives in detection   | Medium | Calibrate thresholds, use multi-frame smoothing                 |
| Redis queue overload           | High   | Implement max stream length and scalable worker pools           |
| Privacy concerns               | High   | Provide transparency, anonymization, and limited data retention |
| Poor lighting / camera quality | Medium | Use adaptive thresholds, pre-test hardware                      |

---

## 16. Approval & Next Steps

* Finalize schema and Redis integration contract.
* Assign Copilot to generate scaffolding for API and worker services.
* Confirm infrastructure and deployment strategy.
* Move into implementation phase upon approval.
