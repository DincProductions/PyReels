<p align="center"><img src="https://raw.githubusercontent.com/DincProductions/PyReels/refs/heads/main/docs/media/pyreels.png" width="294" alt="PyReels"></p>

<h1 align="center">PyReels</h1>
<p align="center"><strong>Direct short animated films with Python and JSON.</strong><br>
1.4 Lite &nbsp; · &nbsp; Python 3.11+ &nbsp; · &nbsp; Local rendering &nbsp; · &nbsp; MP4</p>

<p align="center"><a href="#quickstart">Quickstart</a> · <a href="#ai-agents">AI agents</a> · <a href="#voice">Voice</a> · <a href="README.tr.md">Türkçe</a></p>

![Four animated PyReels portraits showing gaze, speech, facial hair and a turning character with a ponytail](docs/media/portraits.gif)

*Four shots from the [12-second portrait demo](projects/town/portrait14.json), shown side by side. The full sequence includes six shots.*

## Why PyReels?

A director asks for one change. “Let her glance away, then smile half a second later.” In PyReels, you can move the smile from `1.44` to `1.94` seconds in a text file. The actor, dialogue and camera settings stay in place. A teammate can review the timing change in Git before anyone renders the final cut.

PyReels combines stylized 3D characters, 2D graphics and audio in a local Python workflow. Use the desktop Studio to explore a scene, edit JSON directly, or let a coding agent operate the command line. The same project file travels between all three.

| Production need | What PyReels adds | Trade-off |
| --- | --- | --- |
| A recurring cast | Reuse age, build, clothing and facial settings across episodes. | Built-in characters have a stylized look. Imported rigs need their own facial controls. |
| Dialogue in several languages | Generate mouth animation from each local voice track. | Audio analysis estimates mouth shapes. Check timing on close-ups, especially with music or overlapping voices. |
| Frequent revisions | Review a contact sheet, render a draft and resume interrupted exports from cache. | Local 3D rendering needs a working OpenGL context. Higher resolutions take longer. |
| Automated production | Query supported actions and validate generated JSON before rendering. | A valid scene can still have poor framing or awkward motion. Review the preview. |

**Best fit** for recurring vertical series, educational clips and animated storyboards. Projects support up to **300 seconds**. We recommend **60 seconds or less** for quick revisions. For realistic cloth collisions, detailed hair simulation or photorealistic faces, plan for a dedicated 3D workflow.

## Quickstart

Install the published package from PyPI (Python 3.11 or newer):

```bash
pip install pyreels
```

For the repository demo:

Use Git and Python 3.11 or newer. Python 3.12 is a good starting point. Run these commands from a terminal with access to a graphics driver. No hosted AI service or paid API key is required for the demo.

```bash
git clone https://github.com/DincProductions/PyReels.git
cd PyReels
python -m venv .venv
```

Activate the environment and install the checked-out version using the commands for your platform.

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install .
```

**macOS / Linux**

```bash
source .venv/bin/activate
python -m pip install .
```

### Render the first six shots

Stay in the repository root. Check that `ready.render_3d` is true in the doctor report before continuing.

```bash
python -m pyreels doctor --json
python -m pyreels validate projects/town/portrait14.json --json
python -m pyreels preview projects/town/portrait14.json -o preview_out --width 270 --fps 12 --no-clip --json
```

Open the generated preview locally at `preview_out/preview.html`. The `--no-clip` option skips video encoding. To inspect motion, export a small MP4.

```bash
python -m pyreels render projects/town/portrait14.json --width 270 --height 480 --fps 12 -o demo.mp4 --json
```

Expect **demo.mp4** with 12 seconds of animation at 12 fps, or 144 frames. For a higher-resolution export, use `--width 1080 --height 1920 --fps 30` and a new output filename.

Prefer a window? Run `python -m projects.town.studio` and select **Karakter → Yüz ve saç demosu** in the Turkish interface.

## Direct a performance

![The same actor glances sideways, refocuses, blinks and smiles](docs/media/gaze.jpg)

*Opening shot at 0.00, 0.47, 0.83 and 1.73 seconds.*

Here are the relevant fields from the [first actor](projects/town/portrait14.json). Keyframe times are measured in seconds from the start of the shot.

```json
{
  "id": "lead",
  "character": { "preset": "woman", "build": "slim", "age": 29 },
  "action": "idle",
  "blinks": [0.83],
  "look": [[0, [-0.75, 0.25]], [0.45, [0.55, -0.31]], [1.2, [0, 0]]],
  "mood": [[0, "neutral"], [0.6, "focus"], [1.44, "happy"]]
}
```

To try the timing change, duplicate `portrait14.json` **in the same directory** so its relative audio paths still work. Change the first actor’s final mood key to `[1.94, "happy"]`. Validate and render the copy with a different output name. Compare the last half-second of shot one.

## AI agents

A coding agent with Git, a shell and Python can clone this public repository and operate PyReels through files. A text-only assistant can draft the JSON for you to run locally. Rendering also requires a compatible graphics environment.

**Copy this task into your agent**

```text
Clone https://github.com/DincProductions/PyReels.git into a new workspace.
Read README.md and AGENTS.md. Install the checkout in a virtual environment.
Run python -m pyreels doctor --json. If 3D is unavailable, report the blocker.
Inspect capabilities and schema with --json before choosing actions.
Copy projects/town/portrait14.json to projects/town/my_take.json.
In shot one only, delay the happy key from 1.44 to 1.94 seconds.
Validate my_take.json and fix any validation errors in the copy.
Render the copy at 270x480 and 12 fps to my_take.mp4.
Return the changed JSON path, the MP4 path and the final render status.
Keep the original intact. Do not publish or upload anything.
```

Discover the commands and fields supported by the installed version.

```bash
python -m pyreels capabilities --json
python -m pyreels schema --json
```

Check `valid` after validation. A render can return `ok: true` while its status is still `in_progress`. If paused, rerun the same render command with the same cache. Confirm `status: "complete"` and verify the MP4 exists before reporting success. See [AGENTS.md](AGENTS.md) for the wider workflow.

## Voice

Export a clean MP3 or WAV from ElevenLabs or another voice tool. Place it in the repository root as `speech.mp3` or substitute its actual path. PyReels analyzes the local recording and creates a speaking character project.

```bash
python -m pyreels lipsync project speech.mp3 --model woman -o film/project.json --json
python -m pyreels validate film/project.json --json
python -m pyreels render film/project.json --width 720 --height 1280 --fps 30 -o film.mp4 --json
```

Choose a preset with `--model` from `woman`, `man`, `girl`, `boy`, `teen`, `baby`, `elder_woman` or `elder_man`. Use a separate dialogue track for the clearest mouth movement.

---

[DincProductions](https://github.com/DincProductions) · [GitHub](https://github.com/DincProductions/PyReels) · [Issues](https://github.com/DincProductions/PyReels/issues)

