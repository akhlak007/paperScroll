import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/domain/reel/reel.dart';
import 'package:paperscroll/renderer/reel_painter.dart';

import '../domain/reel_validator_test.dart';

void main() {
  testWidgets('renders a scene graph into pixels at a requested time', (
    tester,
  ) async {
    final reel = Reel.fromJson(validReelJson());
    await tester.pumpWidget(
      MaterialApp(
        home: SizedBox(
          width: 360,
          height: 640,
          child: ReelCanvas(reel: reel, timeMs: 500),
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    final boundary = tester.renderObject<RenderRepaintBoundary>(
      find.byKey(const ValueKey('repaint-fixture-test')),
    );
    final image = await boundary.toImage(pixelRatio: 1);
    expect(image.width, greaterThan(0));
    expect(image.height, greaterThan(0));
    image.dispose();
  });
}
