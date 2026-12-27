package main

import (
	"encoding/json"
	"log"
	"strings"
	"syscall"
	"unsafe"

	"github.com/lxn/win"
	"github.com/wailsapp/go-webview2/pkg/combridge"
	"github.com/wailsapp/go-webview2/pkg/edge"
	"golang.org/x/sys/windows"
)

// A stable HTTPS origin provides localStorage and Web Crypto without a server.
// WebResourceRequested serves this origin from memory, including after reload.
const (
	appURL    = "https://daycompass.invalid/"
	searchURL = "https://www.google.com/search?q=how+to+set+realistic+weekly+goals+and+daily+routines"
)

type browser struct {
	view *edge.Chromium
}

func (d *desktop) attach(path string) {
	v := edge.NewChromium()
	d.view = v
	v.DataPath = path
	v.AdditionalBrowserArgs = []string{"--disable-background-timer-throttling"}
	v.SetGlobalPermission(edge.CoreWebView2PermissionStateDeny)
	v.SetErrorCallback(func(err error) {
		fail("DayCompass needs an up-to-date Microsoft Edge WebView2 Runtime. Install or repair it and try again.\n\n" + err.Error())
	})
	v.MessageCallback = d.receive
	v.WebResourceRequestedCallback = d.serve
	log.Print("Initializing WebView2")
	if !v.Embed(uintptr(d.window)) || v.GetController() == nil {
		fail("WebView2 could not start. Install or repair the Microsoft Edge WebView2 Runtime and retry.")
	}
	log.Print("WebView2 controller created")
	settings, err := v.GetSettings()
	if err != nil {
		fail(err.Error())
	}
	defer settings.Release()
	settings.PutAreDefaultContextMenusEnabled(false)
	settings.PutAreDevToolsEnabled(false)
	settings.PutAreHostObjectsAllowed(false)
	settings.PutIsStatusBarEnabled(false)
	if options := settings.GetICoreWebView2Settings4(); options != nil {
		options.PutIsPasswordAutosaveEnabled(false)
		options.PutIsGeneralAutofillEnabled(false)
		options.Vtbl.Release.Call(uintptr(unsafe.Pointer(options)))
	}
	if controller := v.GetController().GetICoreWebView2Controller4(); controller != nil {
		controller.PutAllowExternalDrop(false)
		controller.Vtbl.Release.Call(uintptr(unsafe.Pointer(controller)))
	}

	core, err := v.GetController().GetCoreWebView2()
	if err != nil {
		fail(err.Error())
	}
	defer core.Release()
	if err := d.bindNavigation(core); err != nil {
		fail("Could not configure local navigation. " + err.Error())
	}
	v.AddWebResourceRequestedFilter(appURL+"*", edge.COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL)
	v.Resize()
}

// Focus may be refused while another app has the foreground. The default
// Chromium.Focus helper exits the process on that recoverable error.
func (d *desktop) focusBrowser() {
	_ = d.view.GetController().MoveFocus(edge.COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC)
}

func (d *desktop) closeBrowser() {
	d.view.ShuttingDown()
	controller := d.view.GetController()
	syscall.SyscallN(method(unsafe.Pointer(controller), controllerClose), uintptr(unsafe.Pointer(controller)))
}

func (d *desktop) serve(req *edge.ICoreWebView2WebResourceRequest, args *edge.ICoreWebView2WebResourceRequestedEventArgs) {
	uri, err := req.GetUri()
	var resp *edge.ICoreWebView2WebResourceResponse
	var content []byte
	var mime string
	if err == nil && strings.HasPrefix(uri, appURL) {
		content, mime = localAsset("/" + strings.TrimPrefix(uri, appURL))
	}
	if content != nil {
		resp, err = d.view.Environment().CreateWebResourceResponse(nil, 200, "OK", "Content-Type: "+mime+"\r\nCache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nX-Frame-Options: DENY")
	} else {
		resp, err = d.view.Environment().CreateWebResourceResponse(nil, 404, "Not Found", "")
	}
	if err != nil {
		fail(err.Error())
	}
	defer resp.Release()
	// The v1.0.23 constructor shadows its stream variable. Set the body on
	// the response explicitly, or the controller receives an empty document.
	if content != nil {
		if err := resp.PutByteContent(content); err != nil {
			fail(err.Error())
		}
	}
	if err := args.PutResponse(resp); err != nil {
		fail(err.Error())
	}
}

// The generated pkg/webview2 package registers invalid multi-word Go callback
// arguments during init in v1.0.23. Only bridge the two events missing in edge.
// These are the zero-based slots from Microsoft's WebView2.h, including IUnknown.
const (
	coreAddNavigationStarting = 7
	coreAddNewWindowRequested = 44
	controllerClose           = 24
	argsGetURI                = 3
	navigationPutCancel       = 8
	popupPutHandled           = 6
	popupGetIsUserInitiated   = 8
)

