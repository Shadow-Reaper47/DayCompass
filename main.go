// Both hosts use exactly the same offline page.
package main

import _ "embed"

//go:embed web/index.html
var page []byte
