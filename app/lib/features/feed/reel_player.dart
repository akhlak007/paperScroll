import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../domain/reel/reel.dart';
import '../../renderer/reel_painter.dart';
import '../../renderer/reel_timeline.dart';

class ReelPlayer extends StatefulWidget {
  const ReelPlayer({
    super.key,
    required this.reel,
    required this.active,
    this.reduceMotion = false,
  });
  final Reel reel;
  final bool active;
  final bool reduceMotion;

  @override
  State<ReelPlayer> createState() => ReelPlayerState();
}

class ReelPlayerState extends State<ReelPlayer>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  bool _pausedByUser = false;

  bool get _isPlaying =>
      widget.active && !_pausedByUser && _controller.isAnimating;
  @visibleForTesting
  bool get debugIsAnimating => _controller.isAnimating;
  @visibleForTesting
  int get debugTimeMs => (_controller.value * widget.reel.durationMs).round();

  double get _reducedMotionValue {
    final first = widget.reel.scenes.first;
    return ((first.startMs + first.endMs) / 2 / widget.reel.durationMs).clamp(
      0,
      1,
    );
  }

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: Duration(milliseconds: widget.reel.durationMs),
    );
    _syncPlayback();
  }

  @override
  void didUpdateWidget(covariant ReelPlayer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.reel.durationMs != widget.reel.durationMs) {
      _controller.duration = Duration(milliseconds: widget.reel.durationMs);
    }
    if (oldWidget.active != widget.active ||
        oldWidget.reduceMotion != widget.reduceMotion ||
        oldWidget.reel != widget.reel) {
      _syncPlayback();
    }
  }

  void _syncPlayback() {
    if (widget.reduceMotion) {
      _controller.stop();
      _controller.value = _reducedMotionValue;
    } else if (widget.active && !_pausedByUser) {
      _controller.repeat();
    } else {
      _controller.stop();
    }
  }

  void _togglePlayback() {
    if (widget.reduceMotion) return;
    setState(() {
      if (_controller.isAnimating) {
        _pausedByUser = true;
        _controller.stop();
      } else {
        _pausedByUser = false;
        if (widget.active) _controller.repeat();
      }
    });
  }

  void _replay() {
    _pausedByUser = false;
    _controller.value = widget.reduceMotion ? _reducedMotionValue : 0;
    if (widget.active && !widget.reduceMotion) {
      _controller.repeat();
    }
    setState(() {});
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final playingLabel = _isPlaying ? 'playing' : 'paused';
    return Semantics(
      label: '${widget.reel.title}, $playingLabel',
      child: Material(
        color: PaperScrollColors.reelBackground,
        child: SafeArea(
          child: Stack(
            fit: StackFit.expand,
            children: [
              Positioned.fill(
                key: const ValueKey('visual-safe-region'),
                bottom: 180,
                child: AnimatedReelCanvas(
                  reel: widget.reel,
                  progress: _controller,
                ),
              ),
              Positioned(
                key: const ValueKey('reel-header'),
                left: 20,
                right: 20,
                top: 12,
                child: _Header(reel: widget.reel),
              ),
              Positioned(
                key: const ValueKey('caption-controls'),
                left: 20,
                right: 20,
                bottom: 22,
                child: AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) {
                    final timeMs = (_controller.value * widget.reel.durationMs)
                        .round();
                    final frame = ReelTimeline.frameAt(widget.reel, timeMs);
                    return _Controls(
                      reel: widget.reel,
                      caption: frame.caption?.text ?? frame.scene.narration,
                      value: _controller.value,
                      playing: _isPlaying,
                      motionDisabled: widget.reduceMotion,
                      onToggle: _togglePlayback,
                      onReplay: _replay,
                      onSeek: (value) {
                        _controller.value = value;
                        setState(() {});
                      },
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({required this.reel});
  final Reel reel;
  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          DecoratedBox(
            decoration: BoxDecoration(
              color: PaperScrollColors.accent.withValues(alpha: .14),
              borderRadius: BorderRadius.circular(999),
            ),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
              child: Text(
                reel.fixtureLabel.toUpperCase(),
                style: const TextStyle(
                  color: PaperScrollColors.accent,
                  fontSize: 11,
                  fontWeight: FontWeight.w800,
                  letterSpacing: .7,
                ),
              ),
            ),
          ),
          const Spacer(),
          const Text(
            'OFFLINE',
            style: TextStyle(
              color: PaperScrollColors.muted,
              fontSize: 11,
              fontWeight: FontWeight.w700,
              letterSpacing: .8,
            ),
          ),
        ],
      ),
      const SizedBox(height: 18),
      Text(reel.title, style: Theme.of(context).textTheme.headlineMedium),
      const SizedBox(height: 8),
      Text(
        reel.subtitle,
        style: Theme.of(context).textTheme.bodyMedium
            ?.copyWith(color: const Color(0xFFC9D4D9)),
      ),
    ],
  );
}

class _Controls extends StatelessWidget {
  const _Controls({
    required this.reel,
    required this.caption,
    required this.value,
    required this.playing,
    required this.motionDisabled,
    required this.onToggle,
    required this.onReplay,
    required this.onSeek,
  });
  final Reel reel;
  final String caption;
  final double value;
  final bool playing;
  final bool motionDisabled;
  final VoidCallback onToggle;
  final VoidCallback onReplay;
  final ValueChanged<double> onSeek;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    mainAxisSize: MainAxisSize.min,
    children: [
      DecoratedBox(
        decoration: BoxDecoration(
          color: Colors.black.withValues(alpha: .58),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          child: Text(
            caption,
            key: const ValueKey('active-caption'),
            style: Theme.of(context).textTheme.bodyMedium
                ?.copyWith(color: Colors.white, height: 1.3),
          ),
        ),
      ),
      const SizedBox(height: 10),
      Row(
        children: [
          IconButton(
            onPressed: motionDisabled ? null : onToggle,
            tooltip: motionDisabled
                ? 'Motion disabled'
                : (playing ? 'Pause' : 'Play'),
            icon: Icon(
              playing ? Icons.pause_rounded : Icons.play_arrow_rounded,
            ),
            constraints: const BoxConstraints.tightFor(width: 48, height: 48),
          ),
          Expanded(
            child: Slider(
              value: value.clamp(0, 1),
              onChanged: onSeek,
              semanticFormatterCallback: (value) =>
                  '${(value * reel.durationMs / 1000).round()} seconds',
            ),
          ),
          IconButton(
            onPressed: onReplay,
            tooltip: 'Replay',
            icon: const Icon(Icons.replay_rounded),
            constraints: const BoxConstraints.tightFor(width: 48, height: 48),
          ),
          const SizedBox(width: 4),
          Text(
            '${(value * reel.durationMs / 1000).floor().toString().padLeft(2, '0')}:${(reel.durationMs / 1000).round()}s',
            style: const TextStyle(
              fontFeatures: [FontFeature.tabularFigures()],
              color: Color(0xFFC9D4D9),
              fontSize: 12,
            ),
          ),
        ],
      ),
    ],
  );
}
