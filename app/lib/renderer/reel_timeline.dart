import 'dart:math' as math;

import '../domain/reel/reel.dart';

class ReelFrame {
  const ReelFrame({
    required this.scene,
    required this.caption,
    required this.timeMs,
    required this.sceneOpacity,
  });
  final ReelScene scene;
  final ReelCaption? caption;
  final int timeMs;
  final double sceneOpacity;
}

abstract final class ReelTimeline {
  static ReelFrame frameAt(Reel reel, int requestedTimeMs) {
    final time = requestedTimeMs.clamp(0, reel.durationMs);
    final scene = reel.scenes.firstWhere(
      (item) =>
          time >= item.startMs &&
          (time < item.endMs || item == reel.scenes.last),
      orElse: () => reel.scenes.last,
    );
    ReelCaption? caption;
    for (final item in reel.captions) {
      if (time >= item.startMs && time < item.endMs) {
        caption = item;
        break;
      }
    }
    const transitionMs = 280;
    final fadeIn = ((time - scene.startMs) / transitionMs).clamp(0.0, 1.0);
    final fadeOut = ((scene.endMs - time) / transitionMs).clamp(0.0, 1.0);
    return ReelFrame(
      scene: scene,
      caption: caption,
      timeMs: time,
      sceneOpacity: math.min(fadeIn, fadeOut),
    );
  }

  static double valueAt(ReelTrack track, int timeMs) {
    if (timeMs <= track.keys.first.timeMs) return track.keys.first.value;
    if (timeMs >= track.keys.last.timeMs) return track.keys.last.value;
    for (var i = 0; i < track.keys.length - 1; i++) {
      final left = track.keys[i];
      final right = track.keys[i + 1];
      if (timeMs >= left.timeMs && timeMs <= right.timeMs) {
        final raw = (timeMs - left.timeMs) / (right.timeMs - left.timeMs);
        final eased = _ease(raw, track.easing);
        return left.value + (right.value - left.value) * eased;
      }
    }
    return track.keys.last.value;
  }

  static double _ease(double value, String easing) => switch (easing) {
    'easeIn' => value * value,
    'easeOut' => 1 - (1 - value) * (1 - value),
    'easeInOut' =>
      value < .5 ? 2 * value * value : 1 - math.pow(-2 * value + 2, 2) / 2,
    _ => value,
  }.toDouble();
}
