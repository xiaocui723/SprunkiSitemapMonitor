CREATE TABLE IF NOT EXISTS game_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT UNIQUE NOT NULL,
    name TEXT,
    cover TEXT,  -- base64 encoded image
    src_url TEXT,
    description TEXT
);
