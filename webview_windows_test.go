package main

import (
	"syscall"
	"testing"
	"unsafe"

	"github.com/wailsapp/go-webview2/pkg/edge"
	"golang.org/x/sys/windows"
)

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
	duplicate := windows.NewLazySystemDLL("shlwapi.dll").NewProc("SHStrDupW")
	uri := appURL
	argsTable[3] = windows.NewCallback(func(this, out uintptr) uintptr {
		hr, _, _ := duplicate.Call(uintptr(unsafe.Pointer(utf16(uri))), out)
		return hr
	})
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
