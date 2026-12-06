import 'dart:ui';

class Reel {
  const Reel({
    required this.schemaVersion,
    required this.paperId,
    required this.title,
    required this.subtitle,
    required this.durationMs,
    required this.language,
    required this.fixtureLabel,
    required this.claims,
    required this.scenes,
    required this.captions,
  });
  final int schemaVersion;
  final String paperId;
  final String title;
  final String subtitle;
  final int durationMs;
  final String language;
  final String fixtureLabel;
  final List<ReelClaim> claims;
  final List<ReelScene> scenes;
  final List<ReelCaption> captions;

  factory Reel.fromJson(Map<String, Object?> json) => Reel(
    schemaVersion: json['schema_version']! as int,
    paperId: json['paper_id']! as String,
    title: json['title']! as String,
    subtitle: json['subtitle']! as String,
    durationMs: json['duration_ms']! as int,
    language: json['language']! as String,
    fixtureLabel: json['fixture_label']! as String,
    claims: (json['claims']! as List<Object?>)
        .map((e) => ReelClaim.fromJson(e! as Map<String, Object?>))
        .toList(growable: false),
    scenes: (json['scenes']! as List<Object?>)
        .map((e) => ReelScene.fromJson(e! as Map<String, Object?>))
        .toList(growable: false),
    captions: (json['captions']! as List<Object?>)
        .map((e) => ReelCaption.fromJson(e! as Map<String, Object?>))
        .toList(growable: false),
  );
}

class ReelClaim {
  const ReelClaim({
    required this.id,
    required this.text,
    required this.page,
    required this.section,
    required this.quote,
  });
  final String id;
  final String text;
  final int page;
  final String section;
  final String quote;
  factory ReelClaim.fromJson(Map<String, Object?> json) => ReelClaim(
    id: json['id']! as String,
    text: json['text']! as String,
    page: json['page']! as int,
    section: json['section']! as String,
    quote: json['quote']! as String,
  );
}

class ReelScene {
  const ReelScene({
    required this.id,
    required this.startMs,
    required this.endMs,
    required this.narration,
    required this.claimIds,
    required this.objects,
    required this.tracks,
    required this.transition,
  });
  final String id;
  final int startMs;
  final int endMs;
  final String narration;
  final List<String> claimIds;
  final List<ReelObject> objects;
  final List<ReelTrack> tracks;
  final String transition;
  factory ReelScene.fromJson(Map<String, Object?> json) => ReelScene(
    id: json['id']! as String,
    startMs: json['start_ms']! as int,
    endMs: json['end_ms']! as int,
    narration: json['narration']! as String,
    claimIds: (json['claim_ids']! as List<Object?>).cast<String>(),
    objects: (json['objects']! as List<Object?>)
        .map((e) => ReelObject.fromJson(e! as Map<String, Object?>))
        .toList(growable: false),
    tracks: (json['tracks']! as List<Object?>)
        .map((e) => ReelTrack.fromJson(e! as Map<String, Object?>))
        .toList(growable: false),
    transition: json['transition'] as String? ?? 'fade',
  );
}

class ReelObject {
  ReelObject({required this.id, required this.type, required this.data});
  final String id;
  final String type;
  final Map<String, Object?> data;
  factory ReelObject.fromJson(Map<String, Object?> json) => ReelObject(
    id: json['id']! as String,
    type: json['type']! as String,
    data: Map.unmodifiable(json),
  );
  double number(String key, [double fallback = 0]) =>
      (data[key] as num?)?.toDouble() ?? fallback;
  String string(String key, [String fallback = '']) =>
      data[key] as String? ?? fallback;
  bool boolean(String key, [bool fallback = false]) =>
      data[key] as bool? ?? fallback;
  int integer(String key, [int fallback = 0]) => data[key] as int? ?? fallback;
  Map<String, Object?> map(String key) =>
      (data[key] as Map<String, Object?>?) ?? const {};
  List<Offset> get points => ((data['points'] as List<Object?>?) ?? const [])
      .map((e) {
        final pair = e! as List<Object?>;
        return Offset(
          (pair[0]! as num).toDouble(),
          (pair[1]! as num).toDouble(),
        );
      })
      .toList(growable: false);
}

class ReelTrack {
  const ReelTrack({
    required this.target,
    required this.property,
    required this.easing,
    required this.keys,
  });
  final String target;
  final String property;
  final String easing;
  final List<ReelKeyframe> keys;
  factory ReelTrack.fromJson(Map<String, Object?> json) => ReelTrack(
    target: json['target']! as String,
    property: json['property']! as String,
    easing: json['easing'] as String? ?? 'linear',
    keys: (json['keys']! as List<Object?>)
        .map((e) => ReelKeyframe.fromJson(e! as Map<String, Object?>))
        .toList(growable: false),
  );
}

class ReelKeyframe {
  const ReelKeyframe({required this.timeMs, required this.value});
  final int timeMs;
  final double value;
  factory ReelKeyframe.fromJson(Map<String, Object?> json) => ReelKeyframe(
    timeMs: json['t_ms']! as int,
    value: (json['value']! as num).toDouble(),
  );
}

class ReelCaption {
  const ReelCaption({
    required this.startMs,
    required this.endMs,
    required this.text,
  });
  final int startMs;
  final int endMs;
  final String text;
  factory ReelCaption.fromJson(Map<String, Object?> json) => ReelCaption(
    startMs: json['start_ms']! as int,
    endMs: json['end_ms']! as int,
    text: json['text']! as String,
  );
}
