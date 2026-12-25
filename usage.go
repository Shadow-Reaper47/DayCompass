package main

import (
	"encoding/json"
	"os"
	"strings"
	"time"
)

type preferences struct {
	Startup bool   `json:"startup"`
	Widget  bool   `json:"widget"`
	Hotkey  string `json:"hotkey"`
	Usage   bool   `json:"usage"`
}

func hotkey(s string) string {
	s = strings.ToUpper(strings.TrimSpace(s))
	if len(s) != 1 || s[0] < 'A' || s[0] > 'Z' {
		return ""
	}
	return s
}

// Retain only the current local day's aggregate seconds. No event history,
// window titles, process paths, websites or input events are persisted.
type usageToday struct {
	Day     string
	Seconds map[string]int
	folder  string
}

func (u *usageToday) resetIfNeeded(now time.Time) bool {
	today := now.Format(time.DateOnly)
	if u.Day == today && u.Seconds != nil {
		return false
	}
	u.Day = today
	u.Seconds = make(map[string]int)
	return true
}

func (u *usageToday) minutes() map[string]int {
	result := make(map[string]int)
	for app, seconds := range u.Seconds {
		if seconds >= 60 {
			result[app] = seconds / 60
		}
	}
	return result
}

func saveJSON(path string, data any) error {
	b, err := json.Marshal(data)
	if err != nil {
		return err
	}
	tmp := path + ".tmp"
	if err = os.WriteFile(tmp, b, 0600); err != nil {
		return err
	}
	if err = os.Rename(tmp, path); err != nil {
		os.Remove(tmp)
	}
	return err
}
