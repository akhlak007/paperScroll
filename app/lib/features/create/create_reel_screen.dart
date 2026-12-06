import 'dart:async';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_theme.dart';
import '../../data/generation_repository.dart';
import '../../domain/reel/reel.dart';
import '../feed/reel_player.dart';

typedef PdfPickerCallback =
    Future<({Uint8List bytes, String filename})?> Function();

class CreateReelScreen extends ConsumerStatefulWidget {
  const CreateReelScreen({super.key, this.onPickPdf});

  final PdfPickerCallback? onPickPdf;

  @override
  ConsumerState<CreateReelScreen> createState() => _CreateReelScreenState();
}

class _CreateReelScreenState extends ConsumerState<CreateReelScreen> {
  static const _stageLabels = <String, String>{
    'queued': 'Queued',
    'extracting': 'Extracting PDF text & sections',
    'analyzing': 'Analyzing research problem & method',
    'verifying_evidence': 'Verifying claims & numbers',
    'writing_script': 'Writing narration script',
    'composing_storyboard': 'Composing scientific storyboard',
    'compiling_animation': 'Compiling deterministic reel.v1',
    'validating': 'Validating scientific accuracy & schema',
    'completed': 'Completed',
    'failed': 'Failed',
    'cancelled': 'Cancelled',
  };

  BackendHealthInfo? _health;
  String? _selectedFilename;
  Uint8List? _selectedBytes;
  int _durationS = 30;
  String _provider = 'ollama';
  bool _cloudConsent = false;
  bool _isPublicPaper = false;
  PaperUploadInfo? _paper;
  JobStatusInfo? _job;
  Reel? _generatedReel;
  String? _error;
  bool _busy = false;
  Timer? _pollTimer;

  @override
  void initState() {
    super.initState();
    _refreshHealth();
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  Future<void> _refreshHealth() async {
    final health = await ref.read(generationClientProvider).checkHealth();
    if (!mounted) return;
    setState(() => _health = health);
  }

  Future<void> _pickPdf() async {
    setState(() => _error = null);
    if (widget.onPickPdf != null) {
      final picked = await widget.onPickPdf!();
      if (picked != null && mounted) {
        setState(() {
          _selectedBytes = picked.bytes;
          _selectedFilename = picked.filename;
          _paper = null;
          _job = null;
          _generatedReel = null;
        });
      }
      return;
    }

    final files = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['pdf'],
    );
    if (files.isEmpty) return;
    final file = files.first;
    final bytes = await file.xFile.readAsBytes();
    if (!mounted) return;
    setState(() {
      _selectedBytes = bytes;
      _selectedFilename = file.name;
      _paper = null;
      _job = null;
      _generatedReel = null;
    });
  }

