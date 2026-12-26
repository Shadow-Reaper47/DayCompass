// KittenTTS Nano 0.8, English. The model and 8 x 400 style rows are concatenated.
const { phonemize } = require("phonemize");
const tokens = require("./tokens.json");
const weightsSize = 24370878;
const sampleRate = 24000;

async function loadVoice(ort, pack) {
  ort.env.wasm.numThreads = 1;
  ort.env.wasm.proxy = false;
  const session = await ort.InferenceSession.create(new Uint8Array(pack, 0, weightsSize), {
    executionProviders: ["wasm"],
  });
  const styles = new Float32Array(pack.slice(weightsSize));
  return async (text, speaker, rate) => {
    // Normalize a few common planner words to the model's US English sounds.
    const ipa = phonemize(text).replaceAll("ɫ", "l")
      .replaceAll("ˈmɔɹnɪŋ", "mˈɔːɹnɪŋ").replaceAll("wɔk", "wˈɔːk")
      .replaceAll("ˈɹɛdɪŋ", "ɹˈiːdɪŋ");
    const ids = Array.from(ipa, c => tokens[c]).filter(Number.isInteger);
    if (!ids.length || ids.length >= 400) throw Error("Unsupported phrase");
    // Style corresponds to the content length, excluding the three wrapper tokens.
    const row = (400 * speaker + ids.length) * 256;
    const speed = (speaker === 4 ? 0.9 : 0.8) * rate;
    const input = BigInt64Array.from([0, ...ids, 10, 0], BigInt);
    const { waveform } = await session.run({
      input_ids: new ort.Tensor("int64", input, [1, input.length]),
      style: new ort.Tensor("float32", styles.subarray(row, row + 256), [1, 256]),
      speed: new ort.Tensor("float32", Float32Array.of(speed), [1]),
    });
    const pcm = waveform.data;
    let peak = 0;
    for (const x of pcm) peak = Math.max(peak, Math.abs(x));
    if (!(peak > 0.001 && peak < 10) || pcm.length > sampleRate * 45) throw Error("Invalid audio");
    const gain = Math.min(2, 0.88 / peak);
    for (let i = 0; i < pcm.length; ++i) pcm[i] *= gain;
    return pcm;
  };
}
module.exports = { loadVoice, sampleRate };
