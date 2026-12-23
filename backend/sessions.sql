CREATE TABLE web_session (
 token text PRIMARY KEY,
 user_id bigint NOT NULL REFERENCES store_user(id),
 auth_stamp timestamptz NOT NULL,
 expires_at timestamptz NOT NULL,
 confirmation jsonb,
 confirmed_until timestamptz,
 confirmation_key text
);
CREATE INDEX web_session_expiry ON web_session(expires_at);
