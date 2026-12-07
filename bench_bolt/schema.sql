CREATE TABLE IF NOT EXISTS inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rider_label TEXT NOT NULL,
    bike_type TEXT NOT NULL CHECK (bike_type IN ('city', 'road', 'other')),
    problem_description TEXT NOT NULL,
    preferred_day TEXT,
    status TEXT NOT NULL DEFAULT 'Pending review'
        CHECK (status IN ('Pending review', 'Accepted', 'Declined', 'Completed')),
    needs_follow_up INTEGER NOT NULL DEFAULT 0 CHECK (needs_follow_up IN (0, 1))
);

CREATE TABLE IF NOT EXISTS coordinator_login_limit (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    expires_at INTEGER NOT NULL,
    attempts INTEGER NOT NULL
);
