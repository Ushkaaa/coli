# 03. Финальный промпт: один кадр 30 с, Seedance 2.5

## Настройки

| Параметр | Значение |
|---|---|
| Модель | `seedance_2_5` (Higgsfield) |
| Режим | `omni_reference` |
| Длительность | `30` (целое; превиз 29,8 с, последние 0,2 с модель дотянет подъёмом) |
| Соотношение сторон | `16:9`, как у превиза (не `auto`) |
| Разрешение | проба: `draft: true` (480p, доводка в течение 7 дней) или `720p`; финал `1080p`, `bitrate_mode: high` |
| Звук | `generate_audio: true` (реплики и шумы в блоке [Audio]) |
| `start_image` / `end_image` | не использовать (см. заметки) |

Что приложить и в каком порядке (теги в промпте идут по порядку загрузки):

| № | Тег | Файл | Роль |
|---|---|---|---|
| 1 | `@video1` | серый блокаут всего кадра, ~29,8 с, 24 fps, 16:9 (`video_references`) | камера, пути, тайминг, расстановка |
| 2 | `@image1` | `referensy/mustang-list-0fbf80c4.jpg` | «Мустанг» |
| 3 | `@image2` | `referensy/policiya-list-3d7c3640.jpg` | полицейский SUV (все четыре) |
| 4 | `@image3` | `referensy/zejd-list-kozhanka-bbf0bbe4.jpg` | Зейд |
| 5 | `@image4` | `referensy/addi-list-pukhovik-2dcd538b.jpg` | Адди |
| 6 | `@image5` | `referensy/sibbi-list-4e36551e.jpg` | Сибби |
| 7 | `@image6` | `referensy/kop-list-549a008a.jpg` | коп |
| 8 | `@image7` | `referensy/lok-dron-avenyu-0380a519.jpg` | авеню с высоты: только архитектура, материалы, свет |
| 9 | `@image8` | `referensy/lok-pereulok-603f1b5f.jpg` | переулок: только материалы и свет |

Не прикладывать: `lok-5-avenyu-3f87cba5.jpg` (авеню с уровня улицы), `mustang-geroj-…`, `policiya-geroj-…` — это готовые сцены со своим ракурсом.

Все картинки идут как `image_references`. Итого 1 видео + 8 картинок.

## Финальный промпт

