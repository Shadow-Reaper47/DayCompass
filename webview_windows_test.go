package main

import (
	"context"
	"strings"
	"syscall"
	"testing"
	"unsafe"

	"github.com/lxn/win"
	"github.com/wailsapp/go-webview2/pkg/edge"
	"golang.org/x/sys/windows"
)

func mockURI(uri *string) uintptr {
	duplicate := windows.NewLazySystemDLL("shlwapi.dll").NewProc("SHStrDupW")
	return windows.NewCallback(func(this, out uintptr) uintptr {
		hr, _, _ := duplicate.Call(uintptr(unsafe.Pointer(utf16(*uri))), out)
		return hr
	})
}

// Run the actual Win64 callbacks, including COM reference ownership. A mock
// WebView retains both handlers and invokes them after bindNavigation returns.
func TestWebViewCallbacks(t *testing.T) {
	var handlers [2]unsafe.Pointer
	var coreTable [45]uintptr
	for i, slot := range []int{7, 44} {
		coreTable[slot] = windows.NewCallback(func(this uintptr, handler unsafe.Pointer, token *int64) uintptr {
			syscall.SyscallN(method(handler, 1), uintptr(handler)) // AddRef
			handlers[i] = handler
			*token = int64(i + 1)
			return 0
		})
	}
	core := &struct{ table *[45]uintptr }{&coreTable}
	d := &desktop{ready: true}
	if err := d.bindNavigation((*edge.ICoreWebView2)(unsafe.Pointer(core))); err != nil {
		t.Fatal(err)
	}
	var argsTable [9]uintptr
	args := &struct{ table *[9]uintptr }{&argsTable}
	uri := appURL
	argsTable[3] = mockURI(&uri)
	if got := eventURL(unsafe.Pointer(args)); got != appURL {
		t.Fatalf("expected local planner URL, got %q", got)
	}
	uri = "https://untrusted.invalid/"
	var denied bool
	setFlag := windows.NewCallback(func(this, flag uintptr) uintptr {
		denied = flag == 1
		return 0
	})
	argsTable[8] = setFlag
	for i, handler := range handlers {
		if handler == nil {
			t.Fatalf("missing handler %d", i)
		}
		if i == 1 {
			argsTable[6] = setFlag
			argsTable[8] = windows.NewCallback(func(this uintptr, user *int32) uintptr {
				*user = 0
				return 0
			})
		}
		denied = false
		hr, _, _ := syscall.SyscallN(method(handler, 3), uintptr(handler), 0, uintptr(unsafe.Pointer(args)))
		syscall.SyscallN(method(handler, 2), uintptr(handler)) // Release
		if hr != 0 || !denied || !d.ready {
			t.Fatalf("handler %d failed to block navigation (HRESULT %#x)", i, hr)
		}
	}
}

func TestBridgeMessageSourceAndSize(t *testing.T) {
	d := testDesktop(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	d.cancel = cancel
	source := appURL + "other"
	table := [4]uintptr{3: mockURI(&source)}
	args := &struct{ table *[4]uintptr }{&table}
	deliver := func(text string) {
		d.receive(text, nil, (*edge.ICoreWebView2WebMessageReceivedEventArgs)(unsafe.Pointer(args)))
	}
	const stop = `{"type":"stopVoice"}`
	deliver(stop)
	source = appURL
	deliver(strings.Repeat(" ", 16384) + stop)
	deliver(stop + "broken")
	if ctx.Err() != nil {
		t.Fatal("untrusted or invalid message reached the native handler")
	}
	deliver(stop)
	if ctx.Err() != context.Canceled {
		t.Fatal("local stop request was dropped")
	}
}

func TestExternalSearchRequiresUserClick(t *testing.T) {
	d := testDesktop(t)
	var uri string
	var clicked int32
	var handled bool
	table := [9]uintptr{
		3: mockURI(&uri),
		6: windows.NewCallback(func(this, flag uintptr) uintptr {
			handled = flag == 1
			return 0
		}),
		8: windows.NewCallback(func(this uintptr, out *int32) uintptr {
			*out = clicked
			return 0
		}),
	}
	args := &struct{ table *[9]uintptr }{&table}
	for _, tc := range []struct {
		url   string
		click int32
		open  bool
	}{
		{searchURL, 0, false},
		{searchURL + "&extra=1", 1, false},
		{searchURL, 1, true},
	} {
		uri, clicked, handled = tc.url, tc.click, false
		if hr := d.newWindowRequested(unsafe.Pointer(args)); hr != 0 || !handled {
			t.Fatalf("popup escaped the WebView handler: %#x", hr)
		}
		// Consume the message without launching a browser.
		var msg win.MSG
		if open := win.PeekMessage(&msg, d.window, searchEvent, searchEvent, win.PM_REMOVE); open != tc.open {
			t.Fatalf("external search queued = %v for %+v", open, tc)
		}
	}
}
