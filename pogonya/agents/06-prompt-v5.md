# 06. Промпт, версия 5: исправление ухода в переулок (не проверено)

В прогоне версии 4 (см. README) на 21,5–25,5 с модель бросила серую модель и повела «Мустанг» в переулок раньше
времени, с ракурса картинки-референса переулка. Здесь три правки:

1. Картинка переулка больше не прикладывается; переулок описан только словами (кирпич, лестницы, баки, фонарь).
2. Этап 7 прямо говорит: вся сцена на открытой улице, переулка ещё не видно, машина едет прямо.
3. Этап 8: вход в переулок появляется только с 24-й секунды, камера в переулок не заходит.
4. Язык реплик: в прогоне версии 4 коп и Зейд заговорили по-китайски (модель перевела реплики). Теперь перед
   каждой репликой стоит «Dialogue language: American English … says in American English» — так советует
   инструкция к Seedance 2.5 именно на этот случай.

Серая модель та же: `out/render_clay.mp4`. Настройки те же: `seedance_2_5`, `omni_reference`, `duration: 30`,
`16:9`, `draft: true`, `generate_audio: true`.

Приложить по порядку: `@video1` — `out/render_clay.mp4`; `@image1` лист «Мустанга»; `@image2` лист полицейского SUV;
`@image3` Зейд; `@image4` Адди; `@image5` Сибби; `@image6` коп. Всего 1 видео и 6 картинок.

Если уход в переулок повторится и без картинки, следующая мера — в серой модели на 22,5–24 с держать камеру
выше (как в версии 3) и подлетать к машине сбоку, а не сзади.

## Промпт

