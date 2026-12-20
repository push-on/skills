# Shot design for generated cinematic stills

From the pack's shotlist-director skill, with the video-model parts removed. Use it for every `ai` cue that shows people in a place: a story beat, a hypothetical person, a historical moment. The output is a still (or a still per state) that the motion stage moves with a camera, so think like a director framing a held moment.

## Style prefix (lock once per video, put at the front of every cinematic prompt)

The default prefix, if the user has none:

```
Style: cinematic still, photorealistic, no 3D render look, no game engine.
Lighting: natural light only. Contre-jour backlight, camera on the shadow side, atmospheric haze. Key light from sky and windows only.
Colour: 60:30:10 (dominant / secondary / accent), using [palette.json accent] as the 10.
Lens: physical cine lens, [focal length] feel, shallow depth where it serves the subject.
Skin: real texture, pores, natural redness, catch-lights in the eyes.
Physics: correct contact shadows, nothing floating.
Composition: rule of thirds, leave room for [camera move] and for a caption on the [left/right] if planned.
Continuity: same characters, wardrobe, props and set as the previous approved frame.
```

For a stylised world (Iman red-and-black art, Vox collage, cartoon), replace the prefix with that world's style formula from the style folders. The film grammar below still applies.

## Directing a single frame

- **Block it.** Say where each person is relative to the room and to each other ("she sits across from him in the diner booth, knees almost touching under the table"), not "they sit and talk". Geo-spatial detail gives coherent space.
- **Act it in one frozen beat.** Give the specific gesture of the moment, not the emotion word. "Her eyes drop to the table, jaw tight" beats "she looks sad". Restraint by default; big emotion only when the line earns it.
- **Name the shot.** Size (wide / medium / close / macro), lens feel, camera height, and why it is there. "Low angle, 35 mm, waist up, as she realises."
- **Light it in the prompt.** Where the window is, where the sun is, what the haze does, which colour dominates.
- **Carry continuity.** Bring forward character state (wet hair, the same scar, the same coat) and emotional carry from the previous scene. Chain the previous approved still as the style and cast reference.
- **Character bible.** Define each recurring person once (age, hair, wardrobe, one distinctive detail) and paste the same line into every prompt that has them.

## Subject coverage

Generating a new shot of the same character works: wide → medium → macro eyes ("only his eyebrows and eyes, dead serious, staring at the camera"). Generating a camera move on a *layout* scene (zoom into card 1, keep the rest) does not. It recomposes the layout. Do layout framing as a crop of the approved still, or as a camera move in the motion stage.

## From shot to motion

Note the intended camera move in storyboard.md (slow push-in, pan toward the caption side, crane from low to top-down). The motion stage builds it. If the move is large, generate extra canvas (see [layered-stills.md](../layered-stills.md), camera headroom).
