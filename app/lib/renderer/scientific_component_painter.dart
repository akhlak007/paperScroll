import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../domain/reel/reel.dart';

class ComponentState {
  const ComponentState({
    required this.bounds,
    required this.color,
    required this.progress,
    required this.highlight,
  });
  final Rect bounds;
  final Color color;
  final double progress;
  final double highlight;
}

abstract final class ScientificComponentPainter {
  static void draw(Canvas canvas, ReelObject object, ComponentState state) {
    switch (object.string('component')) {
      case 'neuralNetwork':
        _neuralNetwork(canvas, object.map('params'), state);
      case 'transformerAttention':
        _transformerAttention(canvas, object.map('params'), state);
      case 'roboticArm':
        _roboticArm(canvas, object.map('params'), state);
      case 'algorithmSteps':
        _algorithmSteps(canvas, object.map('params'), state);
      case 'functionGraph':
        _functionGraph(canvas, object.map('params'), state);
      case 'barChart':
        _barChart(canvas, object.map('params'), state);
      case 'flowchart':
        _flowchart(canvas, object.map('params'), state);
      case 'visionPipeline':
        _visionPipeline(canvas, object.map('params'), state);
      case 'matrixTransform':
        _matrixTransform(canvas, object.map('params'), state);
      case 'dataFlow':
        _dataFlow(canvas, object.map('params'), state);
    }
  }

  static void _neuralNetwork(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final layers = _numbers(
      params['layers'],
      fallback: const [3, 5, 3],
    ).map((e) => e.round().clamp(1, 8)).toList();
    final labels = _strings(
      params['labels'],
      fallback: List.generate(layers.length, (i) => 'L${i + 1}'),
    );
    final positions = <List<Offset>>[];
    for (var layer = 0; layer < layers.length; layer++) {
      positions.add(
        List.generate(
          layers[layer],
          (node) => Offset(
            s.bounds.left + s.bounds.width * (layer + .5) / layers.length,
            s.bounds.top + s.bounds.height * (node + 1) / (layers[layer] + 1),
          ),
        ),
      );
    }
    final connection = Paint()
      ..color = Colors.white.withValues(alpha: .13)
      ..strokeWidth = 1;
    for (var layer = 0; layer < positions.length - 1; layer++) {
      for (final a in positions[layer]) {
        for (final b in positions[layer + 1]) {
          canvas.drawLine(a, b, connection);
        }
      }
    }
    final activeLayer = (s.progress * layers.length).floor().clamp(
      0,
      layers.length - 1,
    );
    for (var layer = 0; layer < positions.length; layer++) {
      for (var node = 0; node < positions[layer].length; node++) {
        final active =
            layer == activeLayer &&
            node == ((s.progress * 11).floor() % positions[layer].length);
        canvas.drawCircle(
          positions[layer][node],
          math.max(4, s.bounds.width * .022),
          Paint()
            ..color = active
                ? const Color(0xFF61E4D2)
                : (layer == positions.length - 1
                      ? const Color(0xFFE99BFF)
                      : s.color),
        );
        if (active) {
          canvas.drawCircle(
            positions[layer][node],
            s.bounds.width * .045,
            Paint()..color = const Color(0xFF61E4D2).withValues(alpha: .15),
          );
        }
      }
      if (layer < labels.length) {
        _label(
          canvas,
          labels[layer],
          Offset(positions[layer].first.dx, s.bounds.bottom - 6),
          s.bounds.width * .032,
          Colors.white70,
          maxWidth: s.bounds.width / layers.length,
        );
      }
    }
  }