```text
[Reference Roles]
@video1 is a fine blockout reference, a grey 3D previz of the entire shot. Preserve its camera path, framing, speed changes, vehicle positions, vehicle paths, suspension motion, blocking, timing, spatial layout and unbroken single-take continuity. Do not use its grey materials, flat marker tones and colours, low-poly shapes, mannequins, blank facades or empty sky.
In @video1:
- the light-grey blocks with dark windows and red rear lamps, standing nose to tail in four lanes on the avenue, are the cars of a traffic jam. Each block is exactly one real car: same place, same size, same lane, same heading as its block, for as long as it is in frame. The three grey tones are only markers: render ordinary mixed paint colours, about half of them light (white, silver, pale grey), the rest grey, dark blue and dark red. The red rear lamps are real lit brake lights;
- the white lines on the dark road are real painted lane lines;
- the single black block in the left lane of the jam, a black fastback, is the Mustang; it really is gloss black; exactly one exists, and no other car in the jam is a black coupe;
- the black-and-white blocks with a red/blue roof bar are the four police SUVs; that livery and lightbar are real; for the first 20 seconds exactly one police SUV is in frame, the other three appear later on the side streets;
- the black figure at the Mustang's wheel, in the left seat, is Zade;
- the pink figure with red-orange hair in the front passenger seat is Addie; the neon-pink puffer and copper-red hair are real;
- the olive figure in a black beanie in the middle of the back seat is Sibby; the olive jacket and black beanie are real;
- the dark-navy figure driving the first police SUV is the patrol officer;
- the purple block is a civilian SUV and the yellow block is a sedan; those two colours are only markers: render the SUV dark charcoal-grey and the sedan pale silver;
- the few grey vehicles on the empty side of the avenue and along the side-street kerbs are city traffic and parked cars, and grey figures are pedestrians.
@image1 defines the Mustang: a 1967 fastback, deep gloss-black paint, a smooth flat hood without a scoop, chrome bumpers and window trim, black five-spoke wheels with polished rims, triple-lens red tail lights. All views show one car. Do not take the grey backdrop or the three-car line-up.
@image2 defines all four police SUVs: a black utility SUV, white doors with black POLICE lettering, a red-and-blue roof lightbar, a black push bar. Do not take the grey backdrop or the line-up.
@image3 defines Zade: tousled black hair, a scar through one eyebrow, one dark-brown and one pale-blue eye, a black leather biker jacket. Voice: low, dry, unhurried American baritone.
@image4 defines Addie: long copper-red hair, a huge neon-pink puffer two sizes too big, worn open.
@image5 defines Sibby: slight and wiry, large brown eyes, brown braids, a black knit beanie, a thick black scarf, an olive bomber jacket. Voice: light, flat, deadpan American.
@image6 defines the patrol officer: heavyset, short grey hair, dark-navy uniform, silver badge. Voice: hoarse, commanding American.
@image3, @image4, @image5 and @image6 each define one person's face, hair, build and clothing. Do not take their grey backdrops, panel borders or multi-view layouts, and do not interchange these people's faces, clothing, seats or lines.

[Generation Goal]
Render the blockout animation of @video1 into the final film: one photoreal live-action shot, a single continuous cinema-drone take with no cuts of any kind. A police chase in downtown Seattle on a cold, clear April evening at golden hour: a black 1967 Mustang with three people inside, found by a low-flying drone in a gridlocked avenue and boxed in by police, spins around and runs, nearly rolls in a corner, then vanishes into a brick alley and kills its lights while the police scream past. The Mustang stays in frame throughout.
Look for the whole shot: stabilised live-action drone footage, a wide 75° view in flight easing to a tight 36° view at the windscreen, natural motion blur, soft highlight roll-off, fine film grain. Daylight balance 5600K: the low sun paints the top third of the towers amber while street level sits in cool blue open shade; clear sky, haze of 15% toward the bay, dry asphalt, white exhaust vapour curling from idling tailpipes in the cold. Every vehicle is a real production car: curved pressed-steel panels under dusty clear-coat, glass reflecting sky and buildings, rubber tyres seated in wheel arches, licence plates, brake lights glowing red and pooling on the asphalt. Every person has real skin with pores and wet, living eyes.
The traffic jam is completely stationary. Every jam car stands dead still, wheels not turning, nose to tail, straight and parallel inside its painted lane, all facing the same way. No jam car drives, creeps, drifts, turns, changes shape, changes colour, appears, disappears or becomes another car. The jam cars only pass through the frame because the camera moves; they stay sharp, with no motion smear of their own.

[Stage 1] 0-4s
Look: 3-4 m above the road, just over the car roofs. Roofs, rear windows and glowing brake lights of real cars pass close under the lens: sedans, SUVs, a pickup, a van. Four lanes of them stretch ahead to the horizon in straight rows, a river of red brake lights. On the left, an elevated concrete monorail guideway runs on square columns along the median; beyond it the opposite lanes are almost empty. Both sides: 10-30-storey towers in pale limestone, tan precast concrete and dark glass mirroring the orange sky; street trees in fresh spring leaf, pedestrians in coats on the sidewalks.
Primary event: the drone glides forward over the standing jam as in @video1.
End state: the jam's rows fill the right half of frame; the black Mustang is visible ahead in the left lane of the jam; far ahead on the empty side a police lightbar flashes red and blue.

[Stage 2] 4-7s
Look: the same avenue and light. Board-marked concrete monorail columns streaked by rain, warm storefront glass, heads turning on the sidewalk. The Mustang's black paint is a dark mirror carrying the amber sky and the towers along its fastback roof and trunk; its chrome bumper catches the sun.
Primary event: the police SUV arrives on the empty side and stops angled across the Mustang's nose, its own nose dipping under braking; red and blue light sweeps over the black paint. The camera slides down along the Mustang's left side toward its front. Behind the SUV's windscreen the grey-haired officer leans into the wheel, loudhailer microphone at his mouth; on his last word he jabs the microphone forward, sits back and reaches for his door handle, certain it is over.
End state: the camera low at the Mustang's front-left corner, the angled police SUV close beside it, lightbar colours pulsing on the black hood, the standing jam behind.

[Stage 3] 7-11s
Look: everything stands still, the one slow moment of the shot, as the camera sweeps around the Mustang's nose and pushes in close to its windscreen, an arm's length above the hood. Clean glass with a soft band of sky reflection along its top edge only; beneath it three faces read clearly, lit by cool shade with warm bounce off the hood, red and blue flashes crossing their skin twice a second. Addie sits camera-left, Zade at the wheel camera-right, Sibby between and behind them.
Performance: each hides fear a different way, and their reactions arrive a beat apart.
Zade, black leather jacket and scarred brow, is the stillest thing on the street: elbow on the door, right hand resting on the wheel, head motionless while only his eyes track the officer. His eyes flick to the rear-view mirror a beat before his head follows; his head turns toward the empty lanes, measuring the gap; for a split second his gaze drops to Addie's hand. He speaks quietly without turning to her, one corner of his mouth lifting; his right hand lowers to the gear lever, his shoulders settle, one slow blink.
Addie, swallowed by the neon-pink puffer, pushes its too-long sleeve off her hand and grips the grab handle above her door, eyes locked on the police SUV, blinking fast. At the officer's shouted last word her shoulders jump and her head snaps toward Zade, searching his face; a sharp breath in, left palm flat on the dashboard.
Sibby, black beanie and black scarf up to her nose, leans forward between the seats, elbows on both seatbacks, enjoying the show: her eyes dart from the officer to Zade and back, her head tilts at the loudhailer, one finger hooks the scarf down to reveal a grin.
Primary event: Zade decides and warns them.
End state: the windscreen fills about two-thirds of the frame width, three faces large and sharp, Zade's hand on the gear lever.

[Stage 4] 11-14s
Look: thick white tyre smoke boils out of the Mustang's rear arches and rolls across the lanes, amber where the sun hits it, pulsing red and blue from the lightbar; two curved black rubber arcs stay on the asphalt; chrome flashes as the tail swings. The smoke hangs and drifts slowly, the black car always visible at its edge. Inside, Zade looks over his left shoulder, wheel at full lock; Addie is thrown toward her door, eyes squeezing shut then opening; Sibby is flung back into her seat. The officer freezes open-mouthed, drops the microphone so it swings on its coiled cord, and grabs the wheel with both hands.
Primary event: the Mustang's 180° turn and escape down the empty lanes, as in @video1.
End state: the Mustang 15 m away and leaving, an arc of smoke and tyre marks behind it, the police SUV surging in from the lower edge of frame.

[Stage 5] 14-18s
Look: same avenue and light; worn lane paint and tar seams streak past, lightbar reflections race along the police SUV's black-and-white flanks.
Primary event: the accelerating police SUV cuts across the lane of the dark charcoal civilian SUV with half a metre to spare; the civilian SUV brakes hard, nose diving, brake lights flaring, and drops back. The camera then sinks to the road and passes beneath the police SUV from rear bumper to front: a real underbody of exhaust pipe, driveshaft, differential, suspension arms and road grime, spinning tyres either side, coarse asphalt streaming just under the lens, red and blue flicker on the road. Daylight stays visible ahead under the front bumper the whole time, the Mustang's red tail lights framed in that gap.
End state: the lens just above the asphalt ahead of the police SUV's nose, the Mustang's tail lights 9 m ahead at centre frame.

[Stage 6] 18-21s
Look: the corner where the avenue meets a narrower side street: grey granite kerb, painted crosswalk, a cast-iron manhole cover, the first brick building on the corner.
Primary event: the Mustang brakes from 80 to 50 km/h, nose diving, brake lights blazing, and turns right too fast. Its body rolls hard to the outside and the whole weight drops onto the two left tyres, whose sidewalls fold and howl. Both right-side wheels lift 20 cm clear of the asphalt and hang at full suspension droop, still spinning, road and daylight visible beneath them, for one full second while the horizon stays level. Then the right side slams down, the springs compress, the body rocks once and settles, dust kicks from the tyres. Through the side glass Addie's fist is tight on the grab handle, her head ducked into the pink collar; Zade's shoulders rise and his arms lock straight, the single crack in his calm, and as the wheels land he lets out a breath.
End state: the Mustang on all four wheels, seen from behind and above, accelerating between brick facades.

[Stage 7] 21-24s
Look: a two-lane side street in the same golden hour, between 5-10-storey buildings of red and ochre brick and carved limestone with soot in the mortar lines; tall sash windows with stone sills and lintels, some lit warm; projecting cornices with dentils; black iron fire escapes zigzagging down the facades; painted shop signs, canvas awnings, a neon sign in a window; real parked cars along both kerbs; street trees with thin dark branches and small fresh spring leaves stirring in the wind; granite kerbs, parking meters, a red fire hydrant, cast-iron manhole covers, cracked asphalt with tar patches. The low sun rakes across from one side: upper floors glow amber, the roadway lies in cool blue shade, shafts of sunlight cut across the road at gaps between buildings.
The whole stage stays on this open two-lane street, as in @video1: sky above, parked cars on both sides, the road running straight ahead.
Primary event: a pale silver sedan noses out of a narrow driveway on the right, brakes hard, nose dipping, and stops 30 cm behind the Mustang's rear bumper as it passes. Then the drone drops and closes in on the Mustang's rear-left quarter until the car is large in the lower half of frame: wet-looking black paint streaked with amber reflections, chrome bumper, triple red tail lights, and through the rear glass three heads from behind, black hair at the wheel on the left, a black beanie in the middle, copper-red hair above a pink collar on the right.
End state: the Mustang large and close, seen from just behind its rear-left corner, still driving straight down the middle of this wide two-lane street between rows of parked cars; far ahead a second police SUV comes head-on, lightbar flashing. No alley is visible yet and the Mustang has not turned.

[Stage 8] 24-27s
Look: only now a narrow alley mouth opens in the left-hand building line, seen from above and from the street outside it. The alley is a 3.5 m slot between two brick buildings: dark red-brown brick, black iron fire escapes and catwalks crossing overhead, steel dumpsters, stacked flattened cardboard, cracked asphalt with a drain grate, one warm wall lantern glowing amber in the shade.
Primary event: Zade's eyes cut left to the gap before his head does; the Mustang brakes hard, brake lights flaring, and darts left into the alley while the camera lifts away from it, stays out over the street and overshoots the turn, as the police do; the camera never enters the alley. Two police SUVs, one from each direction, blast past the alley mouth, red and blue light sweeping across the brick; the officer stares straight ahead.
End state: looking down from 7 m at the alley slot, the Mustang's brake lights glowing deep inside; below the camera the two police SUVs pass each other and pull apart.

[Stage 9] 27-30s
Look: the camera rises straight up past the cornices to 35 m. Flat roofs of black tar and pale gravel with tar-paper seams and patched membrane, brick parapets capped with stone and metal flashing, galvanised vents and ducts, air-conditioning units, skylights, stair bulkheads, round wooden water tanks on steel frames. The last sunlight skims the parapets and tanks and throws long shadows across the gravel; the streets below are blue-grey shadow; beyond stand the avenue's towers, the bay and the orange sky.
Primary event: deep in the alley the Mustang rolls to a stop and its brake lights and headlights go dark, a black car in a dark slot. Out on the streets four police lightbars shrink away in different directions.
End state: rooftops, the dark slot with the dark car in it, red-and-blue lights receding, the camera still drifting upward as the shot ends.

[Audio]
Dialogue language: American English for every spoken line. Exactly three spoken lines in the whole film, each said once, word for word as written. Diegetic sound only. No music. No subtitles.
0-4s: <the hum of a gridlocked city, idling engines passing under the lens, scattered horns, one siren wailing closer>
4-8s: <the siren swells and cuts to a chirp, heavy brakes squeal, the Mustang's V8 idles in a low lumpy burble>. From about 5s. Dialogue language: American English. The patrol officer says in American English through the police loudhailer, amplified, metallic, echoing off the towers, the last word barked: {Black Mustang! Pull over and turn off the engine — now!}
8-11s: <the street falls quiet: V8 idle, the tick of the lightbar>. At about 10s. Dialogue language: American English. Zade says in American English inside the car, low, calm, dry, almost amused: {Hold on, ladies.} <the gear lever clunks>
11-14s: <the V8 roars to full throttle, a long rising tyre squeal, the siren snaps back on>
14-18s: <a long angry horn blast and screeching brakes from the civilian SUV; police engine and siren close and loud>. At about 17s. Dialogue language: American English. Off-screen from inside the Mustang ahead, Sibby says in American English, flat and deadpan, unimpressed: {He already sucks.}
18-21s: <brake squeal, tyres howling through the corner, a heavy thud of suspension landing, throttle>
21-24s: <the sedan's brakes shriek; the V8 echoes between brick walls; a second siren rises ahead>
24-27s: <a hard brake squeal, the V8's bark slapping off the alley walls, two sirens whipping past with a falling pitch>
27-30s: <the engine drops to idle and cuts out; sirens thin and fade across the city; rooftop wind>

[Maintain Consistency]
One continuous unbroken take matching @video1 from first frame to last: continuous camera motion, continuous space, real-time speed, no cuts, no jumps, no fades. Exactly one black Mustang, gloss black with chrome trim, its lights on until it parks in the alley. Exactly three occupants, each keeping the same face, hair, clothing and seat: Zade driving in the left seat, Addie in the front passenger seat, Sibby in the middle of the back seat. Exactly four identical police SUVs, one officer driving the first; only one of them in frame before the side street. The jam never moves: every jam car keeps its place, lane, heading, shape and colour. Directions of travel and the left-right layout of every street stay as in @video1. One time of day in every stage: golden hour, the same low sun direction, clear sky, dry asphalt. Every surface is photoreal live action; all traffic stays present and solid at every distance. Every spoken word is American English.
```
