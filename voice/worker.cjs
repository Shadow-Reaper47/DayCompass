// Executes inside a dedicated worker. Only the bundled engine executes code.
const { loadVoice } = require("./synth.cjs");
let synth;
self.onmessage = async ({data}) => {
  try {
    if (data.pack) {
      ort.env.wasm.wasmPaths = {"ort-wasm-simd.wasm": data.wasm};
      synth = await loadVoice(ort, data.pack);
      postMessage({ready: true});
      return;
    }
    for (const phrase of data.phrases) {
      const pcm = await synth(phrase, data.speaker, data.rate);
      postMessage({pcm}, [pcm.buffer]);
    }
    postMessage({done: true});
  } catch {
    postMessage({failed: true});
  }
};
