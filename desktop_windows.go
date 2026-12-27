// Win32 owns the UI thread. WebView2 callbacks, hotkeys, tray commands and
// usage samples all run on this same thread.
package main

import (
	_ "embed"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"runtime"
	"runtime/debug"
	"strings"
	"sync"
	"sync/atomic"
	"unsafe"

	"github.com/lxn/win"
	"golang.org/x/sys/windows"
)

//go:embed windows/Third-Party-Notices.txt
var notices []byte

const (
	mainClass    = "DayCompass.Main"
	widgetClass  = "DayCompass.Widget"
	trayEvent    = win.WM_APP + 1
	openEvent    = win.WM_APP + 2
	searchEvent  = win.WM_APP + 3
	speechEvent  = win.WM_APP + 4
	startupTimer = 2
	openApp      = 1
	quickLog     = 2
	timer        = 3
	reminders    = 4
	exitApp      = 5
)

var (
	user32     = windows.NewLazySystemDLL("user32.dll")
	appendMenu = user32.NewProc("AppendMenuW")
	setTitle   = user32.NewProc("SetWindowTextW")
)

type desktop struct {
	removal                  string
	warning                  string
	widgetTitle              string
	usageWriteFailed         bool
	window, widget, loading  win.HWND
	icon                     win.HICON
	taskbarCreated           uint32
	inTray, ready            bool
	minimized, openRequested bool
	pending                  int
	voiceWorkers             sync.WaitGroup
	browser
	preferences
	usageToday
	speechSession
}

func utf16(s string) *uint16 {
	p, _ := windows.UTF16PtrFromString(strings.ReplaceAll(s, "\x00", ""))
	return p
}

var reportingFailure atomic.Bool
var diagnosticPath string

func fail(message string) {
	if !reportingFailure.CompareAndSwap(false, true) {
		return
	}
	log.Print(message)
	if diagnosticPath != "" {
		message += "\n\nStartup log: " + diagnosticPath
	}
	win.MessageBox(0, utf16(message), utf16("DayCompass"), win.MB_ICONERROR)
	os.Exit(1)
}

