import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'core/theme/app_theme.dart';
import 'features/create/create_reel_screen.dart';
import 'features/feed/reel_feed_screen.dart';

final _router = GoRouter(
  routes: [
    GoRoute(
      path: '/',
      builder: (context, state) => ReelFeedScreen(
        initialPage: int.tryParse(state.uri.queryParameters['reel'] ?? '') ?? 0,
      ),
    ),
    GoRoute(
      path: '/create',
      builder: (context, state) => const CreateReelScreen(),
    ),
  ],
);

class PaperScrollApp extends StatelessWidget {
  const PaperScrollApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp.router(
    title: 'PaperScroll',
    debugShowCheckedModeBanner: false,
    theme: AppTheme.light,
    darkTheme: AppTheme.dark,
    themeMode: ThemeMode.dark,
    routerConfig: _router,
  );
}
