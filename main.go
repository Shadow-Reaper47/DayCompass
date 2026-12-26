// Both hosts use exactly the same offline page.
package main

import _ "embed"

//go:embed web/index.html
var page []byte

// The engine and sample clips ship with the app. Only model data is optional.
//
//go:embed web/nova-engine.bin
var voiceEngine []byte

//go:embed web/nova-samples.json
var voiceSamples []byte

//go:embed web/nova-licenses.txt
var voiceLicenses []byte

func localAsset(path string) ([]byte, string) {
	switch path {
	case "/":
		return page, "text/html; charset=utf-8"
	case "/nova-engine.bin":
		return voiceEngine, "application/octet-stream"
	case "/nova-samples.json":
		return voiceSamples, "application/json"
	case "/nova-licenses.txt":
		return voiceLicenses, "text/plain; charset=utf-8"
	default:
		return nil, ""
	}
}