```text
[Reference Roles]
@video1 is a fine blockout reference: a grey 3D previz of the entire shot. Preserve its camera position, camera path, framing, speed changes, vehicle paths, body roll and suspension motion, blocking, timing, spatial layout and its unbroken single-take continuity from first frame to last. Do not use its grey clay materials, flat marker colours, low-poly shapes, mannequin figures, blank facades or empty sky.
Marker mapping in @video1:
- The darkest block, a black fastback, is the Mustang, Zade's car. It really is gloss black. Exactly one exists.
- The black-and-white blocks with a red/blue roof bar are the police SUVs, four in total. The black-and-white livery and red-and-blue lightbar are real.
- The black figure at the Mustang's steering wheel, in the left seat, is Zade.
- The pink figure with red-orange hair in the front passenger seat is Addie. Her puffer really is neon pink and her hair really is copper-red.
- The olive figure in a black beanie in the middle of the back seat is Sibby. The olive jacket and black beanie are real.
- The dark-navy figure driving the first police SUV is the patrol officer.
- The purple block is a civilian SUV. Purple is only a marker: render it as a dark charcoal-grey SUV.
- The yellow block is the sedan that noses out of a side driveway. Yellow is only a marker: render it as a pale silver four-door sedan.
- Every other grey vehicle block is ordinary city traffic; grey figures on the sidewalks are pedestrians.
@image1 defines the Mustang: a 1967 fastback in deep gloss-black paint, chrome bumpers and window trim, chrome sill strip, black five-spoke wheels with polished rims, round headlights in a blacked-out grille, triple-lens red tail lights, louvred rear-pillar vents. All three views show one car. Do not take the grey studio backdrop or the three-car line-up.
@image2 defines the police SUV: a full-size black utility SUV with white doors, bold black POLICE lettering on the white, a red-and-blue roof lightbar, a black push bar, black steel wheels. All views show one vehicle type, used for all four police SUVs. Do not take the grey studio backdrop or the line-up.
@image3 defines Zade's face, hair, build and clothing: tousled black hair, a vertical scar through one eyebrow, one dark-brown eye and one pale-blue eye, stubble, a black leather biker jacket over a black T-shirt, tattooed forearms. Voice: low, dry, unhurried American baritone. Do not take the grey backdrop, panel borders or multi-view layout.
@image4 defines Addie's face, hair and clothing: long straight copper-red hair, freckles, grey-green eyes, a huge neon-pink puffer jacket two sizes too big, worn open over a cream top. Do not take the backdrop, panel borders or multi-view layout.
@image5 defines Sibby's face, hair and clothing: a slight, wiry woman with large brown eyes, brown braids, a black knit beanie, a thick black knit scarf, an olive bomber jacket over a lilac hoodie. Voice: light, flat, deadpan American. Do not take the grey backdrop, panel borders or multi-view layout.
@image6 defines the patrol officer's face, build and uniform: heavyset, short grey hair, dark-navy uniform with a silver badge. Voice: hoarse, commanding American. Do not take the grey backdrop, panel borders or multi-view layout.
Do not interchange these four people's faces, clothing, seats or lines.
@image7 defines the avenue's architecture, facade materials, monorail guideway, traffic density and golden-hour light only, as seen from the air in the opening seconds. Do not use its composition, camera position, vehicles or people.
@image8 defines the alley's materials and light only: dark red-brown brick, black iron fire escapes, dumpsters, one warm wall lantern. Do not use its composition, its ground-level camera angle, the car in it or the street beyond it.

[Generation Goal]
Render the blockout animation of @video1 into the final film: one photoreal live-action shot, a single continuous cinema-drone take, with no cuts of any kind. A police chase in downtown Seattle on a cold, clear April evening at golden hour. The central subject is the black 1967 Mustang with three people inside: gridlocked on a wide avenue and boxed in by police, it spins around and runs, nearly rolls in a corner, and finally escapes by braking into a brick alley and switching its lights off while the police scream past. The Mustang stays in frame throughout.
Look for the whole shot: stabilised live-action drone footage, the lens constantly gliding, a wide 84° view in flight easing to a natural 47° view at the windscreen. Natural motion blur on wheels and passing surfaces, soft highlight roll-off, fine film grain, gentle flare when the lens meets the sun. Daylight balance 5600K: the low sun paints the top third of the towers amber while street level sits in cool blue open shade with long shadows; clear sky, pale gold at the horizon; thin haze of 15% toward the bay; dry asphalt; cold air, so white exhaust vapour curls from idling tailpipes. Every vehicle is a real production car: curved pressed-steel panels with dusty clear-coat, glass carrying reflections of sky and buildings, rubber tyres seated in wheel arches, licence plates, headlights on, brake lights glowing red and pooling on the asphalt. Every person has real skin with pores and wet, living eyes.

[Stage 1] 0-3.5s
Look: from high above, a canyon of 10-30-storey towers in pale limestone, tan precast concrete with deep window grids and dark glass curtain wall mirroring the orange sky; flat roofs crowded with vents and mechanical units. An elevated concrete monorail guideway on square columns runs down the median. Camera-right, four lanes are locked solid: hundreds of cars, roofs and windscreens glinting, a river of red brake lights. Camera-left, four lanes are almost empty. Street trees in fresh spring leaf, pedestrians in coats, the bay glittering under the sun.
Primary event: the drone dives toward the jam while far ahead, on the empty side, a police SUV runs toward camera at 80 km/h, lightbar strobing red and blue, the few oncoming cars pulling to the kerb.
End state: the jam fills the frame, the black Mustang centred in it, police lights at the top of frame.

[Stage 2] 3.5-7s
Continue from the previous stage: same avenue, same light, now at car height.
Look: board-marked concrete monorail columns streaked by rain, warm storefront glass at ground level, heads turning on the sidewalk. The Mustang's black paint is a dark mirror carrying the amber sky and the towers along its hood and fastback roof; its chrome bumper catches the sun.
Primary event: the police SUV brakes hard, nose dipping, and stops angled across the Mustang's nose; red and blue light sweeps over the black hood and windscreen. Behind the SUV's windscreen the grey-haired officer in navy leans into the wheel, left hand on it, loudhailer microphone at his mouth; on his last word he jabs the microphone forward, sits back and reaches for his door handle, certain it is over.
End state: the Mustang large from its rear-left quarter, the angled police SUV beyond it, lightbar colours pulsing on the hood.

[Stage 3] 7-11s
Continue: everything stands still; this is the one slow moment of the shot.
Look: the camera sweeps around the Mustang's nose to its windscreen. Clean glass with a soft band of sky reflection along its top edge only; beneath it the three faces read clearly, lit by cool shade with warm bounce off the hood, red and blue flashes crossing their skin twice a second. Addie sits camera-left, Zade at the wheel camera-right, Sibby between and behind them.
Performance: each hides fear in a different way, and their reactions arrive a beat apart.
Zade, black leather jacket and scarred brow, is the stillest thing on the street: elbow on the door, right hand resting on the wheel, head motionless while only his eyes track the officer. His eyes flick to the rear-view mirror a beat before his head follows; then his head turns toward the empty lanes, measuring the gap, and for a split second his gaze drops to Addie's hand. He speaks quietly without turning to her, one corner of his mouth lifting; his right hand lowers to the gear lever, his shoulders settle, one slow blink.
Addie, swallowed by the neon-pink puffer, pushes its too-long sleeve back off her hand and grips the grab handle above her door. Her eyes stay locked on the police SUV, blinking fast; at the officer's shouted last word her shoulders jump and her head snaps toward Zade, searching his face; a sharp breath in, left palm flat on the dashboard.
Sibby, black beanie and black scarf up to her nose, leans forward between the seats with her elbows on both seatbacks, enjoying the show: her eyes dart from the officer to Zade and back, her head tilts at the loudhailer, she hooks the scarf down with one finger to reveal a grin, then lets go of the seatbacks.
Primary event: Zade decides and warns them.
End state: the windscreen fills about 60% of the frame width, three faces readable, Zade's hand on the gear lever.

[Stage 4] 11-14s
Look: the Mustang squats on its rear springs and launches, rear tyres spinning. Thick white tyre smoke boils out of the rear arches and rolls across the lanes, amber where the sun hits it and pulsing red and blue from the lightbar; two curved black rubber arcs are laid on the asphalt; the tail swings wide and fishtails once, chrome flashing. The smoke hangs and drifts slowly and the black car stays visible at its edge. Inside, Zade looks over his left shoulder with the wheel at full lock, Addie is thrown toward her door, eyes squeezing shut then opening, Sibby is flung back into the rear seat. The officer freezes open-mouthed for an instant, drops the microphone so it swings on its coiled cord, and grabs the wheel with both hands.
Primary event: the Mustang's 180° turn through the gap in the median and away down the empty lanes, as in @video1.
End state: the Mustang 15 m away and leaving, an arc of smoke and tyre marks behind it, the police SUV surging in from the lower edge of frame.

[Stage 5] 14-18s
Continue: same avenue and light, smoke still hanging behind.
Look: worn lane paint and tar seams streak past, monorail columns flick by, towers blur. The police SUV accelerates to 80 km/h, body squatting, lightbar reflections racing along its black-and-white flanks.
Primary event: the police SUV cuts across the lane of the dark charcoal civilian SUV with half a metre to spare; the civilian SUV brakes hard, nose diving, brake lights flaring, swerves aside and drops back. The camera then sinks to the road and passes beneath the police SUV from rear bumper to front: a real underbody of exhaust pipe, driveshaft, differential, suspension arms and road grime, spinning tyres either side, coarse asphalt streaming just under the lens, red and blue flicker on the road. Daylight stays visible ahead under the front bumper the whole time, with the Mustang's red tail lights framed in that gap.
End state: the lens just above the asphalt ahead of the police SUV's nose, the Mustang's tail lights 9 m ahead at centre frame, at 85 km/h.

[Stage 6] 18-21s
Look: the corner where the avenue meets a narrower side street: grey granite kerb, painted crosswalk, a cast-iron manhole cover, the first brick building on the corner.
Primary event: the Mustang brakes from 80 to 50 km/h, nose diving, brake lights blazing, and turns right too fast. Its body rolls hard to the outside; the whole weight drops onto the two left tyres, whose sidewalls fold and howl; both right-side wheels lift 20 cm clear of the asphalt and hang at full suspension droop, still spinning, road and daylight visible beneath them, for one full second while the horizon stays level. Then the right side slams down, the springs compress, the body rocks once and settles, dust kicks from the tyres and it accelerates. Through the side glass Addie's fist is tight on the grab handle, her head ducked into the pink collar; Zade's shoulders rise and his arms lock straight, the single crack in his calm, and as the wheels land he lets out a breath.
End state: the Mustang on all four wheels, seen from behind and above, running between brick facades.

[Stage 7] 21-24s
Continue: the side street, same golden hour.
Look: a two-lane street between 5-10-storey buildings of red and ochre brick and carved limestone with soot in the mortar lines; tall sash windows with stone sills and lintels, some lit warm; projecting cornices with dentils; black iron fire escapes zigzagging down the facades; painted shop signs, canvas awnings, a neon sign in a window; real parked cars along both kerbs; street trees with thin dark branches and small fresh spring leaves stirring in the wind; granite kerbs, parking meters, a red fire hydrant, cast-iron manhole covers, cracked asphalt with tar patches. The low sun rakes across from one side: upper floors glow amber, the roadway lies in cool blue shade, shafts of sunlight cut across the road at gaps between buildings.
Primary event: a pale silver sedan noses out of a narrow driveway on the right, brakes hard, nose dipping, and stops 30 cm behind the Mustang's rear bumper as it passes; the camera flies over the sedan's hood.
End state: the Mustang centred; far ahead a second police SUV comes head-on in the oncoming lane at 95 km/h, lightbar flashing; ahead on the left, the narrow dark mouth of a brick alley.

[Stage 8] 24-27s
Look: the alley is a 3.5 m slot between two brick buildings: dark red-brown brick, black iron fire escapes and catwalks crossing overhead, steel dumpsters, stacked flattened cardboard, cracked patched asphalt with a drain grate, one warm wall lantern glowing amber in the shade.
Primary event: Zade's eyes cut left to the gap before his head does; the Mustang brakes from 84 to 40 km/h, brake lights flaring, tail stepping out slightly, and darts left across the oncoming lane into the alley. The camera overshoots the turn as the police do, swinging wide over the far sidewalk. Two police SUVs, one from each direction, blast past the alley mouth, their red and blue light sweeping across the brick; the officer drives by staring straight ahead.
End state: looking down from 7 m at the alley slot with the Mustang's brake lights glowing deep inside; below the camera the two police SUVs pass each other and pull apart.

[Stage 9] 27-30s
Look: the camera rises straight up past the cornices to 35 m. Flat roofs of black tar and pale gravel with tar-paper seams and patched membrane, brick parapets capped with stone and metal flashing, galvanised vents and ducts, air-conditioning units, skylights, stair bulkheads, round wooden water tanks on steel frames, antennas. The last sunlight skims the parapets and tanks and throws long shadows across the gravel; the streets below are blue-grey shadow; beyond stand the avenue's towers and the monorail, then the bay and the orange sky.
Primary event: deep in the alley the Mustang rolls to a stop and its brake lights and headlights go dark, a black car in a dark slot. Out on the streets the police lightbars shrink away in different directions: the two that passed, a third on the avenue, a fourth beyond the alley.
End state: rooftops, the dark slot with the dark car in it, red-and-blue lights receding, the camera still drifting upward as the shot ends.

[Audio]
Dialogue language: American English. Diegetic sound only, real-time. No music. No subtitles.
0-3.5s: <wind at height, the hum of a gridlocked city, scattered horns, one siren wailing closer>
3.5-8s: <the siren swells and cuts to a chirp, heavy brakes squeal, the Mustang's V8 idles in a low lumpy burble>. From about 5s the officer speaks through the police loudhailer, amplified, metallic, slightly distorted, echoing off the towers, clipped command cadence, the last word barked: {Black Mustang! Pull over and turn off the engine — now!}
8-11s: <the street falls quiet: V8 idle, the tick of the lightbar, a far horn>. At about 10s Zade says inside the car, low, calm, dry, almost amused, never raising his voice: {Hold on, ladies.} <the gear lever clunks into place>
11-14s: <the V8 roars to full throttle, a long rising tyre squeal, the siren snaps back on>
14-18s: <a long angry horn blast and screeching brakes from the civilian SUV; police engine and siren close and loud; drivetrain roar and tyre hum under the SUV>. At about 17s, off-screen from inside the Mustang ahead, Sibby says flat and deadpan, unimpressed: {He already sucks.}
18-21s: <brake squeal, tyres howling through the corner, the engine note rising for a second as the wheels unload, a heavy thud of suspension landing, a tyre chirp, throttle>
21-24s: <the sedan's brakes shriek; the V8 echoes between brick walls; a second siren rises ahead>
24-27s: <a hard brake squeal, the V8's bark slapping off the alley walls, two sirens whipping past with a falling Doppler pitch>
27-30s: <the engine drops to idle and cuts out; sirens thin and fade across the city; rooftop wind>

[Maintain Consistency]
One continuous unbroken take matching @video1 from first frame to last: continuous camera motion, continuous space, real-time speed, no cuts, no jumps, no fades. Exactly one black Mustang. Exactly three occupants, each keeping the same face, hair, clothing and seat: Zade driving in the left seat, Addie in the front passenger seat, Sibby in the middle of the back seat. Exactly four identical police SUVs, with one officer driving the first. Directions of travel, lane sides and the left-right layout of every street stay as in @video1. The Mustang stays gloss black with chrome trim, its lights on until it parks in the alley. One time of day in every stage: golden hour, the same low sun direction, clear sky, dry asphalt. Every surface is photoreal live action; all traffic stays present and solid at every distance.
```

