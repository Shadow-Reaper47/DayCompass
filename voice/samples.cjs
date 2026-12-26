// Generate short previews with the same model and pronunciation code as live speech.
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const { loadVoice, sampleRate } = require("./synth.cjs");

(async () => {
  const pack = fs.readFileSync("kitten-nano-08.bin");
  const speak = await loadVoice(require("onnxruntime-web"), pack.buffer.slice(pack.byteOffset, pack.byteOffset + pack.length));
  const samples = {};
  for (const speaker of [5,7,3,1,0,2,4,6]) {
    for (const [tone, intro] of Object.entries({
      Friendly:"Here’s what I found. ", Gentle:"Take this at your own pace. ", Direct:"",
    })) {
      const pcm = await speak(intro + "Your morning walk starts at eight.", speaker, 1);
      const clip = execFileSync("ffmpeg", ["-v","error","-f","f32le","-ar",String(sampleRate),
        "-ac","1","-i","pipe:0","-codec:a","libmp3lame","-b:a","48k","-f","mp3","pipe:1"], { input:pcm });
      samples[speaker+tone] = clip.toString("base64");
      if (speaker===7 && tone==="Friendly") fs.writeFileSync("sample.mp3",clip);
      console.log(speaker,tone,pcm.length / sampleRate);
    }
  }
  fs.writeFileSync("../web/nova-samples.json", JSON.stringify(samples));
})();
