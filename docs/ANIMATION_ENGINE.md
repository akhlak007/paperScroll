# PaperScroll animation engine

Phase 2 extends the backward-compatible `reel.v1` contract into a deterministic scientific scene graph. The renderer accepts validated data only. It never downloads assets, evaluates generated code, or calls an AI or network provider.

## Rendering architecture

```text
JSON asset/provider
  → ReelValidator
  → pure Dart Reel model
  → shared ReelTimeline
  → hierarchical scene traversal
  → primitive or scientific-component painter
  → CustomPainter / RepaintBoundary
```

`AnimatedReelCanvas` passes the `AnimationController` directly to `CustomPainter` as its repaint listener. Animation ticks therefore repaint the canvas without rebuilding the full reel widget. Captions and controls listen separately. Off-screen pages stop or dispose their controller.

Coordinates are normalized to `0..1`. The visual canvas occupies a header-safe and caption-safe region; the feed reserves the bottom control area. Objects are sorted by `layer`, then drawn in JSON order.

## Scene hierarchy and transforms

- `parent_id` attaches an object to a `group`. Child coordinates are relative to the group's rectangle.
- Group translation, rotation and scale are inherited by descendants.
- Maximum nesting depth is four. Cycles, self-references, missing parents and non-group parents are rejected.
- `relative_to` follows the referenced object's animated/chained position plus bounded `offset_x` / `offset_y`. Both objects must share a parent coordinate space; cycles are rejected.
- `anchor` supports `center`, edges and corners.
- `clip: true` clips descendants to a group's rounded rectangle.
- `layer` is an integer from `-20` through `20`.

The additions are optional. Existing Phase 1 `reel.v1` files require no migration.

## Supported visual primitives

| Type | Purpose / notable fields |
|---|---|
| `circle`, `rect` | Nodes, states and panels; position, size, colour and corner radius |
| `line`, `arrow` | Connections; optional `dash` and `arrow_head` |
| `path` | Progressive normalized polyline |
| `polygon` | Filled or outlined closed shapes |
| `curve` | Four-point cubic Bézier curve |
| `text`, `symbol` | Bounded labels and mathematical symbols |
| `numericText` | Animated numeric value with prefix, suffix and precision |
| `graph` | Progressive line graph from normalized values |
| `particleFlow` | Bounded particles moving along a validated path |
| `group` | Nested transform, layer and clipping container |
| `component` | Parameter-driven scientific component described below |

Tracks animate `x`, `y`, `opacity`, `scale`, `rotation`, `highlight`, `draw_progress` and numeric `value`. The special target `@camera` accepts only `camera_x`, `camera_y` and `camera_zoom`. Supported easing is `linear`, `easeIn`, `easeOut` and `easeInOut`.

Independent track time windows express sequential animation; overlapping windows express parallel animation. All times are absolute integer milliseconds on the reel clock. Scene transitions are `fade`, `slideUp` or `zoom`.

## Scientific component API

Components use `type: "component"`, a component name, normalized bounds and a flat `params` object. Parameter values are bounded primitives or short arrays—never nested instructions or code.

| Component | Useful parameters | Visual result |
|---|---|---|
| `neuralNetwork` | `layers: [3,5,2]` | Layered nodes, connections and propagating activation |
| `transformerAttention` | `tokens: ["THE","MODEL",...]` | Token nodes and changing weighted attention arcs |
| `roboticArm` | `reach`, `lift` | Jointed arm, moving end effector and payload |
| `algorithmSteps` | `labels` | Sequential highlighted algorithm stages |
| `functionGraph` | `function: sin|quadratic|sigmoid` | Progressively drawn mathematical curve |
| `barChart` | `values`, `labels` | Animated illustrative comparison bars |
| `flowchart` | `labels` | Ordered process nodes and connectors |
| `visionPipeline` | `stages` | Image-grid processing stages |
| `matrixTransform` | `rotation_degrees`, `scale` | Animated 2D vector-space transformation |
| `dataFlow` | `nodes` | Interconnected systems with a moving packet |

Changing these parameters changes layout, labels, geometry or motion without adding renderer code for a paper.

## Storytelling structure

