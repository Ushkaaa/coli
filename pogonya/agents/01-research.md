# 01. Превиз как видео-референс для Seedance 2.5

Метки: **[Н]** навыки (гайд ByteDance/Dreamina + каталог Higgsfield), **[В]** веб, **[Т]** наши тесты, **[?]** вывод, не подтверждён.

## Как должна выглядеть 3D-модель

- По классификации ByteDance это «fine blockout» (готовая анимация, модель перекрашивает); практики: грубый пока надёжнее детального. [Н]
- Серый «клей» без текстур и финального света [Т]. Объекты разделять плоским тоном серого, формы простые, без мелкого мусора [В, кейс fal].
- Цвет-метка **не привязка**: модель соответствий не угадывает, надписи в кадре не читает, цветовую кодировку практики называют ненадёжной [Н]. Метки оставить (спасли от задвоения [Т]), но каждую продублировать фразой в промпте. Тон метки — близкий к финалу («Мустанг» самый тёмный, SUV чёрно-белые): утечка цвета тогда безвредна [?].
- Убрать линии траекторий, оси, контроллеры, фрустумы камер, оверлеи, подписи — иначе отрисуются как предметы сцены. [Н]
- Конечности — только с законченной анимацией, иначе деревенеют; ByteDance советует их убирать. Манекены: торс и голова; рука к рычагу — крупно и целиком. [Н]
- Свет: один мягкий направленный источник, контактные тени. Blockout передаёт направление и смену света, если это названо в промпте [Н]. Мигалки эмиссией — проверить [?].
- Motion blur: источников нет; по умолчанию без него, A/B на 5 с [?].
- Мелкие дальние машины удалить или слить в крупные массы, пробку описать текстом [В+Т]. Порог ~1–2 % высоты кадра [?].
- Формат: 24 fps, 720p, соотношение сторон = финальное. Видео-референсов до 10 (каталог Higgsfield); ≤30 с суммарно, 2–30 с на клип — цифры Dreamina, на Higgsfield не проверены. 720 кадров — ровно предел, безопаснее 29,5–29,9 с [?].

## Как строить движение камеры и объектов

- Переносится хорошо: позиция и путь камеры, направление взгляда, смена скорости, траектории, расстановка, порядок входов и выходов. [Н]
- Плохо: покадровая точность (тайм-код — бюджет, не монтажная точка), окна короче 3 с, больше одного события и одного движения камеры на окно. [Н]
- 10 событий на 30 с — предел; у практиков такие однокадровки выходят «скомканными» [В]. Лицам (3) и двум колёсам (7) дать по 3–4 с и крупность.
- 2.5 режет сама даже при «one take» [Н]. Не давать повода: рывок-панорама короче 0,8 с читается как склейка [Н]; чёрный, полностью перекрытый кадр похож на переход через маску — под SUV держать видимыми асфальт и свет впереди [?]; «Мустанг» не покидает кадр («выход из кадра = неявная склейка») [Н].
- Без якоря в референсе модель действие не выдумает: отрыв колёс должен быть виден в превизе крупно, около секунды. [Н]
- Стабильный диапазон видео-референса — 1–5 субъектов, 5–10 с; персонажей ≤3 [Н]. Наши 30 с и 8+ машин вне его: ждать дрейфа во второй половине.
- Камера всё время движется, скорость меняется плавно (бриф). О предельной скорости камеры данных нет [?].

## Как ссылаться на референсы в промпте Seedance 2.5

Режим `omni_reference`; `duration` = длине превиза (длиннее — модель досочиняет), 4–30 с целым числом; aspect = превизу. Параметры в текст не писать. Теги: `@Video 1` / `@Image 1` (Dreamina) или `@video1` / `@image1` (Higgsfield) — одна форма на промпт. [Н]

Каждому материалу — роль и исключение:

```
@Video 1 is a fine blockout reference. Preserve camera position, camera path, speed
changes, vehicle paths, blocking, timing and spatial layout. Do not use its gray
materials, flat marker colours, low-poly shapes, mannequins or empty sky.
The dark fastback block in @Video 1 corresponds to <Mustang>. Exactly one Mustang throughout.
The black-and-white blocks correspond to <Police SUV>, four in total.
@Image 1 defines <Mustang>'s body, paint and details. All views define one car.
Do not take the gray backdrop, panel borders or multi-view layout.
@Image 5 defines the side street's architecture, materials and light only.
Do not use its composition, camera angle, vehicles or people.
```