## Запасной вариант 2×15 с

Шов на **14,0 с** (кадр 336): разворот закончен, «Мустанг» уходит, камера на ровном ходу 6 м/с.

**Часть A, 0–14,0 с.** `duration: 14`, `@video1` = первые 14,0 с блокаута, те же 8 картинок. В промпте: блок [Reference Roles] без изменений; в [Generation Goal] вторая и третья фразы заменяются на «…boxed in by police, it spins around and runs down the empty lanes, the police SUV surging after it»; остаются [Stage 1]–[Stage 4] и строки [Audio] 0–14 с; из [Maintain Consistency] убрать «until it parks in the alley» и «four police SUVs» заменить на «one police SUV».

**Часть B, 14,0–29,8 с.** `duration: 16`, `@video1` = вторая половина блокаута, `start_image` = последний кадр готовой части A (соотношение сторон зафиксируется по нему). Картинки: «Мустанг», SUV, Зейд, Адди, Сибби, переулок; дрон-кадр авеню и лист копа убрать и перенумеровать теги. В промпте:
- в [Reference Roles] добавить строку: «The start frame is the last frame of the previous shot. Continue seamlessly from it: same light, same colour, same Mustang and police SUV, the tyre smoke still hanging.» (кадр — в роли `start_image`, в тексте тегом его не называть: одна картинка — одна роль);
- оставить [Stage 5]–[Stage 9] с новым временем: 0–4, 4–7, 7–10, 10–13, 13–16 с;
- [Audio]: те же строки со сдвигом на −14 с, реплика Сибби около 3 с; первая строка начинается с уже звучащей сирены и двигателя;
- [Maintain Consistency] без изменений.

