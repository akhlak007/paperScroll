class ReelValidationResult {
  const ReelValidationResult(this.errors);
  final List<String> errors;
  bool get isValid => errors.isEmpty;
}

abstract final class ReelValidator {
  static const allowedTypes = {
    'circle',
    'rect',
    'line',
    'arrow',
    'path',
    'text',
    'graph',
    'group',
    'polygon',
    'curve',
    'symbol',
    'particleFlow',
    'numericText',
    'component',
  };
  static const allowedProperties = {
    'x',
    'y',
    'opacity',
    'scale',
    'rotation',
    'highlight',
    'draw_progress',
    'value',
    'camera_x',
    'camera_y',
    'camera_zoom',
  };
  static const allowedEasing = {'linear', 'easeIn', 'easeOut', 'easeInOut'};
  static const normalizedFields = {
    'x',
    'y',
    'x2',
    'y2',
    'width',
    'height',
    'radius',
    'stroke_width',
    'corner_radius',
    'opacity',
    'highlight',
    'font_size',
    'max_width',
  };
  static const rootFields = {
    'schema_version',
    'paper_id',
    'title',
    'subtitle',
    'duration_ms',
    'language',
    'fixture_label',
    'claims',
    'scenes',
    'captions',
  };
  static const claimFields = {'id', 'text', 'page', 'section', 'quote'};
  static const sceneFields = {
    'id',
    'start_ms',
    'end_ms',
    'narration',
    'claim_ids',
    'objects',
    'tracks',
    'transition',
  };
  static const objectFields = {
    'id',
    'type',
    'x',
    'y',
    'x2',
    'y2',
    'width',
    'height',
    'radius',
    'corner_radius',
    'stroke_width',
    'opacity',
    'scale',
    'rotation',
    'highlight',
    'color',
    'text',
    'font_size',
    'max_width',
    'points',
    'values',
    'parent_id',
    'relative_to',
    'offset_x',
    'offset_y',
    'anchor',
    'layer',
    'clip',
    'dash',
    'arrow_head',
    'fill',
    'closed',
    'symbol',
    'precision',
    'prefix',
    'suffix',
    'component',
    'params',
    'particle_count',
    'draw_progress',
    'value',
  };
  static const trackFields = {'target', 'property', 'easing', 'keys'};
  static const keyframeFields = {'t_ms', 'value'};
  static const captionFields = {'start_ms', 'end_ms', 'text'};
  static const allowedTransitions = {'fade', 'slideUp', 'zoom'};
  static const allowedAnchors = {
    'center',
    'topLeft',
    'top',
    'topRight',
    'left',
    'right',
    'bottomLeft',
    'bottom',
    'bottomRight',
  };
  static const allowedComponents = {
    'neuralNetwork',
    'transformerAttention',
    'roboticArm',
    'algorithmSteps',
    'functionGraph',
    'barChart',
    'flowchart',
    'visionPipeline',
    'matrixTransform',
    'dataFlow',
  };

