//go:build !windows

// DayCompass serves only the embedded page, on loopback. Data stays in the browser.
package main

import (
	"fmt"
	"net"
	"net/http"
	"os"
	"time"
)

const address = "127.0.0.1:17349"
const url = "http://" + address + "/"

func main() {
	listener, err := net.Listen("tcp4", address)
	if err != nil {
		client := &http.Client{Timeout: 2 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
		if r, e := client.Get(url + "alive"); e == nil && r.Header.Get("X-DayCompass") == "1" {
			return
		}
		fmt.Println("Could not start DayCompass:", err)
		os.Exit(1)
	}
	server := &http.Server{ReadHeaderTimeout: 5 * time.Second, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Host != address || r.Method != "GET" {
			http.Error(w, "Forbidden", 403)
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Frame-Options", "DENY")
		w.Header().Set("Referrer-Policy", "no-referrer")
		if body, mime := localAsset(r.URL.Path); body != nil {
			w.Header().Set("Content-Type", mime)
			w.Write(body)
		} else if r.URL.Path == "/alive" {
			w.Header().Set("X-DayCompass", "1")
			w.WriteHeader(204)
		} else {
			http.NotFound(w, r)
			return
		}
	})}
	fmt.Println("DayCompass is running at", url, "Keep this window open while using the app.")
	if err := server.Serve(listener); err != nil && err != http.ErrServerClosed {
		panic(err)
	}
}
