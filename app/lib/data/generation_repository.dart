import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../domain/reel/reel.dart';
import '../domain/reel/reel_validator.dart';

class PaperUploadInfo {
  const PaperUploadInfo({
    required this.paperId,
    required this.title,
    required this.authors,
    required this.pageCount,
    required this.licenseInfo,
    required this.warnings,
    required this.sectionsDetected,
  });

  final String paperId;
  final String title;
  final List<String> authors;
  final int pageCount;
  final String licenseInfo;
  final List<String> warnings;
  final List<String> sectionsDetected;

  factory PaperUploadInfo.fromJson(Map<String, Object?> json) =>
      PaperUploadInfo(
        paperId: json['paper_id'] as String,
        title: json['title'] as String,
        authors: ((json['authors'] as List?) ?? const []).cast<String>(),
        pageCount: (json['page_count'] as num).toInt(),
        licenseInfo: (json['license_info'] as String?) ?? 'unknown',
        warnings: ((json['warnings'] as List?) ?? const []).cast<String>(),
        sectionsDetected: ((json['sections_detected'] as List?) ?? const [])
            .cast<String>(),
      );
}

class JobStatusInfo {
  const JobStatusInfo({
    required this.jobId,
    required this.paperId,
    required this.durationS,
    required this.stage,
    this.providerName = 'ollama',
    this.cacheHit = false,
    this.aiRequests = 0,
    this.errorCode,
    this.error,
    this.reviewStatus,
    this.artifactsAvailable = const [],
  });

  final String jobId;
  final String paperId;
  final int durationS;
  final String stage;
  final String providerName;
  final bool cacheHit;
  final int aiRequests;
  final String? errorCode;
  final String? error;
  final String? reviewStatus;
  final List<String> artifactsAvailable;

  bool get isTerminal =>
      stage == 'completed' || stage == 'failed' || stage == 'cancelled';

  factory JobStatusInfo.fromJson(Map<String, Object?> json) => JobStatusInfo(
    jobId: json['job_id'] as String,
    paperId: json['paper_id'] as String,
    durationS: (json['duration_s'] as num).toInt(),
    stage: json['stage'] as String,
    providerName: (json['provider_name'] as String?) ?? 'ollama',
    cacheHit: (json['cache_hit'] as bool?) ?? false,
    aiRequests: (json['ai_requests'] as num?)?.toInt() ?? 0,
    errorCode: json['error_code'] as String?,
    error: json['error'] as String?,
    reviewStatus: json['review_status'] as String?,
    artifactsAvailable: ((json['artifacts_available'] as List?) ?? const [])
        .cast<String>(),
  );
}

class BackendHealthInfo {
  const BackendHealthInfo({
    required this.reachable,
    required this.ollamaReachable,
    required this.configuredModel,
    required this.installedModels,
    this.geminiConfigured = false,
    this.geminiModel = 'gemini-3.8-flash',
    this.cacheEntriesCount = 0,
  });

  final bool reachable;
  final bool ollamaReachable;
  final String configuredModel;
  final List<String> installedModels;
  final bool geminiConfigured;
  final String geminiModel;
  final int cacheEntriesCount;
}

abstract interface class GenerationClient {
  Future<BackendHealthInfo> checkHealth();
  Future<PaperUploadInfo> uploadPdf(Uint8List bytes, String filename);
  Future<JobStatusInfo> createJob(
    String paperId,
    int durationS, {
    String provider = 'ollama',
    bool cloudConsent = false,
    String documentVisibility = 'private',
  });
  Future<JobStatusInfo> getJobStatus(String jobId);
  Future<JobStatusInfo> cancelJob(String jobId);
  Future<Reel> getGeneratedReel(String jobId);
  Future<void> deleteJob(String jobId);
  Future<void> deletePaper(String paperId);
}

class HttpGenerationClient implements GenerationClient {
  HttpGenerationClient({
    this.baseUrl = 'http://127.0.0.1:8787',
    http.Client? client,
  }) : _client = client ?? http.Client();

  final String baseUrl;
  final http.Client _client;

