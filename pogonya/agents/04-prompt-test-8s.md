# 04. Тест начала: первые 8 секунд, низкий пролёт над пробкой

Зачем: в прогоне на 30 с (см. README) пробка «плыла» — машины стояли поперёк полос, менялись и мазались.
Причины и что изменено:

1. С высоты в кадре сотни машин по несколько точек — модель рисует «пробку вообще» и перерисовывает её.
   Теперь камера стартует в 3–4 м над дорогой и летит над крышами к «Мустангу».
2. В серой модели машины были того же серого, что асфальт, без разметки. Теперь асфальт тёмный, разметка белая,
   машины пробки трёх светлых тонов, с тёмными стёклами и красными стоп-огнями.
3. В промпте прямо сказано: одна настоящая машина на каждый светлый блок, стоит на месте, в своей полосе.

## Настройки

`seedance_2_5`, `omni_reference`, `duration: 8`, `16:9`, `draft: true`, `generate_audio: true`.

Приложить: `@video1` — первые 8 с новой серой модели; `@image1` лист «Мустанга»; `@image2` лист полицейского SUV;
`@image3` Зейд; `@image4` Адди; `@image5` Сибби; `@image6` коп. Дрон-кадр авеню сверху не прикладывать:
начало больше не с высоты, картинка может утянуть камеру вверх.

## Промпт

```text
[Reference Roles]
@video1 is a fine blockout reference, a grey 3D previz of the entire shot. Preserve its camera path, framing, speed changes, vehicle positions, vehicle paths, blocking, timing, spatial layout and unbroken single-take continuity. Do not use its grey materials, flat marker tones, low-poly shapes, mannequins, blank facades or empty sky.
In @video1:
- the light-grey blocks with dark windows and red rear lamps, standing nose to tail in four lanes on the right, are the cars of a traffic jam. Each block is exactly one real car: same place, same size, same lane, same heading as its block, for as long as it is in frame. The three grey tones are only markers: render ordinary mixed paint colours, mostly silver, white, grey, dark blue and dark red. The red rear lamps are real lit brake lights;
- the single black block in the left lane of the jam is the Mustang; it really is gloss black; exactly one exists, and no other car in the jam is a black coupe;
- the black-and-white block with a red/blue roof bar is a police SUV; that livery and lightbar are real; exactly one police SUV appears in these seconds;
- the white lines on the dark road are real painted lane lines;
- the black figure at the Mustang's wheel, in the left seat, is Zade; the pink figure with red-orange hair in the front passenger seat is Addie; the olive figure in a black beanie in the middle of the back seat is Sibby; the dark-navy figure driving the police SUV is the patrol officer;
- the few grey cars on the left side of the avenue are moving city traffic, and grey figures are pedestrians.
@image1 defines the Mustang: a 1967 fastback, deep gloss-black paint, a smooth flat hood without a scoop, chrome bumpers and window trim, black five-spoke wheels with polished rims, triple-lens red tail lights. All views show one car. Do not take the grey backdrop or the three-car line-up.
@image2 defines the police SUV: a black utility SUV, white doors with black POLICE lettering, a red-and-blue roof lightbar, a black push bar. Do not take the grey backdrop or the line-up.
@image3 defines Zade: tousled black hair, a scar through one eyebrow, a black leather biker jacket.
@image4 defines Addie: long copper-red hair, a huge neon-pink puffer two sizes too big, worn open.
@image5 defines Sibby: slight and wiry, brown braids, a black knit beanie, a thick black scarf, an olive bomber jacket.
@image6 defines the patrol officer: heavyset, short grey hair, dark-navy uniform, silver badge. Voice: hoarse, commanding American.
@image3, @image4, @image5 and @image6 each define one person's face, hair, build and clothing. Do not take their grey backdrops, panel borders or multi-view layouts.

[Generation Goal]
Render the blockout animation of @video1 into the final film: one photoreal live-action shot, a single continuous cinema-drone take with no cuts of any kind. Downtown Seattle on a cold, clear April evening at golden hour. A drone skims low over the roofs of a gridlocked avenue toward a black 1967 Mustang trapped in the jam, as a police SUV races up the empty side and stops across its nose.
Look for the whole shot: stabilised live-action drone footage, a wide 84° view, soft highlight roll-off, fine film grain. Daylight balance 5600K: the low sun paints the top third of the towers amber while street level sits in cool blue open shade; clear sky, dry asphalt, white exhaust vapour curling from idling tailpipes in the cold. Every vehicle is a real production car: curved pressed-steel panels under dusty clear-coat, glass reflecting sky and buildings, rubber tyres seated in wheel arches, licence plates, brake lights glowing red and pooling on the asphalt.
The traffic jam is completely stationary. Every jam car stands dead still, wheels not turning, nose to tail, straight and parallel inside its painted lane, all facing away from the camera. No jam car drives, creeps, drifts, turns, changes shape, changes colour, appears, disappears or becomes another car. The jam cars only pass through the frame because the camera flies over them; they stay sharp, with no motion smear of their own.

[Stage 1] 0-4s
Look: 3-4 m above the road, just over the car roofs. Roofs, rear windows and glowing brake lights of real cars pass close under the lens: sedans, SUVs, a pickup, a van. Four lanes of them stretch ahead to the horizon in straight rows, a river of red brake lights. On the left, an elevated concrete monorail guideway runs on square columns along the median; beyond it the opposite lanes are almost empty. Both sides: 10-30-storey towers in pale limestone, tan precast concrete and dark glass mirroring the orange sky; street trees in fresh spring leaf, pedestrians in coats on the sidewalks.
Primary event: the drone glides forward over the standing jam as in @video1.
End state: the jam's rows fill the right half of frame; the black Mustang is visible ahead in the left lane of the jam; far ahead on the empty side a police lightbar flashes red and blue.

[Stage 2] 4-8s
Look: the same avenue and light. Board-marked concrete monorail columns streaked by rain, warm storefront glass, heads turning on the sidewalk. The Mustang's black paint is a dark mirror carrying the amber sky and the towers along its fastback roof and trunk; its chrome bumper catches the sun.
Primary event: the police SUV arrives on the empty side and stops angled across the Mustang's nose, its own nose dipping under braking; red and blue light sweeps over the black paint. The camera slides down along the Mustang's left side toward its front. Behind the SUV's windscreen the grey-haired officer leans into the wheel, a loudhailer microphone at his mouth.
End state: the camera low at the Mustang's front-left corner, the angled police SUV close beside it, lightbar colours pulsing on the black hood, the standing jam behind.

[Audio]
Dialogue language: American English. Diegetic sound only. No music. No subtitles.
0-4s: <the hum of a gridlocked city, idling engines passing under the lens, scattered horns, one siren wailing closer>
4-8s: <the siren swells and cuts to a chirp, heavy brakes squeal, the Mustang's V8 idles in a low lumpy burble>. From about 5s the officer speaks through the police loudhailer, amplified, metallic, echoing off the towers, the last word barked: {Black Mustang! Pull over and turn off the engine — now!}

[Maintain Consistency]
One continuous unbroken take matching @video1 from first frame to last: continuous camera motion, continuous space, real-time speed, no cuts, no jumps, no fades. Exactly one black Mustang, gloss black with chrome trim, a 1967 fastback from the first frame it is visible. Exactly one police SUV. The jam never moves: every jam car keeps its place, lane, heading, shape and colour. Golden hour, the same low sun direction, clear sky, dry asphalt. Every surface is photoreal live action.
```
