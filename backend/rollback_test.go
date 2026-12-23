package main

import (
	"gorm.io/gorm"
	"testing"
)

// Faults live only in the random test schema. Use a committed snapshot
// from a separate query after each real Gin request has finished.
func verifyRollback(t *testing.T, db *gorm.DB, c *client, payload string) {
	t.Helper()
	snapshot := func() string {
		var state string
		check(db.Raw(`SELECT jsonb_build_array(
 (SELECT jsonb_agg(p ORDER BY id) FROM product p),
 (SELECT jsonb_agg(o ORDER BY id) FROM sales_order o),
 (SELECT jsonb_agg(i ORDER BY id) FROM sales_order_item i),
 (SELECT jsonb_agg(c ORDER BY id) FROM cart_item c),
 (SELECT jsonb_agg(s ORDER BY user_id,token) FROM web_session s)
 )::text`).Scan(&state).Error)
		return state
	}
	check(db.Exec(`CREATE FUNCTION reject_test_write() RETURNS trigger LANGUAGE plpgsql AS $$
 BEGIN RAISE EXCEPTION 'intentional checkout failure'; END $$`).Error)
	for _, f := range []struct{ event, table string }{{"INSERT", "sales_order_item"}, {"UPDATE", "product"}, {"DELETE", "cart_item"}} {
		before := snapshot()
		check(db.Exec("CREATE TRIGGER fail_write AFTER " + f.event + " ON " + f.table + " FOR EACH ROW EXECUTE FUNCTION reject_test_write()").Error)
		response := c.call("/orders", payload, 500)
		check(db.Exec("DROP TRIGGER fail_write ON " + f.table).Error)
		if response["error"] != "服务暂时不可用" || before != snapshot() {
			t.Fatal("partial write or leaked internal error", f.table)
		}
	}
}