func main() {
	runtime.LockOSThread()
	defer func() {
		if reason := recover(); reason != nil {
			log.Printf("Unexpected failure: %v\n%s", reason, debug.Stack())
			fail(fmt.Sprintf("DayCompass stopped unexpectedly. %v", reason))
		}
	}()
	trayLaunch := len(os.Args) >= 2 && os.Args[1] == "--tray"
	mutex, err := windows.CreateMutex(nil, false, utf16(`Local\DayCompass.Main`))
	if err == windows.ERROR_ALREADY_EXISTS {
		if trayLaunch {
			return
		}
		if h := win.FindWindow(utf16(mainClass), nil); h != 0 {
			win.PostMessage(h, openEvent, 0, 0)
		} else {
			win.MessageBox(0, utf16("DayCompass is already starting. If no window appears, close DayCompass in Task Manager and try again."), utf16("DayCompass"), win.MB_ICONINFORMATION)
		}
		return
	}
	if err != nil {
		fail("Could not start DayCompass. " + err.Error())
	}
	defer windows.CloseHandle(mutex)
	dir, err := os.UserCacheDir()
	if err != nil {
		fail("Windows could not locate Local AppData.")
	}
	dir = filepath.Join(dir, "DayCompass")
	if os.MkdirAll(dir, 0700) != nil {
		fail("Windows could not create your local DayCompass folder.")
	}

	// Record startup milestones only. Never log the journal or bridge messages.
	if file, err := os.OpenFile(filepath.Join(dir, "startup.log"), os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0600); err == nil {
		diagnosticPath = file.Name()
		defer file.Close()
		log.SetOutput(file)
	}
	log.Print("Starting DayCompass 0.3.0-rc.4")
	// Make bundled notices accessible for both portable and installed copies.
	_ = os.WriteFile(filepath.Join(dir, "Third-Party-Notices.txt"), notices, 0600)
	d := &desktop{taskbarCreated: win.RegisterWindowMessage(utf16("TaskbarCreated"))}
	instance := win.GetModuleHandle(nil)
	d.icon = win.LoadIcon(instance, win.MAKEINTRESOURCE(1))
	if d.icon == 0 {
		d.icon = win.LoadIcon(0, win.MAKEINTRESOURCE(32512))
	}
	for _, name := range []string{mainClass, widgetClass} {
		c := win.WNDCLASSEX{HInstance: instance, LpfnWndProc: windows.NewCallback(d.windowProc),
			HIcon: d.icon, HIconSm: d.icon, HCursor: win.LoadCursor(0, win.MAKEINTRESOURCE(win.IDC_ARROW)),
			HbrBackground: win.COLOR_WINDOW + 1, LpszClassName: utf16(name)}
		c.CbSize = uint32(unsafe.Sizeof(c))
		if win.RegisterClassEx(&c) == 0 {
			fail("Could not register the DayCompass window.")
		}
	}
	r := workArea()
	width, height := r.Right-r.Left, r.Bottom-r.Top
	w, h := min(scale(1250), width), min(scale(850), height)
	d.window = win.CreateWindowEx(0, utf16(mainClass), utf16("DayCompass"), win.WS_OVERLAPPEDWINDOW|win.WS_CLIPCHILDREN,
		r.Left+(width-w)/2, r.Top+(height-h)/2, w, h, 0, 0, instance, nil)
	if d.window == 0 {
		fail("Could not create the DayCompass window.")
	}
	if !trayLaunch {
		d.loading = win.CreateWindowEx(0, utf16("STATIC"), utf16("Opening DayCompass…"), win.WS_CHILD|win.WS_VISIBLE|win.SS_CENTER, 0, scale(54), w-scale(16), scale(40), d.window, 0, instance, nil)
		win.ShowWindow(d.window, win.SW_SHOW)
		win.UpdateWindow(d.window)
	}
	win.SetTimer(d.window, startupTimer, 30000, 0)
	d.attach(filepath.Join(dir, "WebView2"))
	d.loadSettings(dir)
	d.addTray()
	if !d.inTray || !trayLaunch || d.openRequested {
		d.open(openApp)
	} else {
		d.view.Hide()
	}
	log.Print("Opening embedded planner")
	d.view.Navigate(appURL)
	var msg win.MSG
	for win.GetMessage(&msg, 0, 0, 0) > 0 {
		if d.widget != 0 && win.GetAncestor(msg.HWnd, win.GA_ROOT) == d.widget && win.IsDialogMessage(d.widget, &msg) {
			continue
		}
		win.TranslateMessage(&msg)
		win.DispatchMessage(&msg)
	}
	d.stopVoice()
	d.saveUsage()
	win.Shell_NotifyIcon(win.NIM_DELETE, d.trayData())
	d.closeBrowser()
	// CommandContext terminates PowerShell asynchronously. Keep the host
	// alive until cancellation has actually stopped any speech processes.
	d.voiceWorkers.Wait()
	win.DestroyWindow(d.window)
	handoffRemoval(d.removal)
	runtime.KeepAlive(d)
}

func (d *desktop) started() {
	log.Print("Planner ready")
	if d.loading != 0 {
		win.DestroyWindow(d.loading)
		d.loading = 0
	}
}

func workArea() win.RECT {
	var r win.RECT
	const spiGetWorkArea = 0x30
	if !win.SystemParametersInfo(spiGetWorkArea, 0, unsafe.Pointer(&r), 0) {
		r.Right = win.GetSystemMetrics(win.SM_CXSCREEN)
		r.Bottom = win.GetSystemMetrics(win.SM_CYSCREEN)
	}
	return r
}

func scale(px int32) int32 {
	dc := win.GetDC(0)
	defer win.ReleaseDC(0, dc)
	return px * win.GetDeviceCaps(dc, win.LOGPIXELSX) / 96
}

