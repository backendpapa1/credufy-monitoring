<file_path>
monitoring/database_schema.sql
</file_path>

<edit_description>
Define the Postgres database schema for core entities (User, Exam, Session, Detection, Policy Action).
</edit_description>

-- Postgres Database Schema for AI Proctoring System

-- Table: users
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: exams
CREATE TABLE exams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    policy JSONB NOT NULL, -- Stores exam-specific proctoring policies
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: sessions
CREATE TABLE sessions (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exam_id INT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    status VARCHAR(20) DEFAULT 'active', -- Possible values: active, completed, terminated
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP
);

-- Table: detections
CREATE TABLE detections (
    id SERIAL PRIMARY KEY,
    session_id INT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL, -- e.g., no_face, multiple_faces, looking_away, eyes_closed, phone_detected
    severity VARCHAR(20) NOT NULL, -- e.g., low, medium, high
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB -- Additional details about the detection
);

-- Table: policy_actions
CREATE TABLE policy_actions (
    id SERIAL PRIMARY KEY,
    detection_id INT NOT NULL REFERENCES detections(id) ON DELETE CASCADE,
    action VARCHAR(50) NOT NULL, -- e.g., soft_warning, hard_warning, auto_terminate
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT -- Optional notes about the action
);

-- Indexes for performance optimization
CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_exam_id ON sessions(exam_id);
CREATE INDEX idx_detections_session_id ON detections(session_id);
CREATE INDEX idx_policy_actions_detection_id ON policy_actions(detection_id);