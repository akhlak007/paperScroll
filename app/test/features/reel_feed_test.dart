import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/data/seed_reel_repository.dart';
import 'package:paperscroll/domain/reel/reel.dart';
import 'package:paperscroll/features/feed/reel_feed_screen.dart';
import 'package:paperscroll/features/feed/reel_player.dart';

import '../domain/reel_validator_test.dart';

class _MemoryRepository implements ReelCatalogRepository {
  @override
  Future<List<Reel>> loadReels() async => [
    Reel.fromJson({
      ...validReelJson(),
      'paper_id': 'one',
      'title': 'First reel',
    }),
    Reel.fromJson({
      ...validReelJson(),
      'paper_id': 'two',
      'title': 'Second reel',
    }),
    Reel.fromJson({
      ...validReelJson(),
      'paper_id': 'three',
      'title': 'Third reel',
    }),
  ];
}

Widget _app() => ProviderScope(
  overrides: [
    reelCatalogRepositoryProvider.overrideWithValue(_MemoryRepository()),
  ],
  child: const MaterialApp(home: ReelFeedScreen()),
);

void main() {
  testWidgets('only the visible vertical reel is active after a swipe', (
    tester,
  ) async {
    await tester.pumpWidget(_app());
    await tester.pump(const Duration(milliseconds: 100));
    final firstState = tester.state<ReelPlayerState>(
      find.byKey(const ValueKey('reel-player-one')),
    );
    expect(firstState.debugIsAnimating, isTrue);
    var players = tester
        .widgetList<ReelPlayer>(find.byType(ReelPlayer))
        .toList();
    expect(
      players.where((player) => player.active).single.reel.title,
      'First reel',
    );

    await tester.fling(
      find.byKey(const ValueKey('vertical-reel-feed')),
      const Offset(0, -700),
      1200,
    );
    await tester.pump(const Duration(milliseconds: 700));
    players = tester.widgetList<ReelPlayer>(find.byType(ReelPlayer)).toList();
    expect(
      players.where((player) => player.active).single.reel.title,
      'Second reel',
    );
    expect(
      players.where((player) => player.reel.title == 'First reel'),
      isEmpty,
    );
    expect(firstState.mounted, isFalse);
    final secondState = tester.state<ReelPlayerState>(
      find.byKey(const ValueKey('reel-player-two')),
    );
    expect(secondState.debugIsAnimating, isTrue);
  });

  testWidgets('playback controls pause, seek, and replay', (tester) async {
    final reel = Reel.fromJson(validReelJson());
    await tester.pumpWidget(
      MaterialApp(home: ReelPlayer(reel: reel, active: true)),
    );
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(find.byTooltip('Pause'));
    await tester.pump();
    expect(
      tester.state<ReelPlayerState>(find.byType(ReelPlayer)).debugIsAnimating,
      isFalse,
    );
    expect(
      find.bySemanticsLabel(RegExp('Test fixture, paused')),
      findsOneWidget,
    );
    await tester.drag(find.byType(Slider), const Offset(120, 0));
    await tester.pump();
    expect(tester.takeException(), isNull);
    await tester.tap(find.byTooltip('Replay'));
    await tester.pump();
    expect(
      find.bySemanticsLabel(RegExp('Test fixture, playing')),
      findsOneWidget,
    );
  });

  testWidgets(
    'reduced motion shows a meaningful static frame and cannot animate',
    (tester) async {
      final reel = Reel.fromJson(validReelJson());
      await tester.pumpWidget(
        MaterialApp(
          home: ReelPlayer(
            key: const ValueKey('reduced'),
            reel: reel,
            active: true,
            reduceMotion: true,
          ),
        ),
      );
      final state = tester.state<ReelPlayerState>(
        find.byKey(const ValueKey('reduced')),
      );
      expect(state.debugIsAnimating, isFalse);
      expect(state.debugTimeMs, 500);
      expect(find.byTooltip('Motion disabled'), findsOneWidget);
      expect(
        find.byWidgetPredicate(
          (widget) => widget is IconButton && widget.onPressed == null,
        ),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('enabling reduced motion stops an active controller', (
    tester,
  ) async {
    final reel = Reel.fromJson(validReelJson());
    const key = ValueKey('dynamic-motion');
    await tester.pumpWidget(
      MaterialApp(
        home: ReelPlayer(key: key, reel: reel, active: true),
      ),
    );
    var state = tester.state<ReelPlayerState>(find.byKey(key));
    expect(state.debugIsAnimating, isTrue);
    await tester.pumpWidget(
      MaterialApp(
        home: ReelPlayer(
          key: key,
          reel: reel,
          active: true,
          reduceMotion: true,
        ),
      ),
    );
    state = tester.state<ReelPlayerState>(find.byKey(key));
    expect(state.debugIsAnimating, isFalse);
    expect(state.debugTimeMs, 500);
  });

  testWidgets('feed lays out without overflow on mobile and desktop', (
    tester,
  ) async {
    for (final size in [const Size(390, 844), const Size(1200, 800)]) {
      await tester.binding.setSurfaceSize(size);
      await tester.pumpWidget(_app());
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.takeException(), isNull, reason: '$size');
    }
    await tester.binding.setSurfaceSize(null);
  });

  testWidgets('visual region stays above caption and playback safe zone', (
    tester,
  ) async {
    final reel = Reel.fromJson(validReelJson());
    await tester.pumpWidget(
      MaterialApp(home: ReelPlayer(reel: reel, active: false)),
    );
    final visual = tester.getRect(
      find.byKey(const ValueKey('visual-safe-region')),
    );
    final controls = tester.getRect(
      find.byKey(const ValueKey('caption-controls')),
    );
    expect(visual.bottom, lessThanOrEqualTo(controls.top));
  });

  testWidgets('repeated feed scrolling keeps exactly one controller active', (
    tester,
  ) async {
    await tester.pumpWidget(_app());
    await tester.pump(const Duration(milliseconds: 100));
    for (var i = 0; i < 6; i++) {
      final direction = i.isEven ? -700.0 : 700.0;
      await tester.fling(
        find.byKey(const ValueKey('vertical-reel-feed')),
        Offset(0, direction),
        1200,
      );
      await tester.pump(const Duration(milliseconds: 650));
      final states = tester
          .stateList<ReelPlayerState>(find.byType(ReelPlayer))
          .toList();
      expect(states.where((state) => state.debugIsAnimating), hasLength(1));
      expect(tester.takeException(), isNull);
    }
  });
}
