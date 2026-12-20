CREATE TABLE patients (
    patient_id TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    plan       TEXT,
    city       TEXT
);

CREATE TABLE doctors (
    doctor_id TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    specialty TEXT,
    fee       REAL
);

CREATE TABLE appointments (
    appointment_id   TEXT PRIMARY KEY,
    patient_id       TEXT NOT NULL,
    doctor_id        TEXT NOT NULL,
    appointment_date TEXT NOT NULL,
    fee              REAL NOT NULL CHECK (fee > 0),
    status           TEXT NOT NULL CHECK (status IN ('scheduled', 'completed', 'cancelled', 'no_show')),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);

CREATE INDEX idx_appointments_date ON appointments(appointment_date);
CREATE INDEX idx_appointments_status_date ON appointments(status, appointment_date);
CREATE INDEX idx_appointments_doctor ON appointments(doctor_id);
