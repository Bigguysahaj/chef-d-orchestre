# Chef d’Orchestre on Workers Static Assets

Serve the browser demo only. The [Wrangler configuration](../wrangler.jsonc) contains a proposed new Worker name, a public workers.dev route and an assets directory. It disables preview URLs. No server script, storage, custom domain or secrets are required. Cloudflare uploads the contents of the [assets directory](https://developers.cloudflare.com/workers/static-assets/). Keep it limited to the one HTML file below.

## Build and test locally

Use a fresh checkout with Python 3.12 and Node.js 24. The static builder only imports NumPy and local Python modules. The full engine install in the [README](../README.md) also works.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.5.5
PYTHONPATH=src python studio/build.py dist/index.html
find dist -type f
npx --yes wrangler@4.176.0 deploy --dry-run
npx --yes wrangler@4.176.0 dev --local --ip 127.0.0.1 --port 8787 --inspector-port 9234
```

Open http://127.0.0.1:8787/ and try changing F4 to G4. The bass should move from B1 to A1. Save a WAV. In the drum editor, export MIDI from Pocket Shuffle. All audio is synthesized or read locally in the browser.

## Publish a new Worker

Check the signed-in Cloudflare account and confirm that the name in the config is unused before deploying. A matching name can overwrite an existing Worker. In that case choose a fresh name first. Confirm the Free plan and make sure `dist/index.html` is the only asset. Use `npx --yes wrangler@4.176.0 deploy` from the repository root. Test the resulting [public workers.dev URL](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/) in a signed-out browser. No DNS change is necessary.

## Run the full engine on a laptop

Install the Python project and FFmpeg as described in the README. Use a local audio file you own.

```sh
flavour run my-phrase.wav --transform invert-bass --genre dnb --out runs/my-phrase
```

The CLI writes the 24-bit FLAC and stems under `04_render` and the explanatory video and lesson under `05_export`. Keep the runs folder local. The browser's phrase studio uses a built-in score and cannot load a CLI run, arrangement MIDI, FLAC stems or flavour JSON.

The drum editor can open a short clean drum WAV. For example, to inspect roughly two bars of the CLI’s 172 BPM kick stem, convert a short excerpt on the laptop.

```sh
ffmpeg -i runs/my-phrase/04_render/stems/kick.flac -t 2.7907 -c:a pcm_s16le runs/kick-loop.wav
```

Choose **Rebuild a groove** and **Open a drum WAV**, set 172 BPM and assign the detected hits manually. Editor JSON reopens with the same WAV. Exported drum MIDI can be used in a DAW. The CLI does not automatically consume those edits.
