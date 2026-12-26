package main

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"runtime"
	"testing"
	"time"

	"github.com/lxn/win"
	"golang.org/x/sys/windows"
)

// A message-only window gives timers and shortcuts an owner without showing
// the planner or loading a real profile.
func testDesktop(t *testing.T) *desktop {
	t.Helper()
	runtime.LockOSThread()
	t.Cleanup(runtime.UnlockOSThread)
	d := &desktop{}
	d.window = win.CreateWindowEx(0, utf16("STATIC"), nil, 0, 0, 0, 0, 0, win.HWND_MESSAGE, 0, win.GetModuleHandle(nil), nil)
	if d.window == 0 {
		t.Fatal("could not create test window")
	}
	t.Cleanup(func() {
		d.changeHotkey("")
		win.DestroyWindow(d.window)
	})
	return d
}

func TestUsageCleanupOnRestart(t *testing.T) {
	d := testDesktop(t)
	dir := t.TempDir()
	if err := saveJSON(filepath.Join(dir, "desktop.json"), preferences{}); err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(dir, "usage.json")
	for _, name := range []string{path, path + ".tmp"} {
		if err := os.WriteFile(name, []byte("old totals"), 0600); err != nil {
			t.Fatal(err)
		}
	}
	d.loadSettings(dir)
	for _, name := range []string{path, path + ".tmp"} {
		if _, err := os.Stat(name); !os.IsNotExist(err) {
			t.Errorf("disabled tracking left %s behind", name)
		}
	}
}

func TestUsageOptOut(t *testing.T) {
	d := testDesktop(t)
	d.folder = t.TempDir()
	d.apply(preferences{Usage: true})
	if d.warning != "" || !d.Usage || d.Seconds == nil {
		t.Fatalf("tracking did not start: %s", d.warning)
	}
	d.Seconds["example"] = 90
	d.saveUsage()
	if _, err := os.Stat(d.usagePath()); err != nil {
		t.Fatal(err)
	}
	d.apply(preferences{})
	// A timer message that was already queued must not resume tracking.
	d.windowProc(d.window, win.WM_TIMER, usageTimer, 0)
	d.saveUsage()
	if d.Usage || d.Seconds != nil || d.warning != "" {
		t.Fatalf("sampling remained active: %+v, %s", d.usageToday, d.warning)
	}
	if _, err := os.Stat(d.usagePath()); !os.IsNotExist(err) {
		t.Fatal("usage data survived opt-out")
	}
}

func TestInvalidUsageDoesNotRestorePartialData(t *testing.T) {
	d := testDesktop(t)
	dir := t.TempDir()
	if err := saveJSON(filepath.Join(dir, "desktop.json"), preferences{Usage: true}); err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(dir, "usage.json")
	data := `{"Day":"` + time.Now().Format(time.DateOnly) + `","Seconds":{"app":60,"bad":"oops"}}`
	if err := os.WriteFile(path, []byte(data), 0600); err != nil {
		t.Fatal(err)
	}
	d.loadSettings(dir)
	if !d.Usage || d.Seconds == nil || len(d.Seconds) != 0 {
		t.Fatalf("invalid usage data loaded: %+v", d.usageToday)
	}
}

func TestUsageRolloverBeforeExit(t *testing.T) {
	d := &desktop{}
	d.folder, d.Usage = t.TempDir(), true
	d.resetIfNeeded(time.Now().AddDate(0, 0, -1))
	d.Seconds["app"] = 180
	d.saveUsage()
	var saved usageToday
	b, err := os.ReadFile(d.usagePath())
	if err != nil {
		t.Fatal(err)
	}
	if err := json.Unmarshal(b, &saved); err != nil || saved.Day != time.Now().Format(time.DateOnly) || len(saved.Seconds) != 0 {
		t.Fatalf("stale usage persisted: %s, %v", b, err)
	}
}

func TestMinimizeCancelsVoice(t *testing.T) {
	d := testDesktop(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	result := make(chan speechResult, 1)
	d.speechSession = speechSession{cancel, result}
	const sizeMinimized = 1
	d.windowProc(d.window, win.WM_SIZE, sizeMinimized, 0)
	if ctx.Err() != context.Canceled || d.result != nil {
		t.Fatal("speech still active while minimized")
	}
	result <- speechResult{"voice", "late transcript"}
	d.finishVoice()
	if len(result) != 1 {
		t.Fatal("cancelled transcript was consumed")
	}
}

func TestHotkeyConflict(t *testing.T) {
	first, second := testDesktop(t), testDesktop(t)
	if !first.changeHotkey("J") || !second.changeHotkey("K") {
		t.Skip("test shortcuts already in use")
	}
	if second.changeHotkey("J") || second.Hotkey != "K" || first.changeHotkey("K") {
		t.Fatal("shortcut conflict did not preserve both registrations")
	}
	if !first.changeHotkey("") || !second.changeHotkey("J") || !first.changeHotkey("K") {
		t.Fatal("released shortcut could not be reused")
	}
}

func TestTrayLaunchOpenDuringStartup(t *testing.T) {
	d := testDesktop(t)
	d.windowProc(d.window, openEvent, 0, 0)
	if !d.openRequested {
		t.Fatal("second instance's open request lost during initialization")
	}
}

func TestTrayText(t *testing.T) {
	for input, want := range map[string]string{
		"ab\x00c": "abc",
		"abc😀":    "abc",
		"ab😀":     "ab😀",
		"abcde":   "abcd",
		"":        "",
	} {
		buf := [5]uint16{1, 1, 1, 1, 1}
		copyTrayText(buf[:], input)
		if got := windows.UTF16ToString(buf[:]); got != want {
			t.Errorf("copyTrayText(%q) = %q, want %q", input, got, want)
		}
	}
}