  static ReelValidationResult validate(Map<String, Object?> json) {
    final errors = <String>[];
    _rejectUnknownKeys(json, rootFields, r'$', errors);
    for (final entry in {
      'schema_version': int,
      'paper_id': String,
      'title': String,
      'subtitle': String,
      'duration_ms': int,
      'language': String,
      'fixture_label': String,
    }.entries) {
      if (json[entry.key] == null ||
          json[entry.key].runtimeType != entry.value) {
        errors.add('${entry.key} has the wrong type.');
      }
    }
    if (json['schema_version'] != 1) errors.add('schema_version must be 1.');
    final duration = json['duration_ms'];
    if (duration is! int || duration <= 0) {
      errors.add('duration_ms must be positive.');
    }
    if (duration is int && duration > 60000) {
      errors.add('duration_ms may not exceed 60000.');
    }
    if (json['title'] is String && (json['title']! as String).length > 120) {
      errors.add('title may not exceed 120 characters.');
    }
    _rejectUnsafeData(json, r'$', errors);
    final claims = json['claims'];
    final scenes = json['scenes'];
    final captions = json['captions'];
    if (claims is! List<Object?>) errors.add('claims must be a list.');
    if (scenes is! List<Object?>) errors.add('scenes must be a list.');
    if (captions is! List<Object?>) errors.add('captions must be a list.');
    if (duration is! int ||
        claims is! List<Object?> ||
        scenes is! List<Object?> ||
        captions is! List<Object?>) {
      return ReelValidationResult(List.unmodifiable(errors));
    }

    final claimIds = <String>{};
    for (var i = 0; i < claims.length; i++) {
      final claim = claims[i];
      if (claim is! Map<String, Object?>) {
        errors.add('claims[$i] must be an object.');
        continue;
      }
      _rejectUnknownKeys(claim, claimFields, 'claims[$i]', errors);
      final id = claim['id'];
      if (id is! String || id.isEmpty || !claimIds.add(id)) {
        errors.add('claims[$i].id must be unique.');
      }
      for (final key in ['text', 'section', 'quote']) {
        if (claim[key] is! String) {
          errors.add('claims[$i].$key must be a string.');
        }
      }
      if (claim['page'] is! int || (claim['page'] as int? ?? -1) < 0) {
        errors.add('claims[$i].page must be non-negative.');
      }
    }

    if (scenes.isEmpty || scenes.length > 12) {
      errors.add('scenes must contain 1 to 12 entries.');
    }
    var expectedStart = 0;
    var keyframeCount = 0;
    final sceneIds = <String>{};
    final allObjectIds = <String>{};
    for (var i = 0; i < scenes.length; i++) {
      final scene = scenes[i];
      if (scene is! Map<String, Object?>) {
        errors.add('scenes[$i] must be an object.');
        continue;
      }
      _rejectUnknownKeys(scene, sceneFields, 'scenes[$i]', errors);
      final sceneId = scene['id'];
      if (sceneId is! String || sceneId.isEmpty || !sceneIds.add(sceneId)) {
        errors.add('Scene IDs must be unique.');
      }
      final start = scene['start_ms'];
      final end = scene['end_ms'];
      if (start is! int ||
          end is! int ||
          start != expectedStart ||
          end <= (start) ||
          end > duration) {
        errors.add('scenes[$i] must continuously cover the timeline.');
      } else {
        expectedStart = end;
      }
      if (scene['narration'] is! String) {
        errors.add('scenes[$i].narration must be a string.');
      } else if ((scene['narration']! as String).length > 300) {
        errors.add('scenes[$i].narration may not exceed 300 characters.');
      }
      if (!allowedTransitions.contains(scene['transition'] ?? 'fade')) {
        errors.add('scenes[$i].transition is unsupported.');
      }
      final ids = scene['claim_ids'];
      if (ids is! List<Object?> ||
          ids.any((value) => value is! String || !claimIds.contains(value))) {
        errors.add('scenes[$i] references an unknown claim.');
      }
      final objects = scene['objects'];
      if (objects is! List<Object?> || objects.length > 80) {
        errors.add('scenes[$i].objects must contain at most 80 entries.');
        continue;
      }
      final localIds = <String>{};
      final objectMaps = <String, Map<String, Object?>>{};
      for (var j = 0; j < objects.length; j++) {
        final object = objects[j];
        if (object is! Map<String, Object?>) {
          errors.add('scenes[$i].objects[$j] must be an object.');
          continue;
        }
        _rejectUnknownKeys(
          object,
          objectFields,
          'scenes[$i].objects[$j]',
          errors,
        );
        final id = object['id'];
        if (id is! String ||
            id.isEmpty ||
            !localIds.add(id) ||
            !allObjectIds.add(id)) {
          errors.add('Object IDs must be unique across the reel.');
        } else {
          objectMaps[id] = object;
        }
        if (object['type'] is! String ||
            !allowedTypes.contains(object['type'])) {
          errors.add('Object $id has an unsupported type.');
        }
        _validateObject(object, '$id', errors);
      }
      _validateRelationships(objectMaps, 'scenes[$i]', errors);
      final tracks = scene['tracks'];
      if (tracks is! List<Object?>) {
        errors.add('scenes[$i].tracks must be a list.');
        continue;
      }
      for (final track in tracks) {
        if (track is! Map<String, Object?>) {
          errors.add('Tracks must be objects.');
          continue;
        }
        _rejectUnknownKeys(track, trackFields, 'track', errors);
        final target = track['target'];
        if (target != '@camera' && !localIds.contains(target)) {
          errors.add('Track target ${track['target']} is unknown in $sceneId.');
        }
        if (!allowedProperties.contains(track['property'])) {
          errors.add('Track property ${track['property']} is unsupported.');
        }
        if (!allowedEasing.contains(track['easing'] ?? 'linear')) {
          errors.add('Track easing is unsupported.');
        }
        final keys = track['keys'];
        if (keys is! List<Object?> || keys.length < 2) {
          errors.add('Every track needs at least two keyframes.');
          continue;
        }
        keyframeCount += keys.length;
        var previous = -1;
        for (final key in keys) {
          if (key is! Map<String, Object?> ||
              key['t_ms'] is! int ||
              key['value'] is! num) {
            errors.add('Keyframes require integer t_ms and numeric value.');
            continue;
          }
          _rejectUnknownKeys(key, keyframeFields, 'keyframe', errors);
          final time = key['t_ms']! as int;
          final value = (key['value']! as num).toDouble();
          if (time <= previous ||
              time < (start is int ? start : 0) ||
              time > (end is int ? end : duration)) {
            errors.add('Keyframe times must increase within their scene.');
          }
          if (!value.isFinite) errors.add('Track values must be finite.');
          final property = track['property'];
          if ({'x', 'y', 'opacity', 'highlight'}.contains(property) &&
              (value < 0 || value > 1)) {
            errors.add('Track $property values must be within 0..1.');
          }
          if (property == 'scale' && (value < 0 || value > 4)) {
            errors.add('Track scale values must be within 0..4.');
          }
          if (property == 'draw_progress' && (value < 0 || value > 1)) {
            errors.add('Track draw_progress values must be within 0..1.');
          }
          if ({'camera_x', 'camera_y'}.contains(property) &&
              (target != '@camera' || value < -1 || value > 1)) {
            errors.add(
              'Camera position values must target @camera and stay within -1..1.',
            );
          }
          if (property == 'camera_zoom' &&
              (target != '@camera' || value < 0.5 || value > 3)) {
            errors.add(
              'Camera zoom values must target @camera and stay within 0.5..3.',
            );
          }
          if (target == '@camera' &&
              !{'camera_x', 'camera_y', 'camera_zoom'}.contains(property)) {
            errors.add(
              '@camera only supports camera_x, camera_y and camera_zoom.',
            );
          }
          if (property == 'rotation' && (value < -3600 || value > 3600)) {
            errors.add('Track rotation values must be within -3600..3600.');
          }
          previous = time;
        }
      }
    }
    if (expectedStart != duration) {
      errors.add('Scenes must end at duration_ms.');
    }
    if (keyframeCount > 2000) {
      errors.add('A reel may contain at most 2000 keyframes.');
    }
    for (var i = 0; i < captions.length; i++) {
      final caption = captions[i];
      if (caption is! Map<String, Object?> ||
          caption['start_ms'] is! int ||
          caption['end_ms'] is! int ||
          caption['text'] is! String) {
        errors.add('captions[$i] is malformed.');
        continue;
      }
      _rejectUnknownKeys(caption, captionFields, 'captions[$i]', errors);
      final start = caption['start_ms']! as int;
      final end = caption['end_ms']! as int;
      if (start < 0 || end <= start || end > duration) {
        errors.add('captions[$i] is outside the timeline.');
      }
      if ((caption['text']! as String).length > 240) {
        errors.add('captions[$i].text may not exceed 240 characters.');
      }
    }
    return ReelValidationResult(List.unmodifiable(errors));
  }

