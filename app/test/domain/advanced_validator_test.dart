import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/domain/reel/reel_validator.dart';

import 'reel_validator_test.dart';

void main() {
  test('accepts backward-compatible Phase 1 scene data', () {
    expect(ReelValidator.validate(validReelJson()).errors, isEmpty);
  });

  test('rejects cyclic and excessive group nesting', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      _group('g1', parent: 'g2'),
      _group('g2', parent: 'g1'),
      _group('g3', parent: 'g2'),
      _group('g4', parent: 'g3'),
      _group('g5', parent: 'g4'),
      _group('g6', parent: 'g5'),
    ];
    scene['tracks'] = <Object?>[];
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('cyclic group relationship'));
    expect(errors, contains('maximum nesting depth 4'));
  });

  test('rejects malicious component data and invalid camera tracks', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      <String, Object?>{
        'id': 'component',
        'type': 'component',
        'x': .5,
        'y': .5,
        'width': .7,
        'height': .5,
        'component': 'shellCommand',
        'params': <String, Object?>{
          'nested': <String, Object?>{'code': 'run'},
        },
      },
    ];
    scene['tracks'] = <Object?>[
      <String, Object?>{
        'target': '@camera',
        'property': 'x',
        'keys': <Object?>[
          <String, Object?>{'t_ms': 0, 'value': 0},
          <String, Object?>{'t_ms': 1000, 'value': 1},
        ],
      },
    ];
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('component is unsupported'));
    expect(errors, contains('may not contain nested objects'));
    expect(errors, contains('@camera only supports'));
  });

  test('rejects excessive particles, text, and camera zoom', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      <String, Object?>{
        'id': 'flow',
        'type': 'particleFlow',
        'points': <Object?>[
          <Object?>[.1, .1],
          <Object?>[.9, .9],
        ],
        'particle_count': 100,
        'color': '#61E4D2',
      },
    ];
    scene['tracks'] = <Object?>[
      <String, Object?>{
        'target': '@camera',
        'property': 'camera_zoom',
        'keys': <Object?>[
          <String, Object?>{'t_ms': 0, 'value': 1},
          <String, Object?>{'t_ms': 1000, 'value': 8},
        ],
      },
    ];
    json['title'] = 'x' * 121;
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('particle_count'));
    expect(errors, contains('Camera zoom'));
    expect(errors, contains('title may not exceed'));
  });

  test('rejects component parameter type confusion and unsafe arrays', () {
    for (final params in <Map<String, Object?>>[
      {'reach': 'bad'},
      {'layers': <Object?>[]},
      {
        'labels': <Object?>[
          <String, Object?>{'nested': true},
        ],
      },
      {
        'values': <Object?>[.2, double.nan],
      },
    ]) {
      final json = validReelJson();
      final scene =
          (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
      scene['objects'] = <Object?>[
        <String, Object?>{
          'id': 'component',
          'type': 'component',
          'x': .5,
          'y': .5,
          'width': .7,
          'height': .5,
          'component': params.containsKey('reach')
              ? 'roboticArm'
              : params.containsKey('layers')
              ? 'neuralNetwork'
              : 'barChart',
          'params': params,
        },
      ];
      scene['tracks'] = <Object?>[];
      expect(ReelValidator.validate(json).isValid, isFalse, reason: '$params');
    }
  });

  test('requires component-specific scientific parameters', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      <String, Object?>{
        'id': 'component',
        'type': 'component',
        'x': .5,
        'y': .5,
        'width': .7,
        'height': .5,
        'component': 'transformerAttention',
        'params': <String, Object?>{},
      },
    ];
    scene['tracks'] = <Object?>[];
    expect(
      ReelValidator.validate(json).errors.join(' '),
      contains('missing required fields'),
    );

    (scene['objects']! as List<Object?>)[0] = <String, Object?>{
      'id': 'chart',
      'type': 'component',
      'x': .5,
      'y': .5,
      'width': .7,
      'height': .5,
      'component': 'barChart',
      'params': <String, Object?>{
        'values': <Object?>[.4, .8],
        'labels': <Object?>['Base', 'Method'],
        'value_labels': <Object?>['40'],
      },
    };
    expect(
      ReelValidator.validate(json).errors.join(' '),
      contains('matching lengths'),
    );
  });

  test('rejects primitive type confusion and resource amplification', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      <String, Object?>{
        'id': 'number',
        'type': 'numericText',
        'x': .5,
        'y': .5,
        'value': 2,
        'font_size': .05,
        'color': '#61E4D2',
        'precision': '2',
        'prefix': 1,
      },
      <String, Object?>{
        'id': 'path',
        'type': 'path',
        'color': '#61E4D2',
        'points': List<Object?>.generate(
          65,
          (index) => <Object?>[index / 100, index / 100],
        ),
        'dash': <Object?>[.000001, .000001],
      },
    ];
    scene['tracks'] = <Object?>[];
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('precision'));
    expect(errors, contains('prefix'));
    expect(errors, contains('2..64'));
    expect(errors, contains('0.005..1'));
  });

  test('accepts negative offsets and rejects unsafe relative references', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      _group('group'),
      <String, Object?>{
        'id': 'a',
        'type': 'circle',
        'x': .5,
        'y': .5,
        'radius': .04,
        'color': '#61E4D2',
        'relative_to': 'b',
        'offset_x': -.1,
      },
      <String, Object?>{
        'id': 'b',
        'type': 'circle',
        'x': .4,
        'y': .4,
        'radius': .04,
        'color': '#61E4D2',
      },
    ];
    scene['tracks'] = <Object?>[];
    expect(ReelValidator.validate(json).isValid, isTrue);

    (scene['objects']! as List<Object?>)[2] = <String, Object?>{
      ...((scene['objects']! as List<Object?>)[2]! as Map<String, Object?>),
      'relative_to': 'a',
      'parent_id': 'group',
    };
    final errors = ReelValidator.validate(json).errors.join(' ');
    expect(errors, contains('share its parent coordinate space'));
    expect(errors, contains('cyclic relative_to relationship'));
  });

  test('requires exactly four points for a cubic curve', () {
    final json = validReelJson();
    final scene =
        (json['scenes']! as List<Object?>).single! as Map<String, Object?>;
    scene['objects'] = <Object?>[
      <String, Object?>{
        'id': 'curve',
        'type': 'curve',
        'color': '#61E4D2',
        'points': <Object?>[
          <Object?>[.1, .1],
          <Object?>[.5, .5],
          <Object?>[.9, .9],
        ],
      },
    ];
    scene['tracks'] = <Object?>[];
    expect(
      ReelValidator.validate(json).errors.join(' '),
      contains('exactly four'),
    );
  });
}

Map<String, Object?> _group(String id, {String? parent}) => <String, Object?>{
  'id': id,
  'type': 'group',
  'x': .5,
  'y': .5,
  'width': .8,
  'height': .8,
  'color': '#61E4D2',
  'parent_id': ?parent,
};
