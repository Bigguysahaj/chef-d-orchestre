# Chef d’Orchestre on Workers Static Assets

Serve the React app only. The [Wrangler configuration](../wrangler.jsonc) contains a proposed new Worker name, a public workers.dev route and an assets directory. It disables preview URLs. No server script, storage, custom domain or secrets are required. Cloudflare uploads the contents of the [assets directory](https://developers.cloudflare.com/workers/static-assets/). Keep it limited to the one HTML file below.

## Build and test locally

Use a fresh checkout with Node 22.13 or newer. Python is not needed.

```sh
npm ci && npm run build
find dist -type f
npx --yes wrangler@4.176.0 deploy --dry-run
npx --yes wrangler@4.176.0 dev --local --ip 127.0.0.1 --port 8787 --inspector-port 9234
```

`find` should list only `dist/index.html`. The dry run uploads nothing.

Open http://127.0.0.1:8787/, press Play, raise the selected F4 to G4 and hear the bass move from B1 to A1. Replay the edit, hear the original and save a WAV. Open **Hum or import** and try the sample hum. In the drum editor, export MIDI from Pocket Shuffle. All audio is synthesized or read locally in the browser.

## Publish a new Worker

Check the signed-in Cloudflare account and confirm that the name in the config is unused before deploying. A matching name can overwrite an existing Worker. In that case choose a fresh name first. Confirm the Free plan and make sure `dist/index.html` is the only asset. Use `npx --yes wrangler@4.176.0 deploy` from the repository root. Test the resulting [public workers.dev URL](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/) in a signed-out browser. No DNS change is necessary. The page is served over HTTPS, which phones require for recording, so the phone check in [issue #14](https://github.com/Bigguysahaj/chef-d-orchestre/issues/14) can be done there.

## Run the full engine on a laptop

Install the Python project and FFmpeg as described in the README. Use a local audio file you own.

```sh
flavour run my-phrase.wav --transform invert-bass --genre dnb --out runs/my-phrase
```

The CLI writes the 24-bit FLAC and stems under `04_render` and the explanatory video and lesson under `05_export`. Keep the runs folder local. The browser's melody studio uses a built-in score, and **Hum or import** reads audio up to 20 seconds. Neither can load a CLI run, arrangement MIDI or flavour JSON.

The drum editor can open a short clean drum WAV. For example, to inspect roughly two bars of the CLI’s 172 BPM kick stem, convert a short excerpt on the laptop.

```sh
ffmpeg -i runs/my-phrase/04_render/stems/kick.flac -t 2.7907 -c:a pcm_s16le runs/kick-loop.wav
```

Choose **Drum editor** and **Open WAV**, set 172 BPM and assign the detected hits manually. Editor JSON reopens with the same WAV. Exported drum MIDI can be used in a DAW. The CLI does not automatically consume those edits.
