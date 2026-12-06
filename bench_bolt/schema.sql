CREATE TABLE IF NOT EXISTS inquiries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rider_label TEXT NOT NULL,
    bike_type TEXT NOT NULL CHECK (bike_type IN ('city', 'road', 'other')),
    problem_description TEXT NOT NULL,
    preferred_day TEXT,
    status TEXT NOT NULL DEFAULT 'Pending review'
        CHECK (status IN ('Pending review', 'Accepted', 'Declined', 'Completed'))
);
