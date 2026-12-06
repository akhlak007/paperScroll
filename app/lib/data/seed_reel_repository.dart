import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../domain/reel/reel.dart';
import '../domain/reel/reel_validator.dart';

abstract interface class ReelCatalogRepository {
  Future<List<Reel>> loadReels();
}

class SeedReelRepository implements ReelCatalogRepository {
  const SeedReelRepository();
  static const assets = [
    'assets/seed/neural_signal.reel.json',
    'assets/seed/robot_flow.reel.json',
    'assets/seed/evidence_curve.reel.json',
    'assets/seed/transformer_attention.reel.json',
    'assets/seed/algorithm_lens.reel.json',
  ];

  @override
  Future<List<Reel>> loadReels() async {
    final reels = <Reel>[];
    for (final path in assets) {
      final source = await rootBundle.loadString(path);
      final json = (jsonDecode(source) as Map<Object?, Object?>)
          .cast<String, Object?>();
      final result = ReelValidator.validate(json);
      if (!result.isValid) {
        throw FormatException(
          '$path failed reel.v1 validation:\n${result.errors.join('\n')}',
        );
      }
      reels.add(Reel.fromJson(json));
    }
    return List.unmodifiable(reels);
  }
}

final reelCatalogRepositoryProvider = Provider<ReelCatalogRepository>(
  (ref) => const SeedReelRepository(),
);
final seedReelsProvider = FutureProvider<List<Reel>>(
  (ref) => ref.watch(reelCatalogRepositoryProvider).loadReels(),
);
