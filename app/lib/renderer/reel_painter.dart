import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

import '../domain/reel/reel.dart';
import 'reel_timeline.dart';
import 'scientific_component_painter.dart';

class ReelCanvas extends StatelessWidget {
  const ReelCanvas({super.key, required this.reel, required this.timeMs});
  final Reel reel;
  final int timeMs;

  @override
  Widget build(BuildContext context) => RepaintBoundary(
    key: ValueKey('repaint-${reel.paperId}'),
    child: CustomPaint(
      key: ValueKey('canvas-${reel.paperId}'),
      painter: ReelPainter(reel: reel, timeMs: timeMs),
      size: Size.infinite,
    ),
  );
}

class AnimatedReelCanvas extends StatelessWidget {
  const AnimatedReelCanvas({
    super.key,
    required this.reel,
    required this.progress,
  });
  final Reel reel;
  final Animation<double> progress;

  @override
  Widget build(BuildContext context) => RepaintBoundary(
    key: ValueKey('repaint-${reel.paperId}'),
    child: CustomPaint(
      key: ValueKey('canvas-${reel.paperId}'),
      painter: ReelPainter.animated(reel: reel, progress: progress),
      size: Size.infinite,
    ),
  );
}

class ReelPainter extends CustomPainter {
  ReelPainter({required this.reel, required this.timeMs})
    : progress = null,
      super();
  ReelPainter.animated({required this.reel, required this.progress})
    : timeMs = 0,
      super(repaint: progress);

  final Reel reel;
  final int timeMs;
  final Animation<double>? progress;
  int get currentTimeMs =>
      progress == null ? timeMs : (progress!.value * reel.durationMs).round();

  @override
  void paint(Canvas canvas, Size size) {
    final frame = ReelTimeline.frameAt(reel, currentTimeMs);
    final bounds = Offset.zero & size;
    canvas.drawRect(
      bounds,
      Paint()
        ..shader = ui.Gradient.radial(
          Offset(size.width * .5, size.height * .42),
          size.width * .82,
          const [Color(0xFF163644), Color(0xFF071219)],
        ),
    );
    final sceneRect = Rect.fromLTWH(
      size.width * .06,
      size.height * .24,
      size.width * .88,
      size.height * .53,
    );
    canvas.save();
    canvas.clipRect(sceneRect);
    _applyTransition(canvas, sceneRect, frame);
    _applyCamera(canvas, sceneRect, frame.scene);
    final needsLayer = frame.sceneOpacity < .999;
    if (needsLayer) {
      canvas.saveLayer(
        sceneRect,
        Paint()..color = Colors.white.withValues(alpha: frame.sceneOpacity),
      );
    }
    final objects = {
      for (final object in frame.scene.objects) object.id: object,
    };
    final children = <String?, List<ReelObject>>{};
    for (final object in frame.scene.objects) {
      final parent = object.data['parent_id'] as String?;
      children.putIfAbsent(parent, () => []).add(object);
    }
    final jsonOrder = <String, int>{
      for (var i = 0; i < frame.scene.objects.length; i++)
        frame.scene.objects[i].id: i,
    };
    for (final list in children.values) {
      list.sort((a, b) {
        final byLayer = a.integer('layer').compareTo(b.integer('layer'));
        return byLayer != 0
            ? byLayer
            : jsonOrder[a.id]!.compareTo(jsonOrder[b.id]!);
      });
    }
    for (final object in children[null] ?? const <ReelObject>[]) {
      _drawTree(canvas, sceneRect, object, frame.scene, objects, children, 0);
    }
    if (needsLayer) canvas.restore();
    canvas.restore();
  }

  void _applyTransition(Canvas canvas, Rect rect, ReelFrame frame) {
    final phase = frame.sceneOpacity;
    switch (frame.scene.transition) {
      case 'slideUp':
        canvas.translate(0, (1 - phase) * rect.height * .12);
      case 'zoom':
        final scale = .88 + .12 * phase;
        canvas.translate(rect.center.dx, rect.center.dy);
        canvas.scale(scale);
        canvas.translate(-rect.center.dx, -rect.center.dy);
    }
  }

