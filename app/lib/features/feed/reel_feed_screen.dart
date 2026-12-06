import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_theme.dart';
import '../../data/seed_reel_repository.dart';
import '../create/create_reel_screen.dart';
import 'reel_player.dart';

class ReelFeedScreen extends ConsumerStatefulWidget {
  const ReelFeedScreen({super.key, this.initialPage = 0});
  final int initialPage;
  @override
  ConsumerState<ReelFeedScreen> createState() => _ReelFeedScreenState();
}

class _ReelFeedScreenState extends ConsumerState<ReelFeedScreen> {
  late final PageController _pageController;
  late int _currentPage;

  @override
  void initState() {
    super.initState();
    _currentPage = widget.initialPage.clamp(0, 4);
    _pageController = PageController(initialPage: _currentPage);
  }

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final reels = ref.watch(seedReelsProvider);
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Scaffold(
      body: reels.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, stack) => _LoadError(
          message: error.toString(),
          onRetry: () => ref.invalidate(seedReelsProvider),
        ),
        data: (items) => LayoutBuilder(
          builder: (context, constraints) {
            final player = PageView.builder(
              key: const ValueKey('vertical-reel-feed'),
              controller: _pageController,
              scrollDirection: Axis.vertical,
              itemCount: items.length,
              onPageChanged: (page) => setState(() => _currentPage = page),
              itemBuilder: (context, index) => ReelPlayer(
                key: ValueKey('reel-player-${items[index].paperId}'),
                reel: items[index],
                active: index == _currentPage,
                reduceMotion: reduceMotion,
              ),
            );
            if (constraints.maxWidth < 1050) {
              return Stack(
                children: [
                  player,
                  Positioned(
                    top: 12,
                    right: 16,
                    child: SafeArea(
                      child: IconButton.filledTonal(
                        tooltip: 'Create from PDF',
                        onPressed: () {
                          final router = GoRouter.maybeOf(context);
                          if (router != null) {
                            router.push('/create');
                          } else {
                            Navigator.of(context).push(
                              MaterialPageRoute<void>(
                                builder: (_) => const CreateReelScreen(),
                              ),
                            );
                          }
                        },
                        icon: const Icon(Icons.upload_file),
                      ),
                    ),
                  ),
                ],
              );
            }
            return ColoredBox(
              color: const Color(0xFF0B1115),
              child: Row(
                children: [
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.all(56),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                width: 42,
                                height: 42,
                                decoration: BoxDecoration(
                                  color: PaperScrollColors.teal,
                                  borderRadius: BorderRadius.circular(12),
                                ),
                                child: const Icon(
                                  Icons.play_arrow_rounded,
                                  color: Colors.white,
                                ),
                              ),
                              const SizedBox(width: 14),
                              Text(
                                'PaperScroll',
                                style: Theme.of(context)
                                    .textTheme
                                    .headlineMedium,
                              ),
                            ],
                          ),
                          const SizedBox(height: 28),
                          Text(
                            'Scientific ideas,\nset in motion.',
                            style: Theme.of(context).textTheme.headlineMedium
                                ?.copyWith(fontSize: 42),
                          ),
                          const SizedBox(height: 18),
                          Text(
                            'Five local synthetic explainers demonstrate a validated scene graph, reusable scientific components, smooth motion, and vertical feed playback.',
                            style: Theme.of(context).textTheme.bodyLarge
                                ?.copyWith(color: const Color(0xFFAAB7BE)),
                          ),
                          const SizedBox(height: 28),
                          const Text(
                            'PHASE 3 · LOCAL PDF-TO-REEL',
                            style: TextStyle(
                              color: PaperScrollColors.accent,
                              fontSize: 12,
                              fontWeight: FontWeight.w800,
                              letterSpacing: 1.1,
                            ),
                          ),
                          const SizedBox(height: 16),
                          FilledButton.icon(
                            onPressed: () {
                              final router = GoRouter.maybeOf(context);
                              if (router != null) {
                                router.push('/create');
                              } else {
                                Navigator.of(context).push(
                                  MaterialPageRoute<void>(
                                    builder: (_) => const CreateReelScreen(),
                                  ),
                                );
                              }
                            },
                            icon: const Icon(Icons.upload_file),
                            label: const Text('Create from PDF'),
                          ),
                        ],
                      ),
                    ),
                  ),
                  Center(
                    child: Container(
                      width: 430,
                      margin: const EdgeInsets.symmetric(
                        vertical: 24,
                        horizontal: 48,
                      ),
                      clipBehavior: Clip.antiAlias,
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(30),
                        border: Border.all(color: const Color(0xFF31414A)),
                        boxShadow: const [
                          BoxShadow(color: Colors.black54, blurRadius: 40),
                        ],
                      ),
                      child: player,
                    ),
                  ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}

class _LoadError extends StatelessWidget {
  const _LoadError({required this.message, required this.onRetry});
  final String message;
  final VoidCallback onRetry;
  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 520),
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.error_outline, size: 48),
            const SizedBox(height: 16),
            Text(
              'The offline reels could not be validated.',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 16),
            FilledButton(onPressed: onRetry, child: const Text('Retry')),
          ],
        ),
      ),
    ),
  );
}
