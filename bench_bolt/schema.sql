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

-- The trim character list matches Python str.strip() whitespace.
-- Reject NUL in bounded fields because SQLite length() stops at the first NUL.
-- Keep the INSERT and UPDATE validation rules in sync.
CREATE TRIGGER IF NOT EXISTS validate_inquiry_text_insert
BEFORE INSERT ON inquiries
BEGIN
    SELECT RAISE(ABORT, 'Invalid rider_label')
    WHERE typeof(NEW.rider_label) <> 'text'
       OR trim(NEW.rider_label, char(9, 10, 11, 12, 13, 28, 29, 30, 31, 32,
                                    133, 160, 5760, 8192, 8193, 8194, 8195,
                                    8196, 8197, 8198, 8199, 8200, 8201, 8202,
                                    8232, 8233, 8239, 8287, 12288)) = '';

    SELECT RAISE(ABORT, 'Invalid problem_description')
    WHERE typeof(NEW.problem_description) <> 'text'
       OR trim(NEW.problem_description, char(9, 10, 11, 12, 13, 28, 29, 30, 31, 32,
                                             133, 160, 5760, 8192, 8193, 8194, 8195,
                                             8196, 8197, 8198, 8199, 8200, 8201, 8202,
                                             8232, 8233, 8239, 8287, 12288)) = ''
       OR instr(NEW.problem_description, char(0)) > 0
       OR length(NEW.problem_description) > 240;

    SELECT RAISE(ABORT, 'Invalid preferred_day')
    WHERE NEW.preferred_day IS NOT NULL
      AND (typeof(NEW.preferred_day) <> 'text'
           OR instr(NEW.preferred_day, char(0)) > 0
           OR length(NEW.preferred_day) > 40);
END;

CREATE TRIGGER IF NOT EXISTS validate_inquiry_text_update
BEFORE UPDATE OF rider_label, problem_description, preferred_day ON inquiries
BEGIN
    SELECT RAISE(ABORT, 'Invalid rider_label')
    WHERE typeof(NEW.rider_label) <> 'text'
       OR trim(NEW.rider_label, char(9, 10, 11, 12, 13, 28, 29, 30, 31, 32,
                                    133, 160, 5760, 8192, 8193, 8194, 8195,
                                    8196, 8197, 8198, 8199, 8200, 8201, 8202,
                                    8232, 8233, 8239, 8287, 12288)) = '';

    SELECT RAISE(ABORT, 'Invalid problem_description')
    WHERE typeof(NEW.problem_description) <> 'text'
       OR trim(NEW.problem_description, char(9, 10, 11, 12, 13, 28, 29, 30, 31, 32,
                                             133, 160, 5760, 8192, 8193, 8194, 8195,
                                             8196, 8197, 8198, 8199, 8200, 8201, 8202,
                                             8232, 8233, 8239, 8287, 12288)) = ''
       OR instr(NEW.problem_description, char(0)) > 0
       OR length(NEW.problem_description) > 240;

    SELECT RAISE(ABORT, 'Invalid preferred_day')
    WHERE NEW.preferred_day IS NOT NULL
      AND (typeof(NEW.preferred_day) <> 'text'
           OR instr(NEW.preferred_day, char(0)) > 0
           OR length(NEW.preferred_day) > 40);
END;