  static void _validateObject(
    Map<String, Object?> object,
    String id,
    List<String> errors,
  ) {
    final type = object['type'];
    final requiredByType = <String, Set<String>>{
      'circle': {'x', 'y', 'radius', 'color'},
      'rect': {'x', 'y', 'width', 'height', 'color'},
      'line': {'x', 'y', 'x2', 'y2', 'color'},
      'arrow': {'x', 'y', 'x2', 'y2', 'color'},
      'path': {'points', 'color'},
      'text': {'x', 'y', 'text', 'font_size', 'max_width', 'color'},
      'graph': {'x', 'y', 'width', 'height', 'values', 'color'},
      'group': {'x', 'y', 'width', 'height', 'color'},
      'polygon': {'points', 'color'},
      'curve': {'points', 'color'},
      'symbol': {'x', 'y', 'symbol', 'font_size', 'color'},
      'particleFlow': {'points', 'color', 'particle_count'},
      'numericText': {'x', 'y', 'value', 'font_size', 'color'},
      'component': {'x', 'y', 'width', 'height', 'component', 'params'},
    };
    for (final field in requiredByType[type] ?? const <String>{}) {
      if (!object.containsKey(field)) {
        errors.add('Object $id.$field is required for $type.');
      }
    }
    for (final field in normalizedFields) {
      if (!object.containsKey(field)) continue;
      final value = object[field];
      if (value is! num ||
          !value.toDouble().isFinite ||
          value < 0 ||
          value > 1) {
        errors.add('Object $id.$field must be a finite number within 0..1.');
      }
    }
    for (final field in ['offset_x', 'offset_y']) {
      final value = object[field];
      if (value != null &&
          (value is! num ||
              !value.toDouble().isFinite ||
              value < -1 ||
              value > 1)) {
        errors.add('Object $id.$field must be a finite number within -1..1.');
      }
    }
    for (final field in ['scale', 'rotation', 'draw_progress', 'value']) {
      final value = object[field];
      if (value != null && (value is! num || !value.toDouble().isFinite)) {
        errors.add('Object $id.$field must be a finite number.');
      }
    }
    final color = object['color'];
    if (color != null &&
        (color is! String ||
            !RegExp(r'^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$').hasMatch(color))) {
      errors.add('Object $id.color must be a hex color.');
    }
    for (final field in ['text', 'symbol', 'prefix', 'suffix']) {
      final value = object[field];
      if (value != null && value is! String) {
        errors.add('Object $id.$field must be a string.');
      } else if (value is String && value.length > 160) {
        errors.add('Object $id.$field may not exceed 160 characters.');
      }
    }
    final precision = object['precision'];
    if (precision != null &&
        (precision is! int || precision < 0 || precision > 4)) {
      errors.add('Object $id.precision must be an integer within 0..4.');
    }
    if (object['anchor'] != null &&
        !allowedAnchors.contains(object['anchor'])) {
      errors.add('Object $id.anchor is unsupported.');
    }
    if (object['layer'] != null &&
        (object['layer'] is! int ||
            (object['layer']! as int) < -20 ||
            (object['layer']! as int) > 20)) {
      errors.add('Object $id.layer must be an integer within -20..20.');
    }
    for (final field in ['clip', 'arrow_head', 'fill', 'closed']) {
      if (object[field] != null && object[field] is! bool) {
        errors.add('Object $id.$field must be a boolean.');
      }
    }
    final dash = object['dash'];
    if (dash != null &&
        (dash is! List<Object?> ||
            dash.length != 2 ||
            dash.any(
              (value) =>
                  value is! num ||
                  !value.toDouble().isFinite ||
                  value < .005 ||
                  value > 1,
            ))) {
      errors.add(
        'Object $id.dash must contain two finite numbers within 0.005..1.',
      );
    }
    if (object['particle_count'] != null &&
        (object['particle_count'] is! int ||
            (object['particle_count']! as int) < 1 ||
            (object['particle_count']! as int) > 32)) {
      errors.add('Object $id.particle_count must be within 1..32.');
    }
    if (type == 'component') {
      if (!allowedComponents.contains(object['component'])) {
        errors.add('Object $id.component is unsupported.');
      }
      final params = object['params'];
      if (params is! Map<String, Object?> || params.length > 24) {
        errors.add(
          'Object $id.params must be an object with at most 24 fields.',
        );
      } else {
        _validateParams(params, id, object['component'] as String?, errors);
      }
    }
    final points = object['points'];
    if (points != null) {
      final minimum = type == 'curve' ? 4 : 2;
      final maximum = type == 'curve' ? 4 : 64;
      if (points is! List<Object?> ||
          points.length < minimum ||
          points.length > maximum) {
        errors.add(
          type == 'curve'
              ? 'Object $id.points must contain exactly four coordinate pairs.'
              : 'Object $id.points must contain 2..64 coordinate pairs.',
        );
      } else {
        for (final point in points) {
          if (point is! List<Object?> ||
              point.length != 2 ||
              point.any(
                (value) =>
                    value is! num ||
                    !value.toDouble().isFinite ||
                    value < 0 ||
                    value > 1,
              )) {
            errors.add(
              'Object $id.points must contain finite [x,y] pairs within 0..1.',
            );
            break;
          }
        }
      }
    }
    final values = object['values'];
    if (values != null) {
      if (values is! List<Object?> ||
          values.length < 2 ||
          values.length > 64 ||
          values.any(
            (value) =>
                value is! num ||
                !value.toDouble().isFinite ||
                value < 0 ||
                value > 1,
          )) {
        errors.add(
          'Object $id.values must contain 2..64 finite numbers within 0..1.',
        );
      }
    }
  }