  @override
  Future<BackendHealthInfo> checkHealth() async {
    try {
      final resp = await _client
          .get(Uri.parse('$baseUrl/health'))
          .timeout(const Duration(seconds: 3));
      if (resp.statusCode != 200) {
        return const BackendHealthInfo(
          reachable: false,
          ollamaReachable: false,
          configuredModel: '',
          installedModels: [],
        );
      }
      final data = (jsonDecode(resp.body) as Map).cast<String, Object?>();
      return BackendHealthInfo(
        reachable: true,
        ollamaReachable: (data['ollama_reachable'] as bool?) ?? false,
        configuredModel: (data['configured_model'] as String?) ?? '',
        installedModels: ((data['installed_models'] as List?) ?? const [])
            .cast<String>(),
        geminiConfigured: (data['gemini_configured'] as bool?) ?? false,
        geminiModel: (data['gemini_model'] as String?) ?? 'gemini-3.8-flash',
        cacheEntriesCount: (data['cache_entries_count'] as num?)?.toInt() ?? 0,
      );
    } catch (_) {
      return const BackendHealthInfo(
        reachable: false,
        ollamaReachable: false,
        configuredModel: '',
        installedModels: [],
      );
    }
  }

  @override
  Future<PaperUploadInfo> uploadPdf(Uint8List bytes, String filename) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/v1/papers/upload'),
    );
    request.files.add(
      http.MultipartFile.fromBytes('file', bytes, filename: filename),
    );
    final streamed = await _client
        .send(request)
        .timeout(const Duration(seconds: 35));
    final body = await streamed.stream.bytesToString();
    final decoded = jsonDecode(body);
    if (streamed.statusCode != 200) {
      final detail = decoded is Map ? decoded['detail'] : body;
      throw FormatException(
        detail is Map ? (detail['message']?.toString() ?? body) : '$detail',
      );
    }
    return PaperUploadInfo.fromJson((decoded as Map).cast<String, Object?>());
  }

  @override
  Future<JobStatusInfo> createJob(
    String paperId,
    int durationS, {
    String provider = 'ollama',
    bool cloudConsent = false,
    String documentVisibility = 'private',
  }) async {
    final resp = await _client
        .post(
          Uri.parse('$baseUrl/v1/jobs'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'paper_id': paperId,
            'duration_s': durationS,
            'provider': provider,
            'cloud_consent': cloudConsent,
            'document_visibility': documentVisibility,
          }),
        )
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 201) {
      final decoded = jsonDecode(resp.body);
      final detail = decoded is Map ? decoded['detail'] : resp.body;
      throw FormatException(
        detail is Map
            ? (detail['message']?.toString() ?? resp.body)
            : '$detail',
      );
    }
    return JobStatusInfo.fromJson(
      (jsonDecode(resp.body) as Map).cast<String, Object?>(),
    );
  }

  @override
  Future<JobStatusInfo> getJobStatus(String jobId) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/v1/jobs/$jobId'))
        .timeout(const Duration(seconds: 5));
    if (resp.statusCode != 200) {
      throw FormatException('Status check failed (${resp.statusCode})');
    }
    return JobStatusInfo.fromJson(
      (jsonDecode(resp.body) as Map).cast<String, Object?>(),
    );
  }

  @override
  Future<JobStatusInfo> cancelJob(String jobId) async {
    final resp = await _client
        .post(Uri.parse('$baseUrl/v1/jobs/$jobId/cancel'))
        .timeout(const Duration(seconds: 5));
    if (resp.statusCode != 200) {
      throw FormatException('Cancel failed (${resp.statusCode})');
    }
    return JobStatusInfo.fromJson(
      (jsonDecode(resp.body) as Map).cast<String, Object?>(),
    );
  }

  @override
  Future<Reel> getGeneratedReel(String jobId) async {
    final resp = await _client
        .get(Uri.parse('$baseUrl/v1/jobs/$jobId/reel'))
        .timeout(const Duration(seconds: 10));
    if (resp.statusCode != 200) {
      throw FormatException('Generated reel unavailable (${resp.statusCode})');
    }
    final json = (jsonDecode(resp.body) as Map<Object?, Object?>)
        .cast<String, Object?>();
    final validation = ReelValidator.validate(json);
    if (!validation.isValid) {
      throw FormatException(
        'Generated reel failed local validation:\n${validation.errors.join('\n')}',
      );
    }
    return Reel.fromJson(json);
  }

  @override
  Future<void> deleteJob(String jobId) async {
    await _client
        .delete(Uri.parse('$baseUrl/v1/jobs/$jobId'))
        .timeout(const Duration(seconds: 5));
  }

  @override
  Future<void> deletePaper(String paperId) async {
    await _client
        .delete(Uri.parse('$baseUrl/v1/papers/$paperId'))
        .timeout(const Duration(seconds: 5));
  }
}

final generationClientProvider = Provider<GenerationClient>(
  (ref) => HttpGenerationClient(),
);