Склейка: 2–3 кадра внахлёст, звук свести перекрёстным переходом в 6–8 кадров (сирена и V8 идут через шов). Шов сойдётся «естественно, а не идентично»: проверять дым, положение SUV 1 и яркость.

## Заметки

**Длина.** Промпт: 16 245 знаков, 2 577 слов (проверено скриптом по блоку выше). В навыках и в каталоге Higgsfield (`models_explore`, схема `generate_video`) жёсткого предела длины промпта для Seedance 2.5 нет. Единственный ориентир: рабочие «блочные» промпты имеют медианы 218–2 059 слов. Мы выше верхней медианы, это осознанный выбор ради описания среды. Если поле ввода обрежет текст или модель начнёт терять события, сокращать в таком порядке: (1) строки [Audio] по окнам свести к одной строке шумов, реплики оставить; (2) копа в этапах 4 и 8; (3) второй абзац [Generation Goal]. Не трогать: [Reference Roles], игру в этапе 3, два колеса в этапе 6, описания этапов 7 и 9.

**Сценовые картинки.**
- Дрон-кадр авеню — приложен как обычный референс с ролью «только архитектура, материалы, свет». Его ракурс совпадает с кадром 0, поэтому увод камеры к его композиции здесь безвреден. Как `start_image` не ставлю: в `out/kadr_000_split.png` видно, что блокаут совпадает с ним по ракурсу, но не по зданиям, и кадр 0 уже в движении; два разных «первых кадра» дадут рывок в первую секунду. Проверить `start_image` можно отдельной пробой на 5 с.
- Авеню с уровня улицы — не прикладываю. Именно эта картинка увела камеру в тесте, а её ракурс (низко, за машинами, вдоль улицы) конкурирует с этапами 2–5. Вместо неё всё описано словами: опоры монорельса, стоп-огни, витрины, свет.
- Переулок — приложен с ролью «только материалы и свет» и запретом на композицию, ракурс с земли, машину в кадре и улицу за ним. Если камера нырнёт в переулок вместо подъёма — убрать `@image8`: этап 8 уже описывает переулок словами.

