// Build from this folder with npm ci --ignore-scripts && npm run build.
const fs = require("node:fs");
const { gzipSync } = require("node:zlib");
const dist = "node_modules/onnxruntime-web/dist/";
const table = Object.fromEntries(fs.readFileSync("tokens.txt","utf8").trimEnd()
  .split("\n").map(line => [line[0], Number(line.slice(2))]));
fs.writeFileSync("tokens.json", JSON.stringify(table) + "\n");
const worker = require("esbuild").buildSync({
  entryPoints: ["worker.cjs"], platform: "browser", format: "iife",
  minify: true, bundle: true, write: false,
}).outputFiles[0].contents;
const js = Buffer.concat([fs.readFileSync(dist + "ort.wasm.min.js"), Buffer.from("\n"), worker]);
const length = Buffer.alloc(4);
length.writeUInt32LE(js.length);
const raw = Buffer.concat([length, js, fs.readFileSync(dist + "ort-wasm-simd.wasm")]);
fs.writeFileSync("../web/nova-engine.bin", gzipSync(raw, {level:9}));
console.log("Bundled engine SHA-256",require("node:crypto").createHash("sha256").update(raw).digest("hex"));