  static void _validateRelationships(
    Map<String, Map<String, Object?>> objects,
    String path,
    List<String> errors,
  ) {
    for (final entry in objects.entries) {
      for (final field in ['parent_id', 'relative_to']) {
        final reference = entry.value[field];
        if (reference != null &&
            (reference is! String ||
                !objects.containsKey(reference) ||
                reference == entry.key)) {
          errors.add('$path object ${entry.key} has invalid $field reference.');
        }
      }
      final parent = entry.value['parent_id'];
      if (parent is String && objects[parent]?['type'] != 'group') {
        errors.add(
          '$path object ${entry.key}.parent_id must reference a group.',
        );
      }
      final seen = <String>{entry.key};
      Object? current = parent;
      var depth = 0;
      while (current is String && objects.containsKey(current)) {
        if (!seen.add(current)) {
          errors.add(
            '$path contains a cyclic group relationship involving ${entry.key}.',
          );
          break;
        }
        depth++;
        if (depth > 4) {
          errors.add(
            '$path object ${entry.key} exceeds maximum nesting depth 4.',
          );
          break;
        }
        current = objects[current]?['parent_id'];
      }
      final relative = entry.value['relative_to'];
      if (relative is String && objects.containsKey(relative)) {
        if (entry.value['parent_id'] != objects[relative]?['parent_id']) {
          errors.add(
            '$path object ${entry.key}.relative_to must share its parent coordinate space.',
          );
        }
        final relativeSeen = <String>{entry.key};
        Object? cursor = relative;
        while (cursor is String && objects.containsKey(cursor)) {
          if (!relativeSeen.add(cursor)) {
            errors.add(
              '$path contains a cyclic relative_to relationship involving ${entry.key}.',
            );
            break;
          }
          cursor = objects[cursor]?['relative_to'];
        }
      }
    }
  }