  Future<void> _startGeneration() async {
    if (_selectedBytes == null || _selectedFilename == null) return;
    final client = ref.read(generationClientProvider);
    setState(() {
      _busy = true;
      _error = null;
      _generatedReel = null;
      _job = null;
    });

    try {
      final paper =
          _paper ?? await client.uploadPdf(_selectedBytes!, _selectedFilename!);
      if (!mounted) return;
      setState(() => _paper = paper);

      final job = await client.createJob(
        paper.paperId,
        _durationS,
        provider: _provider,
        cloudConsent: _cloudConsent,
        documentVisibility: _isPublicPaper ? 'approved_public' : 'private',
      );
      if (!mounted) return;
      setState(() => _job = job);
      _startPolling(job.jobId);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e.toString();
      });
    }
  }

  void _startPolling(String jobId) {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(milliseconds: 500), (_) async {
      await _pollOnce(jobId);
    });
    _pollOnce(jobId);
  }

  Future<void> _pollOnce(String jobId) async {
    final client = ref.read(generationClientProvider);
    try {
      final status = await client.getJobStatus(jobId);
      if (!mounted) return;
      setState(() => _job = status);

      if (status.isTerminal) {
        _pollTimer?.cancel();
        if (status.stage == 'completed') {
          final reel = await client.getGeneratedReel(jobId);
          if (!mounted) return;
          setState(() {
            _generatedReel = reel;
            _busy = false;
          });
        } else {
          setState(() {
            _busy = false;
            _error = status.error ?? 'Generation ${status.stage}.';
          });
        }
      }
    } catch (e) {
      _pollTimer?.cancel();
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e.toString();
      });
    }
  }

  Future<void> _cancelGeneration() async {
    final job = _job;
    if (job == null || job.isTerminal) return;
    _pollTimer?.cancel();
    final updated = await ref
        .read(generationClientProvider)
        .cancelJob(job.jobId);
    if (!mounted) return;
    setState(() {
      _job = updated;
      _busy = false;
      _error = updated.error ?? 'Cancelled by user.';
    });
  }

  Future<void> _deleteTemporaryData() async {
    final client = ref.read(generationClientProvider);
    _pollTimer?.cancel();
    if (_job != null) {
      await client.deleteJob(_job!.jobId);
    }
    if (_paper != null) {
      await client.deletePaper(_paper!.paperId);
    }
    if (!mounted) return;
    setState(() {
      _paper = null;
      _job = null;
      _generatedReel = null;
      _selectedBytes = null;
      _selectedFilename = null;
      _error = null;
      _busy = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Theme(
      data: AppTheme.light,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Create Private Reel'),
          leading: IconButton(
            tooltip: 'Back to feed',
            icon: const Icon(Icons.arrow_back),
            onPressed: () {
              if (context.canPop()) {
                context.pop();
              } else {
                context.go('/');
              }
            },
          ),
          actions: [
            if (_paper != null || _job != null)
              IconButton(
                tooltip: 'Delete temporary data',
                icon: const Icon(Icons.delete_outline),
                onPressed: _deleteTemporaryData,
              ),
          ],
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 720),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _PrivacyAndHealthBanner(
                    health: _health,
                    onRefresh: _refreshHealth,
                  ),
                  const SizedBox(height: 16),
                  _UploadControlsCard(
                    filename: _selectedFilename,
                    durationS: _durationS,
                    provider: _provider,
                    cloudConsent: _cloudConsent,
                    isPublicPaper: _isPublicPaper,
                    busy: _busy,
                    onPickPdf: _pickPdf,
                    onDurationChanged: (d) => setState(() => _durationS = d),
                    onProviderChanged: (p) => setState(() => _provider = p),
                    onCloudConsentChanged: (v) =>
                        setState(() => _cloudConsent = v),
                    onPublicPaperChanged: (v) =>
                        setState(() => _isPublicPaper = v),
                    onGenerate: _startGeneration,
                  ),
                  if (_paper != null) ...[
                    const SizedBox(height: 16),
                    _PaperSummaryCard(paper: _paper!),
                  ],
                  if (_job != null) ...[
                    const SizedBox(height: 16),
                    _JobStageCard(
                      job: _job!,
                      stageLabels: _stageLabels,
                      onCancel: _cancelGeneration,
                      onRetry: _startGeneration,
                    ),
                  ],
                  if (_error != null) ...[
                    const SizedBox(height: 12),
                    Card(
                      color: const Color(0xFFFFF4ED),
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Row(
                          children: [
                            const Icon(
                              Icons.warning_amber_rounded,
                              color: PaperScrollColors.warning,
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Text(
                                _error!,
                                style: const TextStyle(
                                  color: PaperScrollColors.warning,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                            if (!_busy && _selectedBytes != null)
                              TextButton(
                                onPressed: _startGeneration,
                                child: const Text('Retry'),
                              ),
                          ],
                        ),
                      ),
                    ),
                  ],
                  if (_generatedReel != null) ...[
                    const SizedBox(height: 20),
                    Text(
                      'Generated Research Reel (${_generatedReel!.fixtureLabel})',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 620,
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(24),
                        child: ReelPlayer(
                          key: ValueKey('generated-${_generatedReel!.paperId}'),
                          reel: _generatedReel!,
                          active: true,
                          reduceMotion: reduceMotion,
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    _EvidenceCard(claims: _generatedReel!.claims),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _PrivacyAndHealthBanner extends StatelessWidget {
  const _PrivacyAndHealthBanner({
    required this.health,
    required this.onRefresh,
  });

  final BackendHealthInfo? health;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) {
    final backendOk = health?.reachable ?? false;
    final ollamaOk = health?.ollamaReachable ?? false;
    final geminiStatus = health?.geminiConfigured ?? false
        ? 'Gemini ${health!.geminiModel} configured for consented public papers'
        : 'Gemini cloud not configured';
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(
              backendOk ? Icons.lock_outline : Icons.cloud_off_outlined,
              color: backendOk
                  ? PaperScrollColors.teal
                  : PaperScrollColors.warning,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                backendOk
                    ? 'Local backend ready · Ollama ${ollamaOk ? 'connected (${health!.configuredModel})' : 'not connected'} · $geminiStatus'
                    : 'Local backend not detected at 127.0.0.1:8787. Start the Python backend to generate from PDFs.',
              ),
            ),
            IconButton(
              tooltip: 'Refresh status',
              onPressed: onRefresh,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
      ),
    );
  }
}

class _UploadControlsCard extends StatelessWidget {
  const _UploadControlsCard({
    required this.filename,
    required this.durationS,
    required this.provider,
    required this.cloudConsent,
    required this.isPublicPaper,
    required this.busy,
    required this.onPickPdf,
    required this.onDurationChanged,
    required this.onProviderChanged,
    required this.onCloudConsentChanged,
    required this.onPublicPaperChanged,
    required this.onGenerate,
  });

  final String? filename;
  final int durationS;
  final String provider;
  final bool cloudConsent;
  final bool isPublicPaper;
  final bool busy;
  final VoidCallback onPickPdf;
  final ValueChanged<int> onDurationChanged;
  final ValueChanged<String> onProviderChanged;
  final ValueChanged<bool> onCloudConsentChanged;
  final ValueChanged<bool> onPublicPaperChanged;
  final VoidCallback onGenerate;

  @override
  Widget build(BuildContext context) {
    final canGenerate =
        !busy &&
        filename != null &&
        (provider == 'ollama' || (cloudConsent && isPublicPaper));
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '1. Select a research PDF (max 20 MB, 40 pages)',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                OutlinedButton.icon(
                  onPressed: busy ? null : onPickPdf,
                  icon: const Icon(Icons.upload_file),
                  label: const Text('Choose PDF'),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    filename ?? 'No PDF selected',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Text(
              '2. Target explanation length',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            SegmentedButton<int>(
              segments: const [
                ButtonSegment(value: 30, label: Text('30 seconds')),
                ButtonSegment(value: 60, label: Text('60 seconds')),
              ],
              selected: {durationS},
              onSelectionChanged: busy
                  ? null
                  : (selection) => onDurationChanged(selection.first),
            ),
            const SizedBox(height: 16),
            Text(
              '3. AI processing mode (zero paid fallback)',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'ollama', label: Text('Local Ollama')),
                ButtonSegment(value: 'gemini', label: Text('Gemini Free Tier')),
              ],
              selected: {provider},
              onSelectionChanged: busy
                  ? null
                  : (selection) => onProviderChanged(selection.first),
            ),
            if (provider == 'gemini') ...[
              const SizedBox(height: 8),
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: isPublicPaper,
                onChanged: busy
                    ? null
                    : (v) => onPublicPaperChanged(v ?? false),
                title: const Text(
                  'This is a publicly accessible paper (not private/confidential).',
                ),
              ),
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: cloudConsent,
                onChanged: busy
                    ? null
                    : (v) => onCloudConsentChanged(v ?? false),
                title: const Text(
                  'I consent to send selected passages to Google Gemini Free Tier.',
                ),
                subtitle: const Text(
                  'Google may use unpaid-tier inputs and outputs to improve products, and human reviewers may process them. Never use this mode for private or sensitive papers.',
                ),
              ),
            ],
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: canGenerate ? onGenerate : null,
              icon: const Icon(Icons.auto_awesome),
              label: Text(busy ? 'Generating...' : 'Generate Private Reel'),
            ),
          ],
        ),
      ),
    );
  }
}

