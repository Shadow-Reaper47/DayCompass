# Nova natural voices

The optional voice data is [KittenTTS nano 0.8 int8](https://huggingface.co/KittenML/kitten-tts-nano-0.8-int8) from KittenML, distributed under the [Apache License 2.0](licenses/KittenTTS.txt). The eight synthetic English voices use the model's existing style rows. The planner runs speech synthesis locally.

## Pack format and origin

Source archive [kitten-nano-en-v0_8-int8.tar.bz2](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kitten-nano-en-v0_8-int8.tar.bz2) from sherpa-onnx. SHA-256 `6fa5be852612ce761094ba74ee6123b4fc4acfefa79bf64dc63acae4a83af2fd`.

DayCompass repackaged the model and style data by concatenating the original `model.int8.onnx` (24,370,878 bytes) and `voices.bin` (3,276,800 bytes) in that order. The weights and style rows are unchanged. The original token mapping is in `tokens.txt`. The app checks the file size and SHA-256 before use. It never executes external scripts from the pack.

```sh
cat model.int8.onnx voices.bin > kitten-nano-08.bin
echo '3bfb61319b608170970d527b51d0fbffd2ea761497852fa34647dc7831c99142  kitten-nano-08.bin' | sha256sum -c -
```

## Rebuild the bundled runtime

The checked-in runtime uses ONNX Runtime Web, the phonemize English dictionary and the model token mapping. From this directory with Node.js 22+, npm and FFmpeg installed, run the following commands.

```bash
npm ci --ignore-scripts
npm run build
npm run samples
```

After a runtime change, copy the printed digest into `engineHash` in `web/index.html` and run `python3 scripts/script_policy.py --update` from the repository root. Samples contain eight voices in three tones. Update the license bundle if dependencies change. Test with `python3 test_natural_voice.py` against a rebuilt test host.