The engine does not force a narrative, but a future Director agent should map scenes to: hook → problem → existing approach → proposed solution → mechanism → results → limitations → takeaway. Each scene should contain one dominant visual idea, short captions, and only motion that explains a relationship. The 30-second `algorithm_lens` fixture demonstrates hook, mechanism, process, connected systems and limitation scenes.

## AI generation contract

Future agents must:

1. Emit JSON only and keep `schema_version: 1`.
2. Use only documented objects, components, tracks and easing values.
3. Keep every ID unique and every reference local to its scene.
4. Keep scenes continuous from `0` to `duration_ms`.
5. Put research claims only in `claims`, with exact page/section/quote evidence.
6. Reserve the header and caption zones; prefer component bounds near the visual centre.
7. Never emit URLs, file paths, code, scripts, nested parameter objects or executable content.
8. Treat validation errors as actionable repair instructions; retry at most once in the future pipeline.

See `fixtures/reel.v1.valid.example.json` and `fixtures/reel.v1.invalid.example.json`.

### Phase 3 integration result

The Phase 3 backend compiles only a typed, allowlisted `Storyboard`; model output never supplies Dart code, painter code, paths, URLs or filesystem instructions. The compiled JSON must pass the canonical JSON Schema, and the Flutter repository then runs `ReelValidator` before entering `ReelPlayer`. This preserves renderer independence from Ollama and future providers.

The three real-paper evaluations did not reach this boundary: `qwen3:0.6b` failed the earlier `ResearchAnalysis` schema/accuracy gate for Attention, LoRA and FlashAttention. Therefore, no real paper-derived scene graph was rendered and no claim is made about generated-animation quality. Existing synthetic engine demonstrations remain deterministic fixtures only.

## Security and resource limits

- Reel duration: `1..60000 ms`.
- Scenes: maximum 12; continuous with no gaps or overlap.
- Objects: maximum 80 per scene.
- Keyframes: maximum 2000 per reel; strictly increasing within their scene.
- Group depth: maximum 4; cycles rejected.
- Particles: `1..32`; component parameters: maximum 24 flat fields, arrays maximum 16 typed items.
- Path/graph arrays: maximum 64 entries; curves require exactly four points; dash/gap values are at least `0.005`.
- Coordinates and opacity-like values are bounded; camera zoom is `0.5..3`.
- Title, narration, captions, labels and parameter strings have explicit length limits.
- Unknown fields, types, component-specific parameters, easing, references, URLs and executable keys are rejected. JSON Schema handles structural constraints; `ReelValidator` adds timeline, relationship and component-semantic checks that JSON Schema cannot express compactly.

## Performance model

- Canvas repaint is driven directly by the animation listener.
- The scene is clipped once; `saveLayer` is used only during a partial scene fade.
- Every `save` is paired with `restore`; group recursion is depth bounded.
- `RepaintBoundary` isolates the animated canvas.
- Component loops, nodes and particles are bounded by validation.

On the development laptop, the final post-review 240-frame CPU picture-command benchmark for the complex 30-second reel averaged 1.267 ms per sampled frame (304 ms total). A release Chrome `requestAnimationFrame` probe over 180 intervals measured 16.666 ms average, 16.7 ms p50/p95, 16.8 ms maximum, and no interval above 20 ms. These are desktop observations, not physical Android results.

## Known limitations

- Mathematical expressions are text symbols, not a TeX layout engine.
- Curves currently use one cubic segment per object.
- Camera motion is 2D pan/zoom only.
- Component parameters are deliberately small and flat; arbitrary nested style data is rejected.
- The Phase 3 desktop PDF/model pipeline is external to the renderer; it has not yet produced a scientifically accepted real-paper reel on the evaluated hardware.
- There is no audio clock, persistent private library or media export.
- Physical-device GPU, thermal, accessibility and battery measurements remain pending.

## Phase 4A parameter contract

All scientific components now require component-specific values in Python, canonical JSON Schema, and Flutter validation. Empty `params` is invalid. Labels are rendered for neural layers, attention roles, robot endpoints, axes, chart values, vision stages, matrix comparisons, and data-flow nodes. `motion_focus: draw` compiles to a real `draw_progress` track.

Normalized bar heights are layout values only; `value_labels` hold the human-readable cited measurements. A non-illustrative chart is rejected unless every displayed number is supported by the scene's linked evidence. The renderer still contains defensive fallbacks for robustness, but validated generated reels cannot rely on them.
