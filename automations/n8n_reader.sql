-- The read-only database user for the weekly email in n8n.
--
-- Run this in DBeaver as postgres, on the database dogovor_dev.
-- Copy it into a new SQL script there, and set the password only in that copy.
-- Never save a real password in this file, because the file is in Git.


-- Part 1: create the user. Run it once.
-- Replace replace-me with your own password first.

CREATE USER n8n_reader PASSWORD 'replace-me';


-- Part 2: allow connecting, and reading only these columns. It can run again.
-- Run it again when the tables were created again, for example after a migration downgrade.

GRANT CONNECT ON DATABASE dogovor_dev TO n8n_reader;
GRANT USAGE ON SCHEMA public TO n8n_reader;
GRANT SELECT (id, name, email) ON users TO n8n_reader;
GRANT SELECT (id, user_id, name) ON clients TO n8n_reader;
GRANT SELECT (id, client_id, name) ON projects TO n8n_reader;
GRANT SELECT (id, project_id, title, status, priority, due_date) ON requests TO n8n_reader;