func method(object unsafe.Pointer, index int) uintptr {
	table := *(*unsafe.Pointer)(object)
	return *(*uintptr)(unsafe.Add(table, uintptr(index)*unsafe.Sizeof(uintptr(0))))
}

type startingHandler interface{ navigationStarting(unsafe.Pointer) uintptr }
type popupHandler interface{ newWindowRequested(unsafe.Pointer) uintptr }

func init() {
	combridge.RegisterVTable[combridge.IUnknown, startingHandler](
		"{9adbe429-f36d-432b-9ddc-f8881fbd76e3}",
		func(this, sender uintptr, args unsafe.Pointer) uintptr {
			return combridge.Resolve[startingHandler](this).navigationStarting(args)
		})
	combridge.RegisterVTable[combridge.IUnknown, popupHandler](
		"{d4c185fe-c81c-4989-97af-2d3fa7ab5651}",
		func(this, sender uintptr, args unsafe.Pointer) uintptr {
			return combridge.Resolve[popupHandler](this).newWindowRequested(args)
		})
}

func (d *desktop) bindNavigation(core *edge.ICoreWebView2) error {
	// WebView2 retains its own COM references until the controller closes.
	navigation := combridge.New[startingHandler](d)
	defer navigation.Close()
	popup := combridge.New[popupHandler](d)
	defer popup.Close()
	for _, ev := range []struct {
		slot    int
		handler uintptr
	}{
		{coreAddNavigationStarting, navigation.Ref()},
		{coreAddNewWindowRequested, popup.Ref()},
	} {
		var token int64
		hr, _, _ := syscall.SyscallN(method(unsafe.Pointer(core), ev.slot),
			uintptr(unsafe.Pointer(core)), ev.handler, uintptr(unsafe.Pointer(&token)))
		if int32(hr) < 0 {
			return windows.Errno(hr)
		}
	}
	return nil
}

func eventURL(args unsafe.Pointer) string {
	var raw *uint16
	hr, _, _ := syscall.SyscallN(method(args, argsGetURI), uintptr(args), uintptr(unsafe.Pointer(&raw)))
	if hr != 0 || raw == nil {
		return ""
	}
	defer windows.CoTaskMemFree(unsafe.Pointer(raw))
	return windows.UTF16PtrToString(raw)
}

func (d *desktop) navigationStarting(args unsafe.Pointer) uintptr {
	if eventURL(args) != appURL {
		hr, _, _ := syscall.SyscallN(method(args, navigationPutCancel), uintptr(args), 1)
		return hr
	}
	d.stopVoice()
	d.ready = false
	win.SetTimer(d.window, startupTimer, 30000, 0)
	return 0
}

func (d *desktop) newWindowRequested(args unsafe.Pointer) uintptr {
	hr, _, _ := syscall.SyscallN(method(args, popupPutHandled), uintptr(args), 1)
	if hr != 0 {
		return hr
	}
	var clicked int32
	hr, _, _ = syscall.SyscallN(method(args, popupGetIsUserInitiated), uintptr(args), uintptr(unsafe.Pointer(&clicked)))
	if hr == 0 && clicked != 0 && eventURL(args) == searchURL {
		win.PostMessage(d.window, searchEvent, 0, 0)
	}
	return 0
}

func (d *desktop) receive(message string, _ *edge.ICoreWebView2, args *edge.ICoreWebView2WebMessageReceivedEventArgs) {
	source, err := args.GetSource()
	if err != nil || source != appURL || len(message) > 16384 {
		return
	}
	var msg struct {
		preferences
		Type, Title, Body, Text string
		Sound                   bool
	}
	if json.Unmarshal([]byte(message), &msg) != nil {
		return
	}
	switch msg.Type {
	case "ready":
		d.ready = true
		win.KillTimer(d.window, startupTimer)
		d.started()
		d.pushSettings()
		if d.pending != 0 {
			d.open(d.pending)
			d.pending = 0
		}
	case "uninstall":
		d.requestRemoval(msg.Text)
	case "settings":
		d.apply(msg.preferences)
	case "notify":
		d.notify(msg.Title, msg.Body, msg.Sound)
	case "listen":
		if win.IsWindowVisible(d.window) && !win.IsIconic(d.window) {
			d.startVoice(true, "")
		}
	case "speak":
		if win.IsWindowVisible(d.window) && !win.IsIconic(d.window) {
			d.startVoice(false, msg.Text)
		}
	case "stopVoice":
		d.stopVoice()
	case "status":
		d.status(msg.Text)
	}
}

func (d *desktop) action(name string, payload any) {
	if !d.ready {
		return
	}
	action, _ := json.Marshal(name)
	data, err := json.Marshal(payload)
	if err == nil {
		d.view.Eval("if(location.href==='" + appURL + "')window.nativeAction?.(" + string(action) + "," + string(data) + ")")
	}
}