**Что из раскадровки не выражено или выражено иначе.**
- Метры, радиусы, кривая скорости камеры и фокусные по секундам намеренно не пересказаны: это несёт видео. В тексте остались только скорости машин и конечные состояния.
- Миллиметры заменены углами обзора (84° и 47°), одной фразой; 18 мм под SUV не названы.
- Взгляд Зейда на щель (24,6 с) и неподвижная голова копа (26,9 с) вписаны, но с 10 м и сверху их вряд ли будет видно.
- Реплика копа длится 5,0–8,2 с и пересекает границу этапов 2 и 3, поэтому привязана ко времени в [Audio], а не к этапу.
- У Сибби на листе косы с бантами, сиреневое худи и камера на груди; у Зейда разные глаза. В метках блокаута этого нет, несёт лист. Нагрудная камера и банты в текст не вписаны, чтобы не перегружать.
- Возраст нигде не назван (правило навыка: фильтр ужесточается); «ladies» есть только в реплике.

**Риски.**
1. Самовольная склейка: под SUV, в дыму разворота, на перелёте переулка. Тот же дефект дважды — править превиз или переходить на 2×15, а не перекатывать.
2. Четыре человека с лицами при устойчивом пределе в три; лица за стеклом мелкие. Коп пострадает первым.
3. Надпись POLICE и вывески могут выйти нечитаемыми.
4. 30 с и 8+ машин вне устойчивого диапазона: дрейф во второй половине (число SUV, цвет седана).
5. Утечка цвета меток: фиолетовый SUV и жёлтый седан названы «только метка», но проверить.
6. Не проверено, принимает ли Higgsfield один видео-референс ~30 с.

