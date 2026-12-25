package main

import (
	"encoding/json"
	"unsafe"

	"github.com/lxn/win"
	"github.com/wailsapp/go-webview2/pkg/edge"
	wv "github.com/wailsapp/go-webview2/pkg/webview2"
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
	// Keep the COM callbacks reachable until the controller has closed.
	navigation *wv.ICoreWebView2NavigationStartingEventHandler
	popup      *wv.ICoreWebView2NewWindowRequestedEventHandler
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
	v.Embed(uintptr(d.window))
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

	// The edge package exposes the controller. The full WebView2 bindings
	// expose additional events on the very same ICoreWebView2 COM interface.
	core, err := v.GetController().GetCoreWebView2()
	if err != nil {
		fail(err.Error())
	}
	defer core.Release()
	web := (*wv.ICoreWebView2)(unsafe.Pointer(core))
	policy := &navigationPolicy{Chromium: v, d: d}
	d.navigation = wv.NewICoreWebView2NavigationStartingEventHandler(policy)
	d.popup = wv.NewICoreWebView2NewWindowRequestedEventHandler(policy)
	if _, err := web.AddNavigationStarting(d.navigation); err != nil {
		fail(err.Error())
	}
	if _, err := web.AddNewWindowRequested(d.popup); err != nil {
		fail(err.Error())
	}
	v.AddWebResourceRequestedFilter(appURL+"*", edge.COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL)
	v.Resize()
}

func (d *desktop) closeBrowser() {
	d.view.ShuttingDown()
	(*wv.ICoreWebView2Controller)(unsafe.Pointer(d.view.GetController())).Close()
}

func (d *desktop) serve(req *edge.ICoreWebView2WebResourceRequest, args *edge.ICoreWebView2WebResourceRequestedEventArgs) {
	uri, err := req.GetUri()
	var resp *edge.ICoreWebView2WebResourceResponse
	if err == nil && uri == appURL {
		resp, err = d.view.Environment().CreateWebResourceResponse(nil, 200, "OK", "Content-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nX-Frame-Options: DENY")
	} else {
		resp, err = d.view.Environment().CreateWebResourceResponse(nil, 404, "Not Found", "")
	}
	if err != nil {
		fail(err.Error())
	}
	defer resp.Release()
	// The v1.0.23 constructor shadows its stream variable. Set the body on
	// the response explicitly, or the controller receives an empty document.
	if uri == appURL {
		if err := resp.PutByteContent(page); err != nil {
			fail(err.Error())
		}
	}
	if err := args.PutResponse(resp); err != nil {
		fail(err.Error())
	}
}

type navigationPolicy struct {
	*edge.Chromium
	d *desktop
}

// Use the ABI directly for these arguments. v1.0.23's generated GetUri and
// boolean setters pass the wrong level of indirection for LPWSTR* and BOOL.
func eventURL(proc wv.ComProc, args unsafe.Pointer) string {
	var raw *uint16
	hr, _, _ := proc.Call(uintptr(args), uintptr(unsafe.Pointer(&raw)))
	if hr != 0 || raw == nil {
		return ""
	}
	defer windows.CoTaskMemFree(unsafe.Pointer(raw))
	return windows.UTF16PtrToString(raw)
}

func (p *navigationPolicy) NavigationStarting(_ *wv.ICoreWebView2, a *wv.ICoreWebView2NavigationStartingEventArgs) uintptr {
	if eventURL(a.Vtbl.GetUri, unsafe.Pointer(a)) != appURL {
		a.Vtbl.PutCancel.Call(uintptr(unsafe.Pointer(a)), 1)
	} else {
		p.d.stopVoice()
		p.d.ready = false
	}
	return 0
}
func (p *navigationPolicy) NewWindowRequested(_ *wv.ICoreWebView2, a *wv.ICoreWebView2NewWindowRequestedEventArgs) uintptr {
	a.Vtbl.PutHandled.Call(uintptr(unsafe.Pointer(a)), 1)
	clicked, err := a.GetIsUserInitiated()
	if err == nil && clicked && eventURL(a.Vtbl.GetUri, unsafe.Pointer(a)) == searchURL {
		win.PostMessage(p.d.window, searchEvent, 0, 0)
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
		d.pushSettings()
		if d.pending != 0 {
			d.open(d.pending)
			d.pending = 0
		}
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
