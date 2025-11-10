<file_path>
monitoring/dev_plan.md
</file_path>

<edit_description>
Create a development plan based on the PRD
</edit_description>

```
# Development Plan for AI Proctoring System

## Overview

This document outlines the revised development plan for the AI Proctoring System. All detection results, session events, and actions will be sent to an external webhook API instead of being stored in a local database.

---

## Milestones and Deliverables

### **Phase 1: Architecture and Queue Design (Week 1–2)**

#### Deliverables:
- Redis queue definitions:
  - `proctor.frames`
  - `proctor.actions`
- API scaffolding with FastAPI:
  - Endpoints for exam and session management.
  - Endpoint for receiving frames and enqueuing them into Redis.
- Webhook configuration for external event delivery.

#### Tasks:
1. Set up Redis queues for frame and action processing.
2. Create API project structure with FastAPI.
3. Implement endpoints for exams and sessions.
4. Implement endpoint for receiving frames and enqueueing into Redis.
5. Configure webhook URL for external event delivery.

---

### **Phase 2: Detection Pipeline Development (Week 3–4)**

#### Deliverables:
- Worker service for frame processing.
- Integration with OpenCV/MediaPipe for:
  - Face detection.
  - Head pose estimation.
  - Eye closure detection.
  - Object detection (basic heuristic).
- Redis consumer group for balanced frame processing.
- Webhook event sender for detection results and actions.

#### Tasks:
1. Develop worker service to consume frames from Redis.
2. Integrate OpenCV/MediaPipe for detection capabilities.
3. Implement detection logic for:
   - No face/absent.
   - Multiple faces.
   - Frequent looking away.
   - Prolonged eyes closed.
   - Phone/object detection.
4. Send detection results and actions to the external webhook API (HTTP POST).
5. Write unit tests for detection algorithms and webhook delivery.

---

### **Phase 3: Policy and Actions Implementation (Week 5)**

#### Deliverables:
- Real-time warning system:
  - Soft warnings (visual/audio feedback).
  - Hard warnings (event notification).
  - Auto-terminate logic.
- Policy configuration for exams.

#### Tasks:
1. Implement policy-based actions in worker service.
2. Integrate Redis actions stream for real-time feedback.
3. Update API to support policy configuration and frame enqueueing into Redis queues.
4. Send all warnings, actions, and terminations to the external webhook API.

---

### **Phase 4: Testing and Quality Assurance (Week 6)**

#### Deliverables:
- End-to-end tests for the entire system.
- Performance benchmarks:
  - Detection-to-warning latency.
  - Worker throughput (FPS).
- Reliability tests for Redis-to-webhook pipeline.
- Mock webhook for local development/testing.

#### Tasks:
1. Write integration tests for API, worker services, and webhook delivery.
2. Conduct performance testing under various loads.
3. Test edge cases (e.g., poor lighting, multiple faces).
4. Fix bugs and optimize performance.

---

### **Phase 5: Deployment and Documentation (Week 7)**

#### Deliverables:
- Docker Compose setup for local development.
- Cloud infrastructure setup for production.
- Deployment scripts and CI/CD pipeline.
- Developer and user documentation.

#### Tasks:
1. Create Docker Compose file for API, workers, and Redis.
2. Set up cloud infrastructure (e.g., AWS, GCP, or Azure).
3. Write deployment scripts and configure CI/CD.
4. Document API endpoints, worker setup, webhook integration, and usage instructions.

---

## Risk Management

| Risk                           | Impact | Mitigation                                                      |
| ------------------------------ | ------ | --------------------------------------------------------------- |
| False positives in detection   | Medium | Calibrate thresholds, use multi-frame smoothing                 |
| Redis queue overload           | High   | Implement max stream length and scalable worker pools           |
| Privacy concerns               | High   | Provide transparency, anonymization, and limited data retention |
| Poor lighting / camera quality | Medium | Use adaptive thresholds, pre-test hardware                      |
| Webhook downtime               | High   | Implement retries, queue buffering, and alerting                |

---

## Success Metrics

- ≥ 95% accuracy in face presence detection under standard lighting.
- < 1s average delay between detection and client feedback.
- Zero data loss in Redis-to-webhook pipeline.
- 100% delivery rate to external webhook (with retries).

---

## Next Steps

1. Finalize Redis queue and webhook integration contract.
2. Assign tasks to team members.
3. Begin implementation of Phase 1 deliverables.
4. Schedule weekly progress reviews.

```