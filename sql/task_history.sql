CREATE TABLE IF NOT EXISTS task_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    task_name TEXT NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT,
    details TEXT
);
