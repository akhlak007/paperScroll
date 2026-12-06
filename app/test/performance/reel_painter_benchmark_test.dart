import 'dart:convert';
import 'dart:ui';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/domain/reel/reel.dart';
import 'package:paperscroll/renderer/reel_painter.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('records CPU picture-building cost for a complex reel', () async {
    final json = (jsonDecode(
      await rootBundle.loadString('assets/seed/algorithm_lens.reel.json'),
    ) as Map<Object?, Object?>).cast<String, Object?>();
    final reel = Reel.fromJson(json);
    const frames = 240;
    final watch = Stopwatch()..start();
    for (var frame = 0; frame < frames; frame++) {
      final recorder = PictureRecorder();
      final canvas = Canvas(recorder);
      ReelPainter(
        reel: reel,
        timeMs: (reel.durationMs * frame / frames).round(),
      ).paint(canvas, const Size(400, 700));
      recorder.endRecording().dispose();
    }
    watch.stop();
    final averageUs = watch.elapsedMicroseconds / frames;
    // This is a CPU command-recording microbenchmark, not a GPU/mobile FPS claim.
    // ignore: avoid_print
    print(
      'PERF complex_reel frames=$frames total_ms=${watch.elapsedMilliseconds} average_us=${averageUs.toStringAsFixed(1)}',
    );
    expect(averageUs, lessThan(50000));
  });
}
