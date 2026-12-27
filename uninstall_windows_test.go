package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestRemovalModes(t *testing.T) {
	base := t.TempDir()
	folder := filepath.Join(base, "Programs", "DayCompass")
	if err := os.MkdirAll(folder, 0700); err != nil {
		t.Fatal(err)
	}
	app, helper := filepath.Join(folder, "DayCompass.exe"), filepath.Join(folder, "Uninstall.exe")
	registered := `"` + helper + `"`
	if removalMode(app, base, registered) != "repair" {
		t.Fatal("missing helper")
	}
	if err := os.WriteFile(helper, nil, 0600); err != nil {
		t.Fatal(err)
	}
	if removalMode(app, base, registered) != "installed" {
		t.Fatal("unrecognized installation")
	}
	if removalMode(app, base, registered+" /S") != "repair" {
		t.Fatal("unexpected registry arguments")
	}
	if removalMode(filepath.Join(base, "Downloads", "DayCompass.exe"), base, registered) != "portable" {
		t.Fatal("portable copy treated as installed")
	}
}
