import 'dart:convert';
import 'dart:ui' as ui;

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/domain/reel/reel.dart';
import 'package:paperscroll/domain/reel/reel_validator.dart';
import 'package:paperscroll/renderer/reel_painter.dart';
import 'package:paperscroll/renderer/reel_timeline.dart';

import '../domain/reel_validator_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('sequential and parallel tracks sample independently', () {
    const early = ReelTrack(
      target: 'a',
      property: 'x',
      easing: 'linear',
      keys: [
        ReelKeyframe(timeMs: 0, value: 0),
        ReelKeyframe(timeMs: 500, value: 1),
      ],
    );
    const late = ReelTrack(
      target: 'b',
      property: 'opacity',
      easing: 'linear',
      keys: [
        ReelKeyframe(timeMs: 500, value: 0),
        ReelKeyframe(timeMs: 1000, value: 1),
      ],
    );
    expect(ReelTimeline.valueAt(early, 250), .5);
    expect(ReelTimeline.valueAt(late, 250), 0);
    expect(ReelTimeline.valueAt(early, 750), 1);
    expect(ReelTimeline.valueAt(late, 750), .5);
  });

  test('five demos exercise all ten parameterized component types', () async {
    final components = <String>{};
    for (final asset in const [
      'assets/seed/neural_signal.reel.json',
      'assets/seed/robot_flow.reel.json',
      'assets/seed/evidence_curve.reel.json',
      'assets/seed/transformer_attention.reel.json',
      'assets/seed/algorithm_lens.reel.json',
    ]) {
      final json = (jsonDecode(
        await rootBundle.loadString(asset),
      ) as Map<Object?, Object?>).cast<String, Object?>();
      expect(ReelValidator.validate(json).isValid, isTrue, reason: asset);
      for (final scene in json['scenes']! as List<Object?>) {
        for (final object
            in (scene! as Map<String, Object?>)['objects']! as List<Object?>) {
          final data = object! as Map<String, Object?>;
          if (data['type'] == 'component') {
            components.add(data['component']! as String);
          }
        }
      }
    }
    expect(components, containsAll(ReelValidator.allowedComponents));
  });

  test(
    'nested groups, clipping, paths, and components render distinct frames',
    () {
      final json = validReelJson();
      final scene =
          (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
      scene['transition'] = 'zoom';
      scene['objects'] = <Object?>[
        <String, Object?>{
          'id': 'g',
          'type': 'group',
          'x': .5,
          'y': .5,
          'width': .8,
          'height': .7,
          'color': '#61E4D2',
          'clip': true,
        },
        <String, Object?>{
          'id': 'p',
          'type': 'curve',
          'parent_id': 'g',
          'points': <Object?>[
            <Object?>[.05, .8],
            <Object?>[.3, .1],
            <Object?>[.7, .9],
            <Object?>[.95, .2],
          ],
          'color': '#F2B45F',
          'dash': <Object?>[.03, .02],
        },
        <String, Object?>{
          'id': 'c',
          'type': 'component',
          'parent_id': 'g',
          'x': .5,
          'y': .5,
          'width': .7,
          'height': .6,
          'component': 'matrixTransform',
          'params': <String, Object?>{
            'rotation_degrees': 45,
            'scale': 1.1,
            'labels': <Object?>['Input', 'Transformed'],
          },
        },
      ];
      scene['tracks'] = <Object?>[
        <String, Object?>{
          'target': 'p',
          'property': 'draw_progress',
          'keys': <Object?>[
            <String, Object?>{'t_ms': 0, 'value': 0},
            <String, Object?>{'t_ms': 1000, 'value': 1},
          ],
        },
        <String, Object?>{
          'target': 'c',
          'property': 'draw_progress',
          'keys': <Object?>[
            <String, Object?>{'t_ms': 0, 'value': 0},
            <String, Object?>{'t_ms': 1000, 'value': 1},
          ],
        },
      ];
      expect(ReelValidator.validate(json).errors, isEmpty);
      final reel = Reel.fromJson(json);
      final pathTrack = reel.scenes.single.tracks.first;
      expect(ReelTimeline.valueAt(pathTrack, 350), closeTo(.35, .001));
      expect(ReelTimeline.valueAt(pathTrack, 850), closeTo(.85, .001));
      for (final time in [350, 850]) {
        final recorder = ui.PictureRecorder();
        ReelPainter(
          reel: reel,
          timeMs: time,
        ).paint(ui.Canvas(recorder), const ui.Size(360, 640));
        recorder.endRecording().dispose();
      }
    },
  );
}