func (d *desktop) open(id int) {
	if id == exitApp {
		win.PostQuitMessage(0)
		return
	}
	if id < openApp || id > reminders || d.view == nil || d.view.GetController() == nil {
		return
	}
	if win.IsIconic(d.window) {
		win.ShowWindow(d.window, win.SW_RESTORE)
	} else {
		win.ShowWindow(d.window, win.SW_SHOW)
	}
	d.view.Show()
	win.SetForegroundWindow(d.window)
	d.focusBrowser()
	if id != openApp {
		if !d.ready {
			d.pending = id
			return
		}
		d.action(map[int]string{quickLog: "log", timer: "timer", reminders: "reminders"}[id], nil)
	}
}

func (d *desktop) windowProc(hwnd win.HWND, msg uint32, wp, lp uintptr) uintptr {
	switch {
	case hwnd == d.widget:
		switch msg {
		case win.WM_CLOSE:
			p := d.preferences
			p.Widget = false
			d.apply(p)
			return 0
		case win.WM_COMMAND:
			d.open(int(wp & 0xffff))
			return 0
		}
	case hwnd == d.window:
		switch msg {
		case win.WM_CLOSE:
			if d.view == nil || d.view.GetController() == nil {
				os.Exit(0) // WebView2 may still be processing its initialization loop.
			}
			if !d.inTray {
				win.PostQuitMessage(0)
				return 0
			}
			d.pending = 0
			d.stopVoice()
			d.action("hide", nil)
			win.ShowWindow(hwnd, win.SW_HIDE)
			d.view.Hide()
			return 0
		case win.WM_ENDSESSION:
			if wp != 0 {
				d.stopVoice()
				d.saveUsage()
				d.voiceWorkers.Wait()
			}
		case win.WM_SIZE:
			const sizeMinimized = 1
			if wp == sizeMinimized {
				d.stopVoice()
				d.minimized = true
				if d.view != nil && d.view.GetController() != nil {
					d.view.Hide()
				}
			} else if d.view != nil && d.view.GetController() != nil {
				if d.minimized && win.IsWindowVisible(hwnd) {
					d.view.Show()
				}
				d.minimized = false
				d.view.Resize()
			}
		case win.WM_MOVE:
			if d.view != nil && d.view.GetController() != nil {
				d.view.NotifyParentWindowPositionChanged()
			}
		case win.WM_SETFOCUS:
			if d.view != nil && d.view.GetController() != nil {
				d.focusBrowser()
			}
		case win.WM_HOTKEY:
			if d.Hotkey != "" && wp == uintptr(d.Hotkey[0]) {
				d.open(quickLog)
			}
		case win.WM_TIMER:
			if wp == startupTimer && !d.ready {
				win.KillTimer(hwnd, startupTimer)
				fail("The planner did not finish loading within 30 seconds. Please repair Microsoft Edge WebView2 Runtime and try again.")
				return 0
			}
			if wp == usageTimer && d.Usage {
				d.sample()
			}
		case openEvent:
			// Embed pumps messages before its controller is available. A user
			// opening a second copy during sign-in still expects a window.
			d.openRequested = true
			d.open(openApp)
		case speechEvent:
			d.finishVoice()
		case searchEvent:
			win.ShellExecute(hwnd, utf16("open"), utf16(searchURL), nil, nil, win.SW_SHOWNORMAL)
		case trayEvent:
			switch lp {
			case win.WM_LBUTTONUP, win.NIN_SELECT, win.NIN_KEYSELECT:
				d.open(openApp)
			case win.NIN_BALLOONUSERCLICK:
				d.open(reminders)
			case win.WM_RBUTTONUP, win.WM_CONTEXTMENU:
				d.menu()
			}
		case d.taskbarCreated:
			if msg != 0 {
				d.addTray()
				if !d.inTray {
					d.open(openApp)
				}
			}
		}
	}
	return win.DefWindowProc(hwnd, msg, wp, lp)
}

func (d *desktop) trayData() *win.NOTIFYICONDATA {
	data := &win.NOTIFYICONDATA{HWnd: d.window, UID: 1, HIcon: d.icon,
		UFlags: win.NIF_ICON | win.NIF_TIP | win.NIF_MESSAGE, UCallbackMessage: trayEvent}
	data.CbSize = uint32(unsafe.Sizeof(*data))
	copy(data.SzTip[:], windows.StringToUTF16("DayCompass"))
	return data
}
func (d *desktop) addTray() { d.inTray = win.Shell_NotifyIcon(win.NIM_ADD, d.trayData()) }

