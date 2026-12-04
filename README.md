# Street courier

A free browser game about a parcel courier. You jump, bounce off shop awnings and throw parcels to the people waiting for them. Grey houses turn to colour when their parcel arrives.

**Play: [street-courier.vercel.app](https://street-courier.vercel.app/?src=gh)**

![Street courier title screen](docs/title.jpg)

The courier and the people on his street are animated with [LTX-2.5](https://ltx.io) video. This repo has the game and the pipeline I used to make its art: scripts, every prompt and the LTX-2.5 workflows.

## How a character is made

1. **Motion in Blender.** A grey mannequin with the courier's proportions runs in place in front of an orthographic side camera. Each frame is rendered twice: grey clay and depth. The loop length is fixed in advance (20 video frames = 10 sprite frames).
2. **Look from a style frame.** Nano Banana repaints the first clay frame into the finished courier on chroma green. That picture starts every take, so every move keeps his face and coat.

   ![Style frame](docs/style-frame.png)
3. **Video from LTX-2.5.** The style frame is the first frame, the depth video guides the motion through the IC-LoRA (union control). LTX paints the character, depth keeps his pose and size from drifting. Workflow: [`pipeline/workflows/ltx-2.5-ic-lora-depth-sprite.json`](pipeline/workflows/ltx-2.5-ic-lora-depth-sprite.json).
4. **Sprite sheet.** Chroma key, pick the cleanest loop, take every second frame, align the feet on one baseline, pack into a PNG + JSON (`pipeline/scripts/make_sheet.py`).

   ![Sprite cycles](docs/sprite-cycles.png)

Residents, passers-by, dogs, flower boxes and the lit shop windows went through the same steps. The street took 30 LTX-2.5 video takes and about 43 minutes of GPU time on Comfy Cloud.

## The city

Houses start as grey blocks in Blender (`block.py`), get painted with Nano Banana on the same pixels (`cut_block.py`), and the game keeps both versions: a grey house sweeps to colour when its parcel arrives. Ambience and the first music loop came from LTX-2.5 in audio-only mode ([`ltx-2.5-audio-only.json`](pipeline/workflows/ltx-2.5-audio-only.json)); effects are ElevenLabs, the final music is Lyria.

## Run it

The game is static files, no build step:

```
cd game
python -m http.server 8000
```

Open http://localhost:8000. Space or tap to jump, X to throw, M for music.

The pipeline scripts were written for one machine: output paths are defaults you can change with arguments, and API keys are read from environment variables (`COMFY_CLOUD_API_KEY`, `PIKA_API_KEY`).

## Layout

- `game/`: the playable game, exactly as deployed (Canvas 2D, no engine).
- `pipeline/scripts/`: Blender, Comfy Cloud, Nano Banana and clean-up scripts.
- `pipeline/prompts/`: every prompt used for LTX takes and repaints.
- `pipeline/workflows/`: LTX-2.5 workflows in ComfyUI API format.

## Licence

Code: [MIT](LICENSE). Art and audio: [CC BY-NC 4.0](ASSETS-LICENSE.md), credit "Street courier by Amir Mushich".

Built by [Amir Mushich](https://amirmushich.com/?src=gh).
