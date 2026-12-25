// DayCompass serves only the embedded page, on loopback. Data stays in the browser.
package main

import (
	_ "embed"
	"fmt"
	"net"
	"net/http"
	"os"
	"os/exec"
	"runtime"
	"sync/atomic"
	"time"
)

//go:embed web/index.html
var page []byte

const address = "127.0.0.1:17349"
const url = "http://" + address + "/"

func open() {
	if runtime.GOOS == "windows" {
		if err := exec.Command("rundll32.exe", "url.dll,FileProtocolHandler", url).Start(); err != nil {
			fmt.Println(err)
		}
	}
}
func main() {
	listener, err := net.Listen("tcp4", address)
	if err != nil {
		client := &http.Client{Timeout: 2 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
		if r, e := client.Get(url + "alive"); e == nil && r.Header.Get("X-DayCompass") == "1" {
			open()
			return
		}
		fmt.Println("Could not start DayCompass:", err)
		os.Exit(1)
	}
	var last atomic.Int64
	last.Store(time.Now().Unix())
	server := &http.Server{ReadHeaderTimeout: 5 * time.Second, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Host != address || r.Method != "GET" {
			http.Error(w, "Forbidden", 403)
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Frame-Options", "DENY")
		w.Header().Set("Referrer-Policy", "no-referrer")
		switch r.URL.Path {
		case "/":
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			w.Write(page)
		case "/alive":
			w.Header().Set("X-DayCompass", "1")
			w.WriteHeader(204)
		default:
			http.NotFound(w, r)
			return
		}
		last.Store(time.Now().Unix())
	})}
	if runtime.GOOS == "windows" {
		go func() {
			for range time.Tick(time.Minute) {
				if time.Now().Unix()-last.Load() > 300 {
					server.Close()
					return
				}
			}
		}()
	}
	fmt.Println("DayCompass is running at", url, "Keep this window open while using the app.")
	open()
	if err := server.Serve(listener); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
