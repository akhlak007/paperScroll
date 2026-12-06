import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/domain/reel/reel_validator.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('all bundled reel fixtures pass strict validation', () async {
    for (final asset in [
      'assets/seed/neural_signal.reel.json',
      'assets/seed/robot_flow.reel.json',
      'assets/seed/evidence_curve.reel.json',
      'assets/seed/transformer_attention.reel.json',
      'assets/seed/algorithm_lens.reel.json',
    ]) {
      final json = (jsonDecode(
        await rootBundle.loadString(asset),
      ) as Map<Object?, Object?>).cast<String, Object?>();
      expect(ReelValidator.validate(json).errors, isEmpty, reason: asset);
    }
  });

  test('rejects gaps, unknown targets, and remote URLs', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['start_ms'] = 1;
    (scene['tracks']! as List<Object?>).add({
      'target': 'missing',
      'property': 'x',
      'keys': [
        {'t_ms': 1, 'value': 0.1},
        {'t_ms': 1000, 'value': 0.9},
      ],
    });
    scene['asset_url'] = 'https://example.com/tracker.png';
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('continuously cover'));
    expect(errors, contains('unknown'));
    expect(errors, contains('forbidden'));
  });

  test('rejects non-finite and out-of-bounds values', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    final object =
        (scene['objects']! as List<Object?>).single! as Map<String, Object?>;
    object['x'] = 1.2;
    final key =
        (((scene['tracks']! as List<Object?>).single!
                        as Map<String, Object?>)['keys']!
                    as List<Object?>)
                .last!
            as Map<String, Object?>;
    key['value'] = double.infinity;
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('within 0..1'));
    expect(errors, contains('finite'));
  });

  test('rejects type-confused objects and malformed structured values', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    final object =
        (scene['objects']! as List<Object?>).single! as Map<String, Object?>;
    object['x'] = 'bad';
    object['points'] = <Object?>[
      <Object?>[0.1],
      <Object?>['bad', 2],
    ];
    object['values'] = <Object?>[0.2, double.nan];
    object['unknown_field'] = true;
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('finite number within 0..1'));
    expect(errors, contains('[x,y] pairs'));
    expect(errors, contains('finite numbers within 0..1'));
    expect(errors, contains('not allowed'));
  });

  test('enforces property-specific animation track bounds', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    final track =
        (scene['tracks']! as List<Object?>).single! as Map<String, Object?>;
    final keys = track['keys']! as List<Object?>;
    (keys.last! as Map<String, Object?>)['value'] = 100;
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('Track x values must be within 0..1'));
  });
}

Map<String, Object?> validReelJson() => {
  'schema_version': 1,
  'paper_id': 'fixture-test',
  'title': 'Test fixture',
  'subtitle': 'Synthetic',
  'duration_ms': 1000,
  'language': 'en',
  'fixture_label': 'Synthetic test',
  'claims': <Object?>[],
  'scenes': <Object?>[
    <String, Object?>{
      'id': 's1',
      'start_ms': 0,
      'end_ms': 1000,
      'narration': 'Synthetic narration',
      'claim_ids': <Object?>[],
      'objects': <Object?>[
        <String, Object?>{
          'id': 'a',
          'type': 'circle',
          'x': 0.2,
          'y': 0.4,
          'radius': 0.05,
          'color': '#61E4D2',
        },
      ],
      'tracks': <Object?>[
        <String, Object?>{
          'target': 'a',
          'property': 'x',
          'easing': 'linear',
          'keys': <Object?>[
            <String, Object?>{'t_ms': 0, 'value': 0.2},
            <String, Object?>{'t_ms': 1000, 'value': 0.8},
          ],
        },
      ],
    },
  ],
  'captions': <Object?>[
    <String, Object?>{
      'start_ms': 0,
      'end_ms': 1000,
      'text': 'Synthetic caption',
    },
  ],
};
