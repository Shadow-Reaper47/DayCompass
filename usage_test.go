package main

import (
	"encoding/json"
	"maps"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestDesktopSettings(t *testing.T) {
	var msg struct {
		preferences
		Type string
	}
	if err := json.Unmarshal([]byte(`{"type":"settings","widget":true,"hotkey":"l"}`), &msg); err != nil {
		t.Fatal(err)
	}
	if msg.Type != "settings" || !msg.Widget || msg.Usage || msg.Startup || hotkey(msg.Hotkey) != "L" {
		t.Fatalf("unexpected native options %+v", msg)
	}
	for _, invalid := range []string{"", "1", "!", "é", "LC", "Ctrl+Alt+P"} {
		if hotkey(invalid) != "" {
			t.Fatalf("accepted %q as a hotkey", invalid)
		}
	}
}

func TestLocalUsage(t *testing.T) {
	now := time.Date(2026, 3, 8, 23, 59, 55, 0, time.FixedZone("local", 5*3600))
	dir := t.TempDir()
	path := filepath.Join(dir, "usage.json")
	u := usageToday{folder: dir}
	if !u.resetIfNeeded(now) {
		t.Fatal("first run did not initialize today's totals")
	}
	u.Seconds["app1"] = 45
	u.Seconds["app2"] = 105
	if !maps.Equal(u.minutes(), map[string]int{"app2": 1}) {
		t.Fatal("expected whole minutes")
	}
	if err := saveJSON(path, u); err != nil {
		t.Fatal(err)
	}
	b, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if strings.Contains(string(b), dir) {
		t.Fatal("local path was included")
	}
	var restored usageToday
	if err := json.Unmarshal(b, &restored); err != nil {
		t.Fatal(err)
	}
	if restored.resetIfNeeded(now) || !maps.Equal(restored.Seconds, u.Seconds) {
		t.Fatal("same day totals were lost")
	}
	if !restored.resetIfNeeded(now.Add(5*time.Second)) || len(restored.Seconds) > 0 {
		t.Fatal("midnight did not clear totals")
	}
	if err := saveJSON(path, restored); err != nil {
		t.Fatal(err)
	}
	b, err = os.ReadFile(path)
	if err != nil || strings.Contains(string(b), "app1") {
		t.Fatal("superseded usage retained")
	}
}