  static void _transformerAttention(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final tokens = _strings(
      params['tokens'],
      fallback: const ['THE', 'MODEL', 'LEARNS', 'LINKS'],
    ).take(6).toList();
    final labels = _strings(
      params['labels'],
      fallback: const ['QUERY', 'KEY', 'VALUE'],
    );
    _label(
      canvas,
      labels.join(' · '),
      Offset(s.bounds.center.dx, s.bounds.top + s.bounds.height * .06),
      s.bounds.width * .035,
      Colors.white70,
      maxWidth: s.bounds.width * .9,
    );
    final centers = <Offset>[];
    for (var i = 0; i < tokens.length; i++) {
      final x = s.bounds.left + s.bounds.width * (i + .5) / tokens.length;
      final top = Offset(x, s.bounds.top + s.bounds.height * .25);
      final bottom = Offset(x, s.bounds.bottom - s.bounds.height * .18);
      centers.add(top);
      _label(
        canvas,
        tokens[i],
        bottom,
        s.bounds.width * .055,
        Colors.white,
        maxWidth: s.bounds.width / tokens.length,
      );
      canvas.drawCircle(
        top,
        s.bounds.width * .026,
        Paint()
          ..color =
              i ==
                  (s.progress * tokens.length).floor().clamp(
                    0,
                    tokens.length - 1,
                  )
              ? const Color(0xFF61E4D2)
              : s.color,
      );
    }
    final active = (s.progress * tokens.length).floor().clamp(
      0,
      tokens.length - 1,
    );
    for (var i = 0; i < centers.length; i++) {
      if (i == active) continue;
      final weight = .15 + .65 * (1 - (i - active).abs() / tokens.length);
      final path = Path()
        ..moveTo(centers[active].dx, centers[active].dy)
        ..quadraticBezierTo(
          s.bounds.center.dx,
          s.bounds.center.dy,
          centers[i].dx,
          centers[i].dy,
        );
      canvas.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1 + weight * 4
          ..color = const Color(0xFF61E4D2).withValues(alpha: weight),
      );
    }
  }

  static void _roboticArm(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final reach = ((params['reach'] as num?)?.toDouble() ?? .82).clamp(
      .45,
      1.0,
    );
    final lift = ((params['lift'] as num?)?.toDouble() ?? .28).clamp(.1, .5);
    final labels = _strings(
      params['labels'],
      fallback: const ['BASE', 'PAYLOAD'],
    );
    final base = Offset(
      s.bounds.left + s.bounds.width * .22,
      s.bounds.bottom - s.bounds.height * .12,
    );
    final target = Offset(
      s.bounds.left + s.bounds.width * (.64 + .18 * s.progress),
      s.bounds.top + s.bounds.height * (.62 - lift * s.progress),
    );
    final joint = Offset(
      base.dx + s.bounds.width * .25 * reach,
      base.dy - s.bounds.height * (.28 + .18 * s.progress),
    );
    final armPaint = Paint()
      ..color = const Color(0xFFD8E6EA)
      ..strokeWidth = math.max(8, s.bounds.width * .055)
      ..strokeCap = StrokeCap.round;
    canvas.drawLine(base, joint, armPaint);
    canvas.drawLine(joint, target, armPaint);
    final jointPaint = Paint()..color = s.color;
    for (final point in [base, joint, target]) {
      canvas.drawCircle(point, s.bounds.width * .045, jointPaint);
    }
    final box = Rect.fromCenter(
      center: target.translate(0, s.bounds.height * .09),
      width: s.bounds.width * .13,
      height: s.bounds.height * .13,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(box, const Radius.circular(6)),
      Paint()..color = const Color(0xFFF2B45F),
    );
    if (labels.isNotEmpty) {
      _label(
        canvas,
        labels.first,
        base.translate(0, 22),
        11,
        Colors.white70,
        maxWidth: 90,
      );
    }
    if (labels.length > 1) {
      _label(
        canvas,
        labels[1],
        box.bottomCenter.translate(0, 12),
        11,
        Colors.white70,
        maxWidth: 100,
      );
    }
  }

  static void _algorithmSteps(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final labels = _strings(
      params['labels'],
      fallback: const ['INPUT', 'SCORE', 'SELECT', 'OUTPUT'],
    ).take(6).toList();
    final active = (s.progress * labels.length).floor().clamp(
      0,
      labels.length - 1,
    );
    for (var i = 0; i < labels.length; i++) {
      final rect = Rect.fromLTWH(
        s.bounds.left,
        s.bounds.top + s.bounds.height * i / labels.length,
        s.bounds.width,
        s.bounds.height * .72 / labels.length,
      );
      canvas.drawRRect(
        RRect.fromRectAndRadius(rect, const Radius.circular(10)),
        Paint()
          ..color = (i <= active ? s.color : const Color(0xFF213641))
              .withValues(alpha: i == active ? 1 : .75),
      );
      _label(
        canvas,
        '${i + 1}  ${labels[i]}',
        rect.center,
        rect.height * .32,
        i <= active ? const Color(0xFF071219) : Colors.white,
        maxWidth: rect.width * .9,
      );
    }
  }

  static void _functionGraph(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final origin = Offset(
      s.bounds.left + s.bounds.width * .08,
      s.bounds.center.dy,
    );
    final axis = Paint()
      ..color = Colors.white.withValues(alpha: .25)
      ..strokeWidth = 1;
    canvas.drawLine(
      Offset(s.bounds.left, origin.dy),
      Offset(s.bounds.right, origin.dy),
      axis,
    );
    canvas.drawLine(
      Offset(s.bounds.center.dx, s.bounds.top),
      Offset(s.bounds.center.dx, s.bounds.bottom),
      axis,
    );
    final function = params['function'] as String? ?? 'sin';
    final labels = _strings(params['labels'], fallback: const ['x', 'f(x)']);
    final path = Path();
    final samples = 80;
    final visible = (samples * s.progress).round().clamp(1, samples);
    for (var i = 0; i <= visible; i++) {
      final t = i / samples;
      final x = -2 + 4 * t;
      final y = switch (function) {
        'quadratic' => (x * x - 2) / 3,
        'sigmoid' => 2 / (1 + math.exp(-2 * x)) - 1,
        _ => math.sin(x * math.pi),
      };
      final p = Offset(
        s.bounds.left + t * s.bounds.width,
        origin.dy - y * s.bounds.height * .38,
      );
      i == 0 ? path.moveTo(p.dx, p.dy) : path.lineTo(p.dx, p.dy);
    }
    canvas.drawPath(
      path,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 4
        ..strokeCap = StrokeCap.round
        ..color = s.color,
    );
    if (labels.length >= 2) {
      _label(
        canvas,
        labels[0],
        Offset(s.bounds.right - 10, origin.dy + 14),
        11,
        Colors.white70,
        maxWidth: 70,
      );
      _label(
        canvas,
        labels[1],
        Offset(s.bounds.center.dx + 18, s.bounds.top + 10),
        11,
        Colors.white70,
        maxWidth: 90,
      );
    }
  }

  static void _barChart(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final values = _numbers(
      params['values'],
      fallback: const [.42, .68, .81, .56],
    ).take(8).toList();
    final labels = _strings(
      params['labels'],
      fallback: List.generate(values.length, (i) => '${i + 1}'),
    );
    final valueLabels = _strings(
      params['value_labels'],
      fallback: List.generate(values.length, (_) => ''),
    );
    final gap = s.bounds.width / values.length;
    for (var i = 0; i < values.length; i++) {
      final height = s.bounds.height * .72 * values[i].clamp(0, 1) * s.progress;
      final bar = Rect.fromLTWH(
        s.bounds.left + gap * i + gap * .16,
        s.bounds.bottom - height - s.bounds.height * .14,
        gap * .68,
        height,
      );
      canvas.drawRRect(
        RRect.fromRectAndRadius(bar, const Radius.circular(6)),
        Paint()
          ..color = i == values.length - 1 ? const Color(0xFFF2B45F) : s.color,
      );
      if (i < labels.length) {
        _label(
          canvas,
          labels[i],
          Offset(bar.center.dx, s.bounds.bottom - s.bounds.height * .05),
          gap * .22,
          Colors.white70,
          maxWidth: gap,
        );
      }
      if (i < valueLabels.length && valueLabels[i].isNotEmpty) {
        _label(
          canvas,
          valueLabels[i],
          Offset(bar.center.dx, math.max(s.bounds.top + 10, bar.top - 10)),
          gap * .18,
          const Color(0xFFF2B45F),
          maxWidth: gap * .95,
        );
      }
    }
  }

  static void _flowchart(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final labels = _strings(
      params['labels'],
      fallback: const ['OBSERVE', 'DECIDE', 'ACT'],
    ).take(5).toList();
    final active = (s.progress * labels.length).floor().clamp(
      0,
      labels.length - 1,
    );
    for (var i = 0; i < labels.length; i++) {
      final center = Offset(
        s.bounds.center.dx,
        s.bounds.top + s.bounds.height * (i + .5) / labels.length,
      );
      final rect = Rect.fromCenter(
        center: center,
        width: s.bounds.width * .72,
        height: s.bounds.height * .18,
      );
      canvas.drawRRect(
        RRect.fromRectAndRadius(rect, const Radius.circular(12)),
        Paint()..color = i == active ? s.color : const Color(0xFF213641),
      );
      _label(
        canvas,
        labels[i],
        center,
        rect.height * .27,
        i == active ? const Color(0xFF071219) : Colors.white,
        maxWidth: rect.width * .9,
      );
      if (i < labels.length - 1) {
        final a = Offset(center.dx, rect.bottom + 3);
        final b = Offset(
          center.dx,
          s.bounds.top +
              s.bounds.height * (i + 1.5) / labels.length -
              rect.height / 2 -
              3,
        );
        canvas.drawLine(
          a,
          b,
          Paint()
            ..color = Colors.white38
            ..strokeWidth = 2,
        );
      }
    }
  }

  static void _visionPipeline(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final stageLabels = _strings(
      params['stages'],
      fallback: const ['INPUT', 'FEATURES', 'OUTPUT'],
    ).take(6).toList();
    final stages = stageLabels.length;
    for (var i = 0; i < stages; i++) {
      final center = Offset(
        s.bounds.left + s.bounds.width * (i + .5) / stages,
        s.bounds.center.dy,
      );
      final size = s.bounds.width / stages * .55;
      final rect = Rect.fromCenter(center: center, width: size, height: size);
      canvas.drawRRect(
        RRect.fromRectAndRadius(rect, const Radius.circular(9)),
        Paint()
          ..color = i <= (s.progress * stages).floor()
              ? s.color.withValues(alpha: .85)
              : const Color(0xFF20343D),
      );
      for (var gx = 1; gx < 3; gx++) {
        canvas.drawLine(
          Offset(rect.left + rect.width * gx / 3, rect.top),
          Offset(rect.left + rect.width * gx / 3, rect.bottom),
          Paint()..color = Colors.white24,
        );
      }
      for (var gy = 1; gy < 3; gy++) {
        canvas.drawLine(
          Offset(rect.left, rect.top + rect.height * gy / 3),
          Offset(rect.right, rect.top + rect.height * gy / 3),
          Paint()..color = Colors.white24,
        );
      }
      _label(
        canvas,
        stageLabels[i],
        Offset(center.dx, rect.bottom + 14),
        size * .17,
        Colors.white70,
        maxWidth: size * 1.2,
      );
      if (i < stages - 1) {
        canvas.drawLine(
          Offset(rect.right + 4, center.dy),
          Offset(
            s.bounds.left + s.bounds.width * (i + 1.5) / stages - size / 2 - 4,
            center.dy,
          ),
          Paint()
            ..color = Colors.white54
            ..strokeWidth = 2,
        );
      }
    }
  }

  static void _matrixTransform(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final center = s.bounds.center;
    final targetDegrees =
        ((params['rotation_degrees'] as num?)?.toDouble() ?? 60).clamp(
          -180,
          180,
        );
    final targetScale = ((params['scale'] as num?)?.toDouble() ?? .9).clamp(
      .3,
      1.4,
    );
    final labels = _strings(
      params['labels'],
      fallback: const ['INPUT', 'TRANSFORMED'],
    );
    final angle = s.progress * targetDegrees * math.pi / 180;
    final scale = .55 + (targetScale - .55) * s.progress;
    final points =
        [
          const Offset(-1, -1),
          const Offset(1, -1),
          const Offset(1, 1),
          const Offset(-1, 1),
        ].map((p) {
          final x =
              (p.dx * math.cos(angle) - p.dy * math.sin(angle)) *
              s.bounds.width *
              .22 *
              scale;
          final y =
              (p.dx * math.sin(angle) + p.dy * math.cos(angle)) *
              s.bounds.height *
              .22 *
              scale;
          return center + Offset(x, y);
        }).toList();
    final path = Path()..moveTo(points.first.dx, points.first.dy);
    for (final p in points.skip(1)) {
      path.lineTo(p.dx, p.dy);
    }
    path.close();
    canvas.drawPath(
      path,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 4
        ..color = s.color,
    );
    canvas.drawCircle(center, 5, Paint()..color = const Color(0xFFF2B45F));
    if (labels.isNotEmpty) {
      _label(
        canvas,
        labels.first,
        Offset(s.bounds.left + 55, s.bounds.bottom - 14),
        11,
        Colors.white70,
        maxWidth: 100,
      );
    }
    if (labels.length > 1) {
      _label(
        canvas,
        labels[1],
        Offset(s.bounds.right - 60, s.bounds.bottom - 14),
        11,
        const Color(0xFFF2B45F),
        maxWidth: 110,
      );
    }
  }

  static void _dataFlow(
    Canvas canvas,
    Map<String, Object?> params,
    ComponentState s,
  ) {
    final nodeLabels = _strings(
      params['nodes'],
      fallback: const ['INPUT', 'MEMORY', 'COMPUTE', 'OUTPUT'],
    ).take(8).toList();
    final count = nodeLabels.length;
    final nodes = List.generate(
      count,
      (i) => Offset(
        s.bounds.center.dx +
            math.cos(-math.pi / 2 + i * 2 * math.pi / count) *
                s.bounds.width *
                .38,
        s.bounds.center.dy +
            math.sin(-math.pi / 2 + i * 2 * math.pi / count) *
                s.bounds.height *
                .35,
      ),
    );
    final line = Paint()
      ..color = Colors.white.withValues(alpha: .22)
      ..strokeWidth = 2;
    for (var i = 0; i < nodes.length; i++) {
      canvas.drawLine(nodes[i], nodes[(i + 1) % nodes.length], line);
    }
    for (var i = 0; i < nodes.length; i++) {
      final node = nodes[i];
      canvas.drawCircle(node, s.bounds.width * .035, Paint()..color = s.color);
      _label(
        canvas,
        nodeLabels[i],
        node.translate(0, s.bounds.height * .09),
        s.bounds.width * .025,
        Colors.white70,
        maxWidth: s.bounds.width * .22,
      );
    }
    final segment = (s.progress * count).floor() % count;
    final local = (s.progress * count) % 1;
    final particle = Offset.lerp(
      nodes[segment],
      nodes[(segment + 1) % count],
      local,
    )!;
    canvas.drawCircle(
      particle,
      s.bounds.width * .025,
      Paint()..color = const Color(0xFFF2B45F),
    );
  }

  static List<double> _numbers(
    Object? value, {
    required List<double> fallback,
  }) => value is List<Object?>
      ? value.whereType<num>().map((e) => e.toDouble()).toList()
      : fallback;
  static List<String> _strings(
    Object? value, {
    required List<String> fallback,
  }) => value is List<Object?> ? value.whereType<String>().toList() : fallback;

  static void _label(
    Canvas canvas,
    String text,
    Offset center,
    double fontSize,
    Color color, {
    required double maxWidth,
  }) {
    final painter = TextPainter(
      text: TextSpan(
        text: text,
        style: TextStyle(
          fontSize: fontSize.clamp(9, 22),
          fontWeight: FontWeight.w700,
          color: color,
          height: 1,
        ),
      ),
      textDirection: TextDirection.ltr,
      textAlign: TextAlign.center,
    )..layout(maxWidth: maxWidth);
    painter.paint(
      canvas,
      center - Offset(painter.width / 2, painter.height / 2),
    );
  }
}
