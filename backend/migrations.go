package main

import (
	"crypto/sha256"
	"embed"
	"fmt"
	"gorm.io/gorm"
	"strings"
)

//go:embed migrations/*.sql
var migrations embed.FS

// schema.sql and sessions.sql form the existing baseline. Only forward deltas
// belong here. The transaction lock also serializes simultaneous API startups.
func migrate(db *gorm.DB) error {
	entries, err := migrations.ReadDir("migrations")
	if err != nil {
		return err
	}
	return db.Transaction(func(tx *gorm.DB) error {
		if err := tx.Exec("SELECT pg_advisory_xact_lock(681738522)").Error; err != nil {
			return err
		}
		if err := tx.Exec("CREATE TABLE IF NOT EXISTS schema_migrations(version text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())").Error; err != nil {
			return err
		}
		var history []struct{ Version, Checksum string }
		if err := tx.Raw("SELECT version,checksum FROM schema_migrations ORDER BY version").Scan(&history).Error; err != nil {
			return err
		}
		if len(history) > len(entries) {
			return fmt.Errorf("database is newer than this API")
		}
		for i, e := range entries {
			raw, err := migrations.ReadFile("migrations/" + e.Name())
			if err != nil {
				return err
			}
			sql := strings.ReplaceAll(string(raw), "\r\n", "\n")
			sum := fmt.Sprintf("%x", sha256.Sum256([]byte(sql)))
			if i < len(history) {
				if history[i].Version != e.Name() || history[i].Checksum != sum {
					return fmt.Errorf("migration history mismatch at %s", e.Name())
				}
				continue
			}
			if err = tx.Exec(sql).Error; err != nil {
				return fmt.Errorf("%s: %w", e.Name(), err)
			}
			if err = tx.Exec("INSERT INTO schema_migrations(version,checksum) VALUES(?,?)", e.Name(), sum).Error; err != nil {
				return err
			}
		}
		return nil
	})
}
