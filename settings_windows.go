package main

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"time"
	"unsafe"

	"github.com/lxn/win"
	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

const (
	runKey        = `Software\Microsoft\Windows\CurrentVersion\Run`
	usageTimer    = 1
	sampleSeconds = 15
)

var (
	registerHotkey   = user32.NewProc("RegisterHotKey")
	unregisterHotkey = user32.NewProc("UnregisterHotKey")
	lastInput        = user32.NewProc("GetLastInputInfo")
	ticks            = windows.NewLazySystemDLL("kernel32.dll").NewProc("GetTickCount")
)

func startupCommand() string {
	path, err := os.Executable()
	if err != nil {
		return ""
	}
	return `"` + path + `" --tray`
}

func launchesAtLogin() bool {
	key, err := registry.OpenKey(registry.CURRENT_USER, runKey, registry.QUERY_VALUE)
	if err != nil {
		return false
	}
	defer key.Close()
	cmd, _, err := key.GetStringValue("DayCompass")
	return err == nil && strings.EqualFold(cmd, startupCommand())
}

func setStartup(enabled bool) error {
	key, _, err := registry.CreateKey(registry.CURRENT_USER, runKey, registry.SET_VALUE)
	if err != nil {
		return err
	}
	defer key.Close()
	if enabled {
		cmd := startupCommand()
		if cmd == "" {
			return errors.New("executable path unavailable")
		}
		return key.SetStringValue("DayCompass", cmd)
	}
	return key.DeleteValue("DayCompass")
}

func (d *desktop) changeHotkey(next string) bool {
	if next == d.Hotkey {
		return true
	}
	if next != "" {
		// Use the letter as ID so a conflict leaves the old shortcut usable.
		const ctrlAltNoRepeat = 0x4000 | 2 | 1
		letter := uintptr(next[0])
		ok, _, _ := registerHotkey.Call(uintptr(d.window), letter, ctrlAltNoRepeat, letter)
		if ok == 0 {
			return false
		}
	}
	if d.Hotkey != "" {
		unregisterHotkey.Call(uintptr(d.window), uintptr(d.Hotkey[0]))
	}
	d.Hotkey = next
	return true
}

func (d *desktop) loadSettings(folder string) {
	d.folder = folder
	var p preferences
	if b, err := os.ReadFile(filepath.Join(folder, "desktop.json")); err == nil && json.Unmarshal(b, &p) == nil {
		d.Widget = p.Widget
		d.Usage = p.Usage
		if !d.changeHotkey(hotkey(p.Hotkey)) {
			d.warning = "That Quick log shortcut is already in use. Choose another in Settings."
		}
	}
	d.Startup = launchesAtLogin()
	d.showWidget(d.Widget)
	if !d.Usage {
		// Retry cleanup after an interrupted or unsuccessful opt-out.
		d.clearUsage()
		return
	}
	var saved usageToday
	if b, err := os.ReadFile(d.usagePath()); err == nil && json.Unmarshal(b, &saved) == nil {
		d.Day, d.Seconds = saved.Day, saved.Seconds
	}
	if d.resetIfNeeded(time.Now()) {
		d.saveUsage()
	}
	d.startSampling()
}

func (d *desktop) startSampling() {
	if win.SetTimer(d.window, usageTimer, sampleSeconds*1000, 0) == 0 {
		d.warning = "Windows couldn't start app usage tracking. Restart DayCompass to retry."
	}
}

func (d *desktop) clearUsage() {
	d.Day, d.Seconds = "", nil
	for _, name := range []string{d.usagePath(), d.usagePath() + ".tmp"} {
		if err := os.Remove(name); err != nil && !os.IsNotExist(err) {
			d.warning = "Sampling stopped, but Windows couldn't remove today's usage file."
		}
	}
}

func (d *desktop) apply(next preferences) {
	if next.Startup != d.Startup {
		if err := setStartup(next.Startup); err != nil {
			d.warning = "Windows couldn't change the startup setting."
		}
		d.Startup = launchesAtLogin()
	}
	if !d.changeHotkey(hotkey(next.Hotkey)) {
		d.warning = "That Quick log shortcut is already in use. Choose another letter."
	}
	if next.Widget != d.Widget {
		d.showWidget(next.Widget)
		d.Widget = next.Widget && d.widget != 0
	}
	if next.Usage != d.Usage {
		d.Usage = next.Usage
		if next.Usage {
			d.resetIfNeeded(time.Now())
			d.startSampling()
		} else {
			win.KillTimer(d.window, usageTimer)
			d.clearUsage()
		}
	}
	if err := saveJSON(filepath.Join(d.folder, "desktop.json"), d.preferences); err != nil {
		d.warning = "Windows couldn't save your desktop settings. Changes apply until exit."
	}
	d.pushSettings()
}

func (d *desktop) pushSettings() {
	if d.Usage && d.resetIfNeeded(time.Now()) {
		d.saveUsage()
	}
	d.action("settings", d.preferences)
	d.action("installation", installation())
	d.action("usage", d.minutes())
	if d.warning != "" && d.ready {
		d.action("error", d.warning)
		d.warning = ""
	}
}

func (d *desktop) usagePath() string { return filepath.Join(d.folder, "usage.json") }

func (d *desktop) saveUsage() {
	if d.Usage {
		// Session end or exit can precede the first sample after midnight.
		d.resetIfNeeded(time.Now())
		if err := saveJSON(d.usagePath(), d.usageToday); err == nil {
			d.usageWriteFailed = false
		} else if !d.usageWriteFailed {
			d.usageWriteFailed = true
			const message = "Windows couldn't save today's app usage."
			if d.ready {
				d.action("error", message)
			} else {
				d.warning = message
			}
		}
	}
}

func (d *desktop) sample() {
	changed := d.resetIfNeeded(time.Now())
	if app := activeApp(); app != "" {
		d.Seconds[app] += sampleSeconds
		changed = changed || d.Seconds[app]%60 == 0
	}
	if changed {
		d.saveUsage()
		d.action("usage", d.minutes())
	}
}

// GetLastInputInfo returns only an idle timestamp. Ignore inactive sessions
// and inaccessible processes, and immediately discard the process path.
func activeApp() string {
	var last struct{ Size, Time uint32 }
	last.Size = uint32(unsafe.Sizeof(last))
	ok, _, _ := lastInput.Call(uintptr(unsafe.Pointer(&last)))
	now, _, _ := ticks.Call()
	if ok == 0 || uint32(now)-last.Time >= 120000 {
		return ""
	}
	hwnd := win.GetForegroundWindow()
	var pid uint32
	if hwnd == 0 || win.GetWindowThreadProcessId(hwnd, &pid) == 0 || pid == 0 {
		return ""
	}
	process, err := windows.OpenProcess(windows.PROCESS_QUERY_LIMITED_INFORMATION, false, pid)
	if err != nil {
		return ""
	}
	defer windows.CloseHandle(process)
	var path [4096]uint16
	size := uint32(len(path))
	if windows.QueryFullProcessImageName(process, 0, &path[0], &size) != nil {
		return ""
	}
	name := filepath.Base(windows.UTF16ToString(path[:size]))
	return strings.TrimSuffix(name, ".exe")
}
