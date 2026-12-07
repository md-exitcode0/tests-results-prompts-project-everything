# Phoenix vs Hydra: shot-by-shot plan

90.0 s, 1920x1080, 60 fps, 5400 frames. No external assets. No text on screen.

## Renderer
A custom C++ / OpenGL 4.6 renderer, headless on the GPU. Geometry is sculpted as signed
distance fields and meshed, or built procedurally. Deferred lighting, moon shadows, Phoenix
point shadows, planar water reflections, volumetric fog, a grid fire and smoke solver, particle
and rigid-body simulation, depth of field, motion blur, bloom, lens flare. Sound is a second
C++ program that reads the event list the film simulation exports.

## Palette
Cold blue-green world. Warm gold only from the Phoenix (and its egg). Sickly green venom.
Pure white at the climax.

## Shots

| # | Time (s) | Beat | Camera | What happens |
|---|---|---|---|---|
| 1 | 0.0 - 6.0 | 1 | Still, low over water, looking down | One firefly. A vast shape and two dim eyes glide under it. The moon's reflection breaks. |
| 2a | 6.0 - 8.6 | 2 | Crane up and back | The drowned city revealed. A spark ignites inside the cracked moon. Ravens turn. |
| 2b | 8.6 - 10.6 | 2 | Tracking beside the meteor | Phoenix, wings folded, falling in a sheath of fire. |
| 2c | 10.6 - 12.8 | 2 | Low wide | Wings snap open above the water. Shockwave, bats, fish, deer, swinging lanterns. |
| 2d | 12.8 - 15.0 | - | Low angle looking up | The Hydra rises, water sheeting off. Seven heads unfold and roar. |
| 3a | 15.0 - 16.4 | 3 | Close on the Phoenix | White-coal eyes, feathers ruffle, cry. Anticipation. |
| 3b | 16.4 - 18.4 | 3 | Side wide | Dive and slash. Impact frame. The horned head comes off. |
| 3c | 18.4 - 19.9 | 3 | Follow the fall | Severed head snapping, hits water, hisses, sinks. |
| 3d | 19.9 - 23.0 | 3 | Close push-in on the stump | Bubbling flesh splits, two heads push through membrane, strands snap, scream. |
| 4 | 23.0 - 34.0 | 4 | One unbroken tracking shot | Chase through colonnades and under bridges. Heads smash columns, a bridge snaps, deer flee. |
| 5a | 34.0 - 35.4 | 5 | Low angle | Throat glows green, jaws drip. |
| 5b | 35.4 - 36.5 | 5 | Over the Phoenix | Venom stream, barrel roll. |
| 5c | 36.5 - 38.5 | 5 | Push toward statue | The king's face melts. Ravens scatter. |
| 6a | 38.5 - 39.8 | 6 | Silhouette against the moon | Phoenix climbs and turns. |
| 6b | 39.8 - 41.6 | 6 | Side | One pass, a burning line across three necks. A held beat, then they slide off. |
| 6c | 41.6 - 44.5 | 6 | Crane up | Six heads grow back at once. Eleven heads. |
| 7a | 44.5 - 45.5 | 7 | Mid | Phoenix cries. The water below bulges. |
| 7b | 45.5 - 49.0 | 7 | Slow-motion orbit | The crowned head catches it. Feathers everywhere. |
| 8 | 49.0 - 54.5 | 8 | Plunges after them | Murky green, bubbles, sunken ruins, the light going out. |
| 9 | 54.5 - 57.0 | 9 | Still | Black. Total silence. Embers on the surface. |
| 10a | 57.0 - 59.2 | 10 | Slow pull back | Boiling water, steam, embers spiralling in. |
| 10b | 59.2 - 62.0 | 10 | Crane up with it | Eruption. Twice the size. The swamp turns gold. |
| 11a | 62.0 - 63.5 | 11 | Swoop | Two heads burned off, four grow. |
| 11b | 63.5 - 64.7 | 11 | Close | The swarm clamps on. Death burst. |
| 11c | 64.7 - 65.7 | 11 | Low | Reborn larger. |
| 11d | 65.7 - 67.4 | 11 | Wide | The rusted sword ripped from the king and swung. |
| 11e | 67.4 - 68.5 | 11 | Under the dome | Temple dome thrown, Phoenix bursts through it. |
| 11f | 68.5 - 69.6 | 11 | Close on crown | Lightning strikes the crowned head. |
| 11g-j | 69.6 - 71.5 | 11 | Cuts of 0.5 s | Death, rebirth, more heads. |
| 12a | 71.5 - 74.2 | 12 | Crane from water level | A forest of 100 heads against a bird the size of the sky. |
| 12b | 74.2 - 75.8 | 12 | Pull far back | Both rear back. |
| 12c | 75.8 - 77.5 | 12 | Wide | Head-on clash. The cracked moon shatters. |
| 13a | 77.5 - 79.0 | 13 | Slow push | Wings fold, gold turns to white, sound sucks inward. |
| 13b | 79.0 - 80.5 | 13 | Wide | Supernova. Water to steam, fog to light. |
| 14 | 80.5 - 84.5 | 14 | Slow drift | White, then ash falling like snow on a dry, scorched, silent city. |
| 15 | 84.5 - 87.5 | 15 | Macro | A glowing egg. A tiny green head pushes out of the mud and blinks. |
| 16 | 87.5 - 90.0 | 16 | Follow the firefly | It drifts to a still pool; a ripple returns the world to frame 1. |

## Sound
Silence to a sub rumble, drums from the Hydra's rise, 140 bpm in the chase, heartbeat in slow
motion, muffled underwater, total silence at beat 9, full wall of drums, choir and layered roars
to the clash, then total silence after the supernova.