// Leave one slot for NUL and avoid cutting a supplementary character in half.
func copyTrayText(dst []uint16, text string) {
	units := windows.StringToUTF16(strings.ReplaceAll(text, "\x00", ""))
	n := min(len(units)-1, len(dst)-1)
	if n > 0 && units[n-1] >= 0xd800 && units[n-1] <= 0xdbff {
		n--
	}
	copy(dst, units[:n])
	dst[n] = 0
}

func (d *desktop) notify(title, body string, sound bool) {
	data := d.trayData()
	data.UFlags = win.NIF_INFO
	data.DwInfoFlags = win.NIIF_INFO | win.NIIF_RESPECT_QUIET_TIME
	if !sound {
		data.DwInfoFlags |= win.NIIF_NOSOUND
	}
	copyTrayText(data.SzInfoTitle[:], title)
	copyTrayText(data.SzInfo[:], body)
	win.Shell_NotifyIcon(win.NIM_MODIFY, data)
}

var labels = []string{"Open DayCompass", "Quick log", "Timer", "Reminders", "Exit"}

func (d *desktop) menu() {
	menu := win.CreatePopupMenu()
	defer win.DestroyMenu(menu)
	for i, label := range labels {
		if i+1 == exitApp {
			appendMenu.Call(uintptr(menu), 0x800, 0, 0)
		}
		appendMenu.Call(uintptr(menu), 0, uintptr(i+1), uintptr(unsafe.Pointer(utf16(label))))
	}
	var p win.POINT
	win.GetCursorPos(&p)
	win.SetForegroundWindow(d.window)
	id := win.TrackPopupMenu(menu, win.TPM_RETURNCMD|win.TPM_RIGHTBUTTON, p.X, p.Y, 0, d.window, nil)
	win.PostMessage(d.window, win.WM_NULL, 0, 0)
	if id != 0 {
		d.open(int(id))
	}
}

func (d *desktop) showWidget(show bool) {
	if !show {
		if d.widget != 0 {
			win.ShowWindow(d.widget, win.SW_HIDE)
		}
		return
	}
	if d.widget == 0 {
		instance := win.GetModuleHandle(nil)
		r := workArea()
		width, height := scale(300), scale(80)
		d.widget = win.CreateWindowEx(win.WS_EX_TOOLWINDOW|win.WS_EX_TOPMOST, utf16(widgetClass), utf16("DayCompass"),
			win.WS_CAPTION|win.WS_SYSMENU|win.WS_POPUP, r.Right-width-scale(16), r.Bottom-height-scale(16),
			width, height, 0, 0, instance, nil)
		if d.widget == 0 {
			return
		}
		var box win.RECT
		win.GetClientRect(d.widget, &box)
		gap := scale(5)
		w := (box.Right - 4*gap) / 3
		for id := quickLog; id <= reminders; id++ {
			btn := win.CreateWindowEx(0, utf16("BUTTON"), utf16(labels[id-1]), win.WS_CHILD|win.WS_VISIBLE|win.WS_TABSTOP,
				gap+int32(id-quickLog)*(w+gap), gap, w, box.Bottom-2*gap, d.widget, win.HMENU(id), instance, nil)
			win.SendMessage(btn, win.WM_SETFONT, uintptr(win.GetStockObject(win.DEFAULT_GUI_FONT)), 1)
		}
	}
	win.ShowWindow(d.widget, win.SW_SHOWNOACTIVATE)
}

func (d *desktop) status(text string) {
	if d.widget == 0 {
		return
	}
	title := "DayCompass"
	if text != "" && text != title {
		title += "  ·  " + text
	}
	if d.widgetTitle == title {
		return
	}
	d.widgetTitle = title
	setTitle.Call(uintptr(d.widget), uintptr(unsafe.Pointer(utf16(title))))
}