  void _applyCamera(Canvas canvas, Rect rect, ReelScene scene) {
    double cameraX = 0, cameraY = 0, zoom = 1;
    for (final track in scene.tracks.where(
      (item) => item.target == '@camera',
    )) {
      final value = ReelTimeline.valueAt(track, currentTimeMs);
      switch (track.property) {
        case 'camera_x':
          cameraX = value;
        case 'camera_y':
          cameraY = value;
        case 'camera_zoom':
          zoom = value;
      }
    }
    canvas.translate(rect.center.dx, rect.center.dy);
    canvas.scale(zoom);
    canvas.translate(
      -rect.center.dx - cameraX * rect.width,
      -rect.center.dy - cameraY * rect.height,
    );
  }

  void _drawTree(
    Canvas canvas,
    Rect space,
    ReelObject object,
    ReelScene scene,
    Map<String, ReelObject> objects,
    Map<String?, List<ReelObject>> children,
    int depth,
  ) {
    if (depth > 4) return;
    final state = _stateFor(object, scene, objects, <String>{});
    final center = _centerFor(space, object, state);
    final color = _parseColor(object.string('color', '#61E4D2'))
        .withValues(alpha: state.opacity.clamp(0, 1));
    if (state.highlight > 0) {
      canvas.drawCircle(
        center,
        math.max(16, object.number('radius', .04) * space.width * 1.8),
        Paint()
          ..color = color.withValues(alpha: state.highlight * .18)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 14),
      );
    }
    canvas.save();
    canvas.translate(center.dx, center.dy);
    canvas.rotate(state.rotation * math.pi / 180);
    canvas.scale(state.scale);
    canvas.translate(-center.dx, -center.dy);
    final paint = Paint()
      ..color = color
      ..strokeWidth = math.max(
        1.4,
        object.number('stroke_width', .006) * space.width,
      )
      ..strokeCap = StrokeCap.round;
    if (object.type == 'group') {
      final groupRect = _objectRect(space, object, center);
      if (object.boolean('fill')) {
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            groupRect,
            Radius.circular(object.number('corner_radius', .02) * space.width),
          ),
          paint..color = color.withValues(alpha: .1),
        );
      }
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          groupRect,
          Radius.circular(object.number('corner_radius', .02) * space.width),
        ),
        paint..style = PaintingStyle.stroke,
      );
      if (object.boolean('clip')) {
        canvas.clipRRect(
          RRect.fromRectAndRadius(
            groupRect,
            Radius.circular(object.number('corner_radius', .02) * space.width),
          ),
        );
      }
      for (final child in children[object.id] ?? const <ReelObject>[]) {
        _drawTree(
          canvas,
          groupRect,
          child,
          scene,
          objects,
          children,
          depth + 1,
        );
      }
    } else {
      _drawPrimitive(canvas, space, object, state, center, color, paint);
    }
    canvas.restore();
  }

  _ObjectState _stateFor(
    ReelObject object,
    ReelScene scene,
    Map<String, ReelObject> objects,
    Set<String> resolving,
  ) {
    final values = <String, double>{
      'x': object.number('x'),
      'y': object.number('y'),
      'opacity': object.number('opacity', 1),
      'scale': object.number('scale', 1),
      'rotation': object.number('rotation'),
      'highlight': object.number('highlight'),
      'draw_progress': object.number('draw_progress', 1),
      'value': object.number('value'),
    };
    for (final track in scene.tracks.where(
      (item) => item.target == object.id,
    )) {
      values[track.property] = ReelTimeline.valueAt(track, currentTimeMs);
    }
    final relative = object.data['relative_to'] as String?;
    if (relative != null &&
        objects.containsKey(relative) &&
        resolving.add(object.id)) {
      final target = objects[relative]!;
      final targetState = _stateFor(target, scene, objects, resolving);
      values['x'] = targetState.x + object.number('offset_x');
      values['y'] = targetState.y + object.number('offset_y');
      resolving.remove(object.id);
    }
    return _ObjectState(
      x: values['x']!,
      y: values['y']!,
      opacity: values['opacity']!,
      scale: values['scale']!,
      rotation: values['rotation']!,
      highlight: values['highlight']!.clamp(0, 1),
      progress: values['draw_progress']!.clamp(0, 1),
      value: values['value']!,
    );
  }

  Offset _centerFor(Rect space, ReelObject object, _ObjectState state) {
    var center = Offset(
      space.left + state.x * space.width,
      space.top + state.y * space.height,
    );
    final width = object.number('width') * space.width;
    final height = object.number('height') * space.height;
    center += switch (object.string('anchor', 'center')) {
      'topLeft' => Offset(width / 2, height / 2),
      'top' => Offset(0, height / 2),
      'topRight' => Offset(-width / 2, height / 2),
      'left' => Offset(width / 2, 0),
      'right' => Offset(-width / 2, 0),
      'bottomLeft' => Offset(width / 2, -height / 2),
      'bottom' => Offset(0, -height / 2),
      'bottomRight' => Offset(-width / 2, -height / 2),
      _ => Offset.zero,
    };
    return center;
  }

  void _drawPrimitive(
    Canvas canvas,
    Rect space,
    ReelObject object,
    _ObjectState state,
    Offset center,
    Color color,
    Paint paint,
  ) {
    switch (object.type) {
      case 'circle':
        canvas.drawCircle(
          center,
          object.number('radius', .05) * space.width,
          paint,
        );
      case 'rect':
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            _objectRect(space, object, center),
            Radius.circular(object.number('corner_radius', .02) * space.width),
          ),
          paint,
        );
      case 'line':
      case 'arrow':
        final end = Offset(
          space.left + object.number('x2') * space.width,
          space.top + object.number('y2') * space.height,
        );
        final path = Path()
          ..moveTo(center.dx, center.dy)
          ..lineTo(end.dx, end.dy);
        _drawProgressPath(canvas, path, paint, state.progress, object);
        if ((object.type == 'arrow' || object.boolean('arrow_head')) &&
            state.progress > .94) {
          _drawArrowHead(canvas, center, end, paint);
        }
      case 'path':
      case 'polygon':
      case 'curve':
        final path = _pathFor(space, object);
        if (object.boolean('fill') && object.type == 'polygon') {
          canvas.drawPath(path, paint..style = PaintingStyle.fill);
        }
        _drawProgressPath(
          canvas,
          path,
          paint..style = PaintingStyle.stroke,
          state.progress,
          object,
        );
      case 'graph':
        _drawGraph(canvas, space, object, paint, state.progress);
      case 'text':
        _drawText(
          canvas,
          center,
          object.string('text'),
          object,
          color,
          space.width,
        );
      case 'symbol':
        _drawText(
          canvas,
          center,
          object.string('symbol'),
          object,
          color,
          space.width,
        );
      case 'numericText':
        final precision = object.integer('precision').clamp(0, 4);
        _drawText(
          canvas,
          center,
          '${object.string('prefix')}${state.value.toStringAsFixed(precision)}${object.string('suffix')}',
          object,
          color,
          space.width,
        );
      case 'particleFlow':
        _drawParticles(
          canvas,
          _pathFor(space, object),
          object,
          paint,
          state.progress,
        );
      case 'component':
        ScientificComponentPainter.draw(
          canvas,
          object,
          ComponentState(
            bounds: _objectRect(space, object, center),
            color: color,
            progress: state.progress,
            highlight: state.highlight,
          ),
        );
    }
  }

  Rect _objectRect(Rect space, ReelObject object, Offset center) =>
      Rect.fromCenter(
        center: center,
        width: object.number('width', .2) * space.width,
        height: object.number('height', .12) * space.height,
      );

  Path _pathFor(Rect rect, ReelObject object) {
    final points = object.points;
    final path = Path();
    if (points.isEmpty) return path;
    Offset map(Offset p) =>
        Offset(rect.left + p.dx * rect.width, rect.top + p.dy * rect.height);
    final first = map(points.first);
    path.moveTo(first.dx, first.dy);
    if (object.type == 'curve' && points.length >= 4) {
      final a = map(points[1]), b = map(points[2]), c = map(points[3]);
      path.cubicTo(a.dx, a.dy, b.dx, b.dy, c.dx, c.dy);
    } else {
      for (final point in points.skip(1)) {
        final p = map(point);
        path.lineTo(p.dx, p.dy);
      }
    }
    if (object.boolean('closed') || object.type == 'polygon') path.close();
    return path;
  }

  void _drawProgressPath(
    Canvas canvas,
    Path path,
    Paint paint,
    double progress,
    ReelObject object,
  ) {
    final metrics = path.computeMetrics().toList();
    final total = metrics.fold<double>(0, (sum, metric) => sum + metric.length);
    var remaining = total * progress;
    for (final metric in metrics) {
      if (remaining <= 0) break;
      final extracted = metric.extractPath(
        0,
        math.min(metric.length, remaining),
      );
      final dash = object.data['dash'];
      dash is List<Object?>
          ? _drawDashed(
              canvas,
              extracted,
              paint,
              (dash[0]! as num).toDouble() * 100,
              (dash[1]! as num).toDouble() * 100,
            )
          : canvas.drawPath(extracted, paint);
      remaining -= metric.length;
    }
  }

  void _drawDashed(
    Canvas canvas,
    Path path,
    Paint paint,
    double dash,
    double gap,
  ) {
    for (final metric in path.computeMetrics()) {
      for (
        double distance = 0;
        distance < metric.length;
        distance += dash + gap
      ) {
        canvas.drawPath(
          metric.extractPath(
            distance,
            math.min(distance + dash, metric.length),
          ),
          paint,
        );
      }
    }
  }

  void _drawParticles(
    Canvas canvas,
    Path path,
    ReelObject object,
    Paint paint,
    double progress,
  ) {
    final metrics = path.computeMetrics().toList();
    if (metrics.isEmpty) return;
    final metric = metrics.first;
    canvas.drawPath(
      path,
      paint
        ..style = PaintingStyle.stroke
        ..color = paint.color.withValues(alpha: .25),
    );
    final count = object.integer('particle_count', 6);
    for (var i = 0; i < count; i++) {
      final distance = ((progress + i / count) % 1) * metric.length;
      final tangent = metric.getTangentForOffset(distance);
      if (tangent != null) {
        canvas.drawCircle(
          tangent.position,
          math.max(2.5, paint.strokeWidth * 1.2),
          Paint()..color = paint.color,
        );
      }
    }
  }

  void _drawGraph(
    Canvas canvas,
    Rect rect,
    ReelObject object,
    Paint paint,
    double progress,
  ) {
    final origin = Offset(
      rect.left + object.number('x') * rect.width,
      rect.top + object.number('y') * rect.height,
    );
    final width = object.number('width', .5) * rect.width,
        height = object.number('height', .3) * rect.height;
    final values = ((object.data['values'] as List<Object?>?) ?? const [])
        .map((e) => (e! as num).toDouble())
        .toList();
    if (values.length < 2) return;
    final axis = Paint()
      ..color = Colors.white.withValues(alpha: .28)
      ..strokeWidth = 1;
    canvas.drawLine(origin, origin.translate(width, 0), axis);
    canvas.drawLine(origin, origin.translate(0, -height), axis);
    final path = Path();
    for (var i = 0; i < values.length; i++) {
      final point = Offset(
        origin.dx + width * i / (values.length - 1),
        origin.dy - height * values[i].clamp(0, 1),
      );
      i == 0
          ? path.moveTo(point.dx, point.dy)
          : path.lineTo(point.dx, point.dy);
    }
    _drawProgressPath(
      canvas,
      path,
      paint
        ..style = PaintingStyle.stroke
        ..strokeWidth = 4,
      progress,
      object,
    );
  }

  void _drawText(
    Canvas canvas,
    Offset center,
    String text,
    ReelObject object,
    Color color,
    double width,
  ) {
    final painter = TextPainter(
      text: TextSpan(
        text: text,
        style: TextStyle(
          color: color,
          fontSize: object.number('font_size', .045) * width,
          fontWeight: FontWeight.w700,
          height: 1.1,
        ),
      ),
      textDirection: TextDirection.ltr,
      textAlign: TextAlign.center,
    )..layout(maxWidth: width * object.number('max_width', .7));
    painter.paint(
      canvas,
      center - Offset(painter.width / 2, painter.height / 2),
    );
  }

  void _drawArrowHead(Canvas canvas, Offset start, Offset end, Paint paint) {
    final angle = math.atan2(end.dy - start.dy, end.dx - start.dx),
        length = math.max(8, paint.strokeWidth * 3).toDouble();
    canvas.drawLine(
      end,
      end - Offset(math.cos(angle - .55), math.sin(angle - .55)) * length,
      paint,
    );
    canvas.drawLine(
      end,
      end - Offset(math.cos(angle + .55), math.sin(angle + .55)) * length,
      paint,
    );
  }

  Color _parseColor(String hex) {
    final value = hex.replaceFirst('#', '');
    return Color(int.parse(value.length == 6 ? 'FF$value' : value, radix: 16));
  }

  @override
  bool shouldRepaint(covariant ReelPainter oldDelegate) =>
      oldDelegate.timeMs != timeMs ||
      oldDelegate.reel != reel ||
      oldDelegate.progress != progress;
}

class _ObjectState {
  const _ObjectState({
    required this.x,
    required this.y,
    required this.opacity,
    required this.scale,
    required this.rotation,
    required this.highlight,
    required this.progress,
    required this.value,
  });
  final double x, y, opacity, scale, rotation, highlight, progress, value;
}
