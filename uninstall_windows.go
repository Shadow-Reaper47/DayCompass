package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"

	"github.com/lxn/win"
	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

// The installer writes one exact per-user location. Never execute a command
// supplied by the page or the registry, or a sibling of a portable download.
func removalMode(exe, base, registered string) string {
	folder := filepath.Join(base, "Programs", "DayCompass")
	if !strings.EqualFold(exe, filepath.Join(folder, "DayCompass.exe")) {
		return "portable"
	}
	uninstaller := filepath.Join(folder, "Uninstall.exe")
	if strings.EqualFold(registered, `"`+uninstaller+`"`) {
		if info, err := os.Lstat(uninstaller); err == nil && info.Mode().IsRegular() {
			return "installed"
		}
	}
	return "repair"
}

func installation() string {
	exe, err := os.Executable()
	if err != nil {
		return "repair"
	}
	base, err := windows.KnownFolderPath(windows.FOLDERID_LocalAppData, 0)
	if err != nil {
		return "repair"
	}
	var registered string
	key, err := registry.OpenKey(registry.CURRENT_USER, `Software\Microsoft\Windows\CurrentVersion\Uninstall\DayCompass`, registry.QUERY_VALUE)
	if err == nil {
		defer key.Close()
		registered, _, _ = key.GetStringValue("UninstallString")
	}
	return removalMode(exe, base, registered)
}

func (d *desktop) requestRemoval(mode string) {
	if !d.ready || !win.IsWindowVisible(d.window) || win.IsIconic(d.window) {
		return
	}
	if (mode != "installed" && mode != "portable") || installation() != mode {
		d.action("removalError", "Installation changed. Reopen Settings or use Windows Settings → Apps.")
		return
	}
	if mode == "portable" && launchesAtLogin() && setStartup(false) != nil {
		d.action("removalError", "Turn off Start with Windows before removing the portable app.")
		return
	}
	d.removal = mode
	win.PostQuitMessage(0)
}

// Run after window teardown so NSIS can perform its own running-app check.
// Portable copies are only selected in Explorer. The user decides whether to delete.
func handoffRemoval(mode string) {
	if mode == "" {
		return
	}
	exe, err := os.Executable()
	if err == nil && installation() == mode {
		var cmd *exec.Cmd
		if mode == "installed" {
			cmd = exec.Command(filepath.Join(filepath.Dir(exe), "Uninstall.exe"))
		} else if mode == "portable" {
			if dir, err := windows.GetWindowsDirectory(); err == nil {
				cmd = exec.Command(filepath.Join(dir, "explorer.exe"), "/select,", exe)
			}
		}
		if cmd != nil && cmd.Start() == nil {
			_ = cmd.Process.Release()
			return
		}
	}
	win.MessageBox(0, utf16("DayCompass closed but removal could not start. Use Windows Settings → Apps for installed copies, or delete only the portable EXE."), utf16("DayCompass"), win.MB_ICONINFORMATION)
}