- Прикладывать студийные листы «Мустанга», SUV, героев — по строке на каждого. [Н+Т]
- Сценовые картинки нужны (иначе середина остаётся CG [Т]), но с исключением ракурса и композиции; лучше кропы фактур [?].
- Дрон-кадр авеню совпадает с кадром 0 — кандидат в `start_image` (только в `omni_reference`, aspect блокируется по нему). Одна картинка — одна роль. [Н, эффект ?]
- Действие, заданное видео, не пересказывать — это спорит с референсом. Внешность, среду и свет описывать подробно: blockout их не несёт. [Н]

Каркас 30 с:

```
[Reference roles] …
[Generation Goal] One continuous drone shot, no cuts of any kind. …
[Stage 1] 0-4s. Look: <environment, materials, light>. Primary event: <one>. End state: <visible>.
[Stage 2] Continue from the previous stage: <what stays>. …
[Audio] Dialogue language: American English. Zade says calmly: {Hold on, ladies.} <tyre squeal>
[Maintain Consistency] one Mustang, three occupants, four SUVs, direction of travel.
```

- В событиях — имя плюс видимый признак («Addie — neon-pink puffer»), не тег; без слов о возрасте. Реплики только в аудио-блоке. Эмоция — 2–4 наблюдаемых признака. Скорости в км/ч, FOV в градусах. «Do not use…» — только в строках ролей. [Н]

**30 с — одна генерация** (допустимо, хотя «идеального 30-секундного рендера не бывает» [Н]). Запасной план — 2×15 с: часть B как `omni_reference` со `start_image` = последний кадр A и второй половиной превиза, либо `video_extension` forward (исходник ≤30 с, +4–30 с за раз, потолок 60 с; сначала выровнять граничный кадр). Стык — на ровном движении; швы сходятся «естественно, а не идентично». [Н]

## Риски и что проверить

1. Принимает ли Higgsfield один видео-референс ~30 с.
2. Самовольные склейки: под SUV, разворот, вход в переулок.
3. Утечка серого вида и цвета меток; задвоение «Мустанга».
4. Увод камеры сценовой картинкой и `start_image`.
5. A/B на 5 с: motion blur, мигалки, тени.
6. Лица за лобовым: мелко и сквозь отражения (навык советует их избегать).
7. Каталог 27.11.2026 показывает `4k` и `draft` (черновик 480p, доводка в течение 7 дней); навык называет максимум 1080p. Тот же дефект дважды — править промпт или превиз, не перекатывать.
8. Страницы fal, Dreamina, Higgsfield, aivideosensei не открылись — веб-факты из поисковых выжимок.

## Источники

Навыки: `higgsfield-seedance-2-5` (SKILL, MODE-PLAYBOOKS, VFX-PIPELINE), `seedance-2-5-prompt-writer`, `video` (references/seedance-25.md); каталог Higgsfield `models_explore`.

- https://seed.bytedance.com/en/blog/one-take-creation-flexible-referencing-introducing-seedance-2-5
- https://blog.fal.ai/from-clay-3d-render-to-a-real-action-short-a-3d-to-ai-pipeline-with-total-control/
- https://dreamina.capcut.com/seedance/seedance-2-5-white-model-reference
- https://dreamina.capcut.com/seedance/seedance-2-5-3d-blockout-to-video
- https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides
- https://invideo.io/ai-models/seedance-2-5
- https://invideo.io/faq/why-do-filmmakers-use-low-poly-blender-blockouts-as/
- https://morphic.com/resources/how-to/blender-ai-video
- https://curiousrefuge.com/blog/how-to-control-ai-videos-with-blender-and-claude
- https://runware.ai/docs/models/bytedance-seedance-2-5/guides/long-form-narrative
- https://www.capcut.com/resource/one-shot-long-take-ai-seedance-2-5
- https://contra.com/p/Zg3lrQOq-seedance-25-or-30-second-one-shot
- https://www.woshipm.com/ai/6439817.html