**Чек-лист блокаута (что должно быть видно, чтобы промпт сработал).**
1. Файл: 29,5–29,9 с, 24 fps, 16:9, без звука, без надписей, осей, линий траекторий, фрустумов и контроллеров.
2. Город, пробка и прохожие серые. Цветом выделены только: «Мустанг» (самый тёмный, единственная чёрная машина в кадре), четыре чёрно-белых SUV с красно-синей мигающей балкой, фиолетовый внедорожник, жёлтый седан, фигуры Зейда (чёрная), Адди (розовая, рыже-красные волосы), Сибби (оливковая, чёрная шапка), копа (тёмно-синяя). Других объектов этих цветов нет; фиолетовый не сливается с чёрным.
3. Кадр 0 совпадает по ракурсу с дрон-референсом: пробка справа, свободные полосы слева, монорельс по разделительной.
4. Руль слева: Зейд на левом сиденье, Адди справа спереди, Сибби сзади посередине и видна между креслами.
5. Камера нигде не стоит (не меньше 0,6 м/с), нет панорам короче 0,8 с; «Мустанг» ни разу не выходит из кадра.
6. 3,5–7 с: SUV 1 встаёт под углом перед «Мустангом»; коп с микрофоном у рта виден за стеклом.
7. 7–11 с: лобовое занимает около 60 % ширины, стекло прозрачное; видны поворот головы Зейда к зеркалу и влево, рука на рычаг (целиком и крупно), рука Адди на ручке над дверью, локти Сибби на спинках.
8. 11–14 с: дым и следы шин есть, дым не закрывает «Мустанг» целиком; SUV 1 входит в кадр снизу.
9. 14–18 с: фиолетовый внедорожник клюёт носом и отстаёт, читается крупно; под SUV кадр ни на миг не чёрный: виден асфальт, просвет впереди и «Мустанг» в нём.
10. 18–21 с: правые колёса в воздухе около секунды, крупно, просвет под ними читается, горизонт ровный; удар и одно качание после приземления.
11. 21–24 с: боковая улица — дома с сеткой окон, припаркованные машины, деревья, бордюры; жёлтый седан выезжает справа и встаёт за бампером; SUV 2 с мигалкой виден впереди; слева вход в переулок.
12. 24–27 с: камера не входит в переулок, уходит на дальний тротуар; стоп-огни «Мустанга» видны в глубине; SUV 2 и SUV 1 проходят мимо входа.
13. 27–30 с: подъём до 35 м; на крышах парапеты, короба, баки; фары и стоп-огни «Мустанга» светятся и гаснут около 29,6 с; видны мигалки SUV 3 на авеню и SUV 4 за переулком; кадр кончается в движении.
14. Мелких дальних машин меньше 1–2 % высоты кадра нет (убраны или слиты в массы); свет один, мягкий, направление не меняется.
