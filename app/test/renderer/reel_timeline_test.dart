import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/domain/reel/reel.dart';
import 'package:paperscroll/renderer/reel_timeline.dart';

import '../domain/reel_validator_test.dart';

void main() {
  test('interpolates linear track values and clamps endpoints', () {
    final reel = Reel.fromJson(validReelJson());
    final track = reel.scenes.single.tracks.single;
    expect(ReelTimeline.valueAt(track, -100), .2);
    expect(ReelTimeline.valueAt(track, 500), closeTo(.5, .0001));
    expect(ReelTimeline.valueAt(track, 1200), .8);
  });

  test('selects synchronized scene and caption at seek time', () {
    final reel = Reel.fromJson(validReelJson());
    final frame = ReelTimeline.frameAt(reel, 500);
    expect(frame.scene.id, 's1');
    expect(frame.caption?.text, 'Synthetic caption');
    expect(frame.timeMs, 500);
    expect(frame.sceneOpacity, 1);
  });

  test('ease-in-out remains deterministic and monotonic', () {
    const track = ReelTrack(
      target: 'a',
      property: 'x',
      easing: 'easeInOut',
      keys: [
        ReelKeyframe(timeMs: 0, value: 0),
        ReelKeyframe(timeMs: 1000, value: 1),
      ],
    );
    final samples = [
      for (var t = 0; t <= 1000; t += 100) ReelTimeline.valueAt(track, t),
    ];
    expect(samples, orderedEquals([...samples]..sort()));
    expect(samples[5], closeTo(.5, .0001));
  });
}