  static void _validateParams(
    Map<String, Object?> params,
    String id,
    String? component,
    List<String> errors,
  ) {
    const allowedByComponent = <String, Set<String>>{
      'neuralNetwork': {'layers', 'labels'},
      'transformerAttention': {'tokens', 'labels'},
      'roboticArm': {'reach', 'lift', 'labels'},
      'algorithmSteps': {'labels'},
      'functionGraph': {'function', 'labels'},
      'barChart': {'values', 'labels', 'value_labels'},
      'flowchart': {'labels'},
      'visionPipeline': {'stages'},
      'matrixTransform': {'rotation_degrees', 'scale', 'labels'},
      'dataFlow': {'nodes'},
    };
    const requiredByComponent = <String, Set<String>>{
      'neuralNetwork': {'layers', 'labels'},
      'transformerAttention': {'tokens', 'labels'},
      'roboticArm': {'reach', 'lift', 'labels'},
      'algorithmSteps': {'labels'},
      'functionGraph': {'function', 'labels'},
      'barChart': {'values', 'labels', 'value_labels'},
      'flowchart': {'labels'},
      'visionPipeline': {'stages'},
      'matrixTransform': {'rotation_degrees', 'scale', 'labels'},
      'dataFlow': {'nodes'},
    };
    final missing = (requiredByComponent[component] ?? const <String>{})
        .where((key) => !params.containsKey(key) || params[key] == null)
        .toList();
    if (missing.isNotEmpty) {
      errors.add(
        'Object $id.params is missing required fields for $component: $missing.',
      );
    }
    for (final entry in params.entries) {
      if (entry.key.length > 40) {
        errors.add('Object $id.params key is too long.');
      }
      final value = entry.value;
      if (!(allowedByComponent[component]?.contains(entry.key) ?? false)) {
        errors.add(
          'Object $id.params.${entry.key} is unsupported for $component.',
        );
      }
      if (value is num && !value.toDouble().isFinite) {
        errors.add('Object $id.params.${entry.key} must be finite.');
      } else if (value is String && value.length > 80) {
        errors.add(
          'Object $id.params.${entry.key} may not exceed 80 characters.',
        );
      } else if (value is List<Object?> &&
          (value.isEmpty || value.length > 16)) {
        errors.add('Object $id.params.${entry.key} must contain 1..16 items.');
      } else if (value is List<Object?>) {
        for (final item in value) {
          if (item is num && !item.toDouble().isFinite) {
            errors.add('Object $id.params.${entry.key} items must be finite.');
          } else if (item is String && item.length > 40) {
            errors.add('Object $id.params.${entry.key} item is too long.');
          } else if (item is! num && item is! String && item is! bool) {
            errors.add(
              'Object $id.params.${entry.key} must contain flat primitive items.',
            );
          }
        }
      } else if (value is Map) {
        errors.add('Object $id.params may not contain nested objects.');
      }
      if (value is! num &&
          value is! String &&
          value is! bool &&
          value is! List<Object?> &&
          value != null) {
        errors.add(
          'Object $id.params.${entry.key} has an unsupported value type.',
        );
      }
    }
    bool numberIn(String key, double min, double max, {bool integer = false}) {
      final value = params[key];
      if (value == null) return true;
      return value is num &&
          value.toDouble().isFinite &&
          value >= min &&
          value <= max &&
          (!integer || value is int);
    }

    bool numberList(
      String key,
      int minLength,
      int maxLength, {
      double min = 0,
      double max = 1,
      bool integer = false,
    }) {
      final value = params[key];
      return value == null ||
          (value is List<Object?> &&
              value.length >= minLength &&
              value.length <= maxLength &&
              value.every(
                (item) =>
                    item is num &&
                    item.toDouble().isFinite &&
                    item >= min &&
                    item <= max &&
                    (!integer || item is int),
              ));
    }

    bool stringList(String key, int minLength, int maxLength) {
      final value = params[key];
      return value == null ||
          (value is List<Object?> &&
              value.length >= minLength &&
              value.length <= maxLength &&
              value.every((item) => item is String && item.length <= 40));
    }

    if (!numberList('layers', 2, 8, min: 1, max: 12, integer: true)) {
      errors.add(
        'Object $id.params.layers must contain 2..8 integers within 1..12.',
      );
    }
    for (final key in ['tokens', 'labels', 'value_labels', 'stages', 'nodes']) {
      if (!stringList(key, 1, 8)) {
        errors.add('Object $id.params.$key must contain 1..8 short strings.');
      }
    }
    if (!numberList('values', 2, 12)) {
      errors.add(
        'Object $id.params.values must contain 2..12 numbers within 0..1.',
      );
    }
    for (final key in ['reach', 'lift']) {
      if (!numberIn(key, 0, 1)) {
        errors.add('Object $id.params.$key must be a number within 0..1.');
      }
    }
    if (!numberIn('rotation_degrees', -360, 360)) {
      errors.add(
        'Object $id.params.rotation_degrees must be within -360..360.',
      );
    }
    if (!numberIn('scale', .1, 3)) {
      errors.add('Object $id.params.scale must be within 0.1..3.');
    }
    final function = params['function'];
    if (function != null &&
        (function is! String ||
            !{'sin', 'quadratic', 'sigmoid'}.contains(function))) {
      errors.add('Object $id.params.function is unsupported.');
    }
    if (component == 'barChart') {
      final values = params['values'];
      final labels = params['labels'];
      final valueLabels = params['value_labels'];
      if (values is List<Object?> &&
          labels is List<Object?> &&
          valueLabels is List<Object?> &&
          (values.length != labels.length ||
              values.length != valueLabels.length)) {
        errors.add(
          'Object $id barChart values and labels must have matching lengths.',
        );
      }
    }
  }

  static void _rejectUnknownKeys(
    Map<String, Object?> value,
    Set<String> allowed,
    String path,
    List<String> errors,
  ) {
    for (final key in value.keys) {
      if (!allowed.contains(key)) errors.add('$path.$key is not allowed.');
    }
  }

  static void _rejectUnsafeData(
    Object? value,
    String path,
    List<String> errors,
  ) {
    if (value is String &&
        RegExp(
          r'^(https?|data|javascript):',
          caseSensitive: false,
        ).hasMatch(value.trim())) {
      errors.add('$path contains a forbidden external or executable URL.');
    } else if (value is Map<String, Object?>) {
      for (final entry in value.entries) {
        if ({
          'code',
          'script',
          'executable',
        }.contains(entry.key.toLowerCase())) {
          errors.add('$path.${entry.key} is forbidden.');
        }
        _rejectUnsafeData(entry.value, '$path.${entry.key}', errors);
      }
    } else if (value is List<Object?>) {
      for (var i = 0; i < value.length; i++) {
        _rejectUnsafeData(value[i], '$path[$i]', errors);
      }
    }
  }
}
