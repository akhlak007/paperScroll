import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:paperscroll/data/generation_repository.dart';
import 'package:paperscroll/domain/reel/reel.dart';
import 'package:paperscroll/features/create/create_reel_screen.dart';
import 'package:paperscroll/features/feed/reel_player.dart';

import '../domain/reel_validator_test.dart';

class _FakeGenerationClient implements GenerationClient {
  int pollCount = 0;
  bool cancelled = false;
  bool deleted = false;

  @override
  Future<BackendHealthInfo> checkHealth() async => const BackendHealthInfo(
    reachable: true,
    ollamaReachable: true,
    configuredModel: 'qwen3:1.7b',
    installedModels: ['qwen3:1.7b'],
  );

  @override
  Future<PaperUploadInfo> uploadPdf(Uint8List bytes, String filename) async =>
      PaperUploadInfo(
        paperId: 'paper-abc123',
        title: 'Test Research Paper',
        authors: const ['A. Researcher'],
        pageCount: 4,
        licenseInfo: 'CC BY 4.0',
        warnings: const [],
        sectionsDetected: const ['Abstract', 'Method'],
      );

  @override
  Future<JobStatusInfo> createJob(
    String paperId,
    int durationS, {
    String provider = 'ollama',
    bool cloudConsent = false,
    String documentVisibility = 'private',
  }) async => JobStatusInfo(
    jobId: 'job-001',
    paperId: paperId,
    durationS: durationS,
    providerName: provider,
    stage: 'analyzing',
  );

  @override
  Future<JobStatusInfo> getJobStatus(String jobId) async {
    pollCount++;
    if (cancelled) {
      return const JobStatusInfo(
        jobId: 'job-001',
        paperId: 'paper-abc123',
        durationS: 30,
        stage: 'cancelled',
        error: 'Cancelled by user.',
      );
    }
    if (pollCount < 2) {
      return const JobStatusInfo(
        jobId: 'job-001',
        paperId: 'paper-abc123',
        durationS: 30,
        stage: 'verifying_evidence',
      );
    }
    return const JobStatusInfo(
      jobId: 'job-001',
      paperId: 'paper-abc123',
      durationS: 30,
      stage: 'completed',
      reviewStatus: 'machine_validated',
    );
  }

  @override
  Future<JobStatusInfo> cancelJob(String jobId) async {
    cancelled = true;
    return const JobStatusInfo(
      jobId: 'job-001',
      paperId: 'paper-abc123',
      durationS: 30,
      stage: 'cancelled',
      error: 'Cancelled by user.',
    );
  }

  @override
  Future<Reel> getGeneratedReel(String jobId) async => Reel.fromJson({
    ...validReelJson(),
    'paper_id': 'paper-abc123',
    'title': 'Generated Paper Reel',
    'fixture_label': 'AI Generated · Machine Validated',
  });

  @override
  Future<void> deleteJob(String jobId) async {
    deleted = true;
  }

  @override
  Future<void> deletePaper(String paperId) async {
    deleted = true;
  }
}

class _QuotaGenerationClient extends _FakeGenerationClient {
  @override
  Future<JobStatusInfo> getJobStatus(String jobId) async => const JobStatusInfo(
    jobId: 'job-001',
    paperId: 'paper-abc123',
    durationS: 30,
    providerName: 'gemini',
    stage: 'failed',
    errorCode: 'quota_exhausted',
    error: 'Free-tier quota exhausted. No paid fallback is enabled.',
  );
}

void main() {
  testWidgets(
    'CreateReelScreen uploads PDF, shows stages, plays validated reel, shows evidence, and deletes temporary data',
    (tester) async {
      final client = _FakeGenerationClient();
      await tester.pumpWidget(
        ProviderScope(
          overrides: [generationClientProvider.overrideWithValue(client)],
          child: MaterialApp(
            home: CreateReelScreen(
              onPickPdf: () async => (
                bytes: Uint8List.fromList(const [0x25, 0x50, 0x44, 0x46]),
                filename: 'sample.pdf',
              ),
            ),
          ),
        ),
      );
      await tester.pump();
      expect(find.textContaining('Ollama connected'), findsOneWidget);

      await tester.tap(find.text('Choose PDF'));
      await tester.pump();
      expect(find.text('sample.pdf'), findsOneWidget);

      await tester.tap(find.text('Generate Private Reel'));
      await tester.pump();
      expect(find.text('Test Research Paper'), findsOneWidget);

      await tester.pump(const Duration(milliseconds: 600));
      await tester.pump(const Duration(milliseconds: 600));
      expect(find.byType(ReelPlayer), findsOneWidget);
      expect(
        find.textContaining('Supporting Research Evidence'),
        findsOneWidget,
      );

      await tester.tap(find.byTooltip('Delete temporary data'));
      await tester.pump();
      expect(client.deleted, isTrue);
      expect(find.byType(ReelPlayer), findsNothing);
    },
  );

  testWidgets('Gemini Free Tier requires public-paper and consent checkboxes', (
    tester,
  ) async {
    final client = _FakeGenerationClient();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [generationClientProvider.overrideWithValue(client)],
        child: MaterialApp(
          home: CreateReelScreen(
            onPickPdf: () async => (
              bytes: Uint8List.fromList(const [0x25, 0x50, 0x44, 0x46]),
              filename: 'public.pdf',
            ),
          ),
        ),
      ),
    );
    await tester.pump();

    await tester.tap(find.text('Choose PDF'));
    await tester.pump();

    await tester.tap(find.text('Gemini Free Tier'));
    await tester.pump();
    expect(
      find.textContaining('I consent to send selected passages'),
      findsOneWidget,
    );

    final generateBtn = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Generate Private Reel'),
    );
    expect(generateBtn.onPressed, isNull);

    await tester.tap(find.textContaining('publicly accessible paper'));
    final consent = find.textContaining('I consent to send selected passages');
    await tester.ensureVisible(consent);
    await tester.tap(consent);
    await tester.pump();

    final enabledBtn = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Generate Private Reel'),
    );
    expect(enabledBtn.onPressed, isNotNull);
  });

  testWidgets('quota exhaustion is shown as a genuine terminal state', (
    tester,
  ) async {
    final client = _QuotaGenerationClient();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [generationClientProvider.overrideWithValue(client)],
        child: MaterialApp(
          home: CreateReelScreen(
            onPickPdf: () async => (
              bytes: Uint8List.fromList(const [0x25, 0x50, 0x44, 0x46]),
              filename: 'public.pdf',
            ),
          ),
        ),
      ),
    );
    await tester.pump();
    await tester.tap(find.text('Choose PDF'));
    await tester.pump();
    await tester.tap(find.text('Gemini Free Tier'));
    await tester.pump();
    await tester.tap(find.textContaining('publicly accessible paper'));
    final consent = find.textContaining('I consent to send selected passages');
    await tester.ensureVisible(consent);
    await tester.tap(consent);
    await tester.pump();
    final generate = find.text('Generate Private Reel');
    await tester.ensureVisible(generate);
    await tester.tap(generate);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 600));

    expect(find.text('Stage: Free quota exhausted'), findsOneWidget);
    expect(find.byType(ReelPlayer), findsNothing);
  });
}
