CREATE INDEX IF NOT EXISTS order_no_ci_lookup ON sales_order(lower(order_no));