class _PaperSummaryCard extends StatelessWidget {
  const _PaperSummaryCard({required this.paper});
  final PaperUploadInfo paper;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(paper.title, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 4),
          Text(
            '${paper.pageCount} pages · License: ${paper.licenseInfo} · Sections: ${paper.sectionsDetected.join(', ')}',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    ),
  );
}

class _JobStageCard extends StatelessWidget {
  const _JobStageCard({
    required this.job,
    required this.stageLabels,
    required this.onCancel,
    required this.onRetry,
  });

  final JobStatusInfo job;
  final Map<String, String> stageLabels;
  final VoidCallback onCancel;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final label = switch (job.errorCode) {
      'quota_exhausted' => 'Free quota exhausted',
      'scientific_verification_failed' => 'Failed scientific verification',
      'billing_required' => 'Paid access blocked',
      _ => stageLabels[job.stage] ?? job.stage,
    };
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                if (!job.isTerminal)
                  const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                else
                  Icon(
                    job.stage == 'completed'
                        ? Icons.check_circle_outline
                        : Icons.cancel_outlined,
                    color: job.stage == 'completed'
                        ? PaperScrollColors.teal
                        : PaperScrollColors.warning,
                  ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Stage: $label',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                if (!job.isTerminal)
                  TextButton(onPressed: onCancel, child: const Text('Cancel'))
                else if (job.stage == 'failed' || job.stage == 'cancelled')
                  TextButton(onPressed: onRetry, child: const Text('Retry')),
              ],
            ),
            if (job.cacheHit) ...[
              const SizedBox(height: 6),
              const Text(
                'Cached result found (0 AI requests used)',
                style: TextStyle(
                  color: PaperScrollColors.teal,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
            if (job.reviewStatus != null) ...[
              const SizedBox(height: 6),
              Text(
                'Status: ${switch (job.reviewStatus) {
                  'ai_generated' => 'AI generated — not yet validated',
                  'machine_validated' => 'Machine validated — not human reviewed',
                  'human_reviewed' => 'Human reviewed',
                  'verification_failed' => 'Scientific verification failed',
                  _ => job.reviewStatus,
                }} · Provider: ${job.providerName}',
              ),
            ],
            if (job.reviewStatus == null) ...[
              const SizedBox(height: 6),
              Text(
                job.providerName == 'gemini'
                    ? 'Processing: consented cloud text analysis · AI requests: ${job.aiRequests}'
                    : 'Processing: local Ollama · AI requests: ${job.aiRequests}',
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _EvidenceCard extends StatelessWidget {
  const _EvidenceCard({required this.claims});
  final List<ReelClaim> claims;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Supporting Research Evidence (${claims.length})',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          if (claims.isEmpty)
            const Text(
              'No verified claims attached. Treat as unverified draft.',
            )
          else
            for (final claim in claims)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${claim.id.toUpperCase()} · Page ${claim.page} · ${claim.section}',
                      style: const TextStyle(
                        fontWeight: FontWeight.w700,
                        color: PaperScrollColors.teal,
                      ),
                    ),
                    Text(claim.text),
                    Text(
                      '"${claim.quote}"',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
        ],
      ),
    ),
  );
}
