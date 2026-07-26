import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

// ignore: unused_element
const String _lanApiUrl = 'http://192.168.1.64:8000';

String get apiBaseUrl {
  const deployed = String.fromEnvironment('API_URL');
  if (deployed.isNotEmpty) return deployed;
  return 'http://localhost:8000';
}

void main() {
  runApp(const BudgetAbsorptionApp());
}

class BudgetAbsorptionApp extends StatelessWidget {
  const BudgetAbsorptionApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'County Budget Absorption Predictor',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.teal),
        inputDecorationTheme: const InputDecorationTheme(
          border: OutlineInputBorder(),
          contentPadding: EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        ),
      ),
      home: const PredictionPage(),
    );
  }
}

class PredictionPage extends StatefulWidget {
  const PredictionPage({super.key});

  @override
  State<PredictionPage> createState() => _PredictionPageState();
}

class _PredictionPageState extends State<PredictionPage> {

  final _transparencyCtrl = TextEditingController();
  final _participationCtrl = TextEditingController();
  final _internetCtrl = TextEditingController();
  final _ruralCtrl = TextEditingController();
  final _fiscalYearCtrl = TextEditingController();

  bool _loading = false;
  double? _prediction;
  String? _errorMessage;

  @override
  void dispose() {
    _transparencyCtrl.dispose();
    _participationCtrl.dispose();
    _internetCtrl.dispose();
    _ruralCtrl.dispose();
    _fiscalYearCtrl.dispose();
    super.dispose();
  }

  Future<void> _predict() async {
    final inputs = {
      'transparency_score': _transparencyCtrl.text,
      'public_participation_score': _participationCtrl.text,
      'internet_use_pct': _internetCtrl.text,
      'rural_pop_pct': _ruralCtrl.text,
    };

    if (inputs.values.any((v) => v.trim().isEmpty) ||
        _fiscalYearCtrl.text.trim().isEmpty) {
      setState(() {
        _prediction = null;
        _errorMessage = 'Please fill in all five fields before predicting.';
      });
      return;
    }

    final body = <String, dynamic>{
      for (final e in inputs.entries) e.key: double.tryParse(e.value.trim()),
      'fiscal_year': _fiscalYearCtrl.text.trim(),
    };
    if (body.values.any((v) => v == null)) {
      setState(() {
        _prediction = null;
        _errorMessage =
            'The first four fields must be numbers (e.g. 60, 10.5, 20, 80).';
      });
      return;
    }

    setState(() {
      _loading = true;
      _prediction = null;
      _errorMessage = null;
    });

    try {
      final response = await http
          .post(
            Uri.parse('$apiBaseUrl/predict'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(body),
          )
          .timeout(const Duration(seconds: 15));

      final decoded = jsonDecode(response.body);
      if (response.statusCode == 200) {
        setState(() {
          _prediction =
              (decoded['predicted_dev_absorption_pct'] as num).toDouble();
        });
      } else if (response.statusCode == 422) {
        final details = (decoded['detail'] as List)
            .map((d) => '• ${d['loc'].last}: ${d['msg']}')
            .join('\n');
        setState(() => _errorMessage = 'Values out of range:\n$details');
      } else {
        setState(() =>
            _errorMessage = 'Server error (${response.statusCode}). Try again.');
      }
    } catch (_) {
      setState(() => _errorMessage =
          'Cannot reach the API at $apiBaseUrl.\n'
          'Is the server running? (uv run uvicorn api.app.main:app '
          '--host 0.0.0.0 --port 8000)\n'
          'On a USB-connected phone, also run: adb reverse tcp:8000 tcp:8000');
    } finally {
      setState(() => _loading = false);
    }
  }

  Widget _field(TextEditingController controller, String label, String hint,
      IconData icon,
      {bool numeric = true}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: TextField(
        controller: controller,
        keyboardType:
            numeric ? const TextInputType.numberWithOptions(decimal: true) : null,
        decoration: InputDecoration(
          labelText: label,
          hintText: hint,
          prefixIcon: Icon(icon),
        ),
      ),
    );
  }

  Widget _resultArea() {
    if (_loading) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 24),
        child: Center(child: CircularProgressIndicator()),
      );
    }
    if (_errorMessage != null) {
      return _ResultCard(
        color: Colors.red.shade50,
        borderColor: Colors.red.shade300,
        icon: Icons.error_outline,
        iconColor: Colors.red.shade700,
        text: _errorMessage!,
        textColor: Colors.red.shade900,
      );
    }
    if (_prediction != null) {
      return _ResultCard(
        color: Colors.green.shade50,
        borderColor: Colors.green.shade400,
        icon: Icons.check_circle_outline,
        iconColor: Colors.green.shade700,
        text:
            'Predicted development budget absorption:\n${_prediction!.toStringAsFixed(1)}%',
        textColor: Colors.green.shade900,
        emphasize: true,
      );
    }
    return const SizedBox.shrink();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('County Budget Absorption Predictor'),
        backgroundColor: Theme.of(context).colorScheme.inversePrimary,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 480),
            child: Card(
              elevation: 3,
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'Enter county characteristics',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Scores and percentages as published by IBP Kenya and KNBS.',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 18),
                    _field(_transparencyCtrl, 'Transparency score (0–100)',
                        'e.g. 60', Icons.visibility_outlined),
                    _field(
                        _participationCtrl,
                        'Public participation score (0–100)',
                        'e.g. 10',
                        Icons.people_outline),
                    _field(_internetCtrl, 'Internet use (%)', 'e.g. 20',
                        Icons.wifi_outlined),
                    _field(_ruralCtrl, 'Rural population (%)', 'e.g. 80',
                        Icons.landscape_outlined),
                    _field(_fiscalYearCtrl, 'Fiscal year', 'e.g. 2023/24',
                        Icons.calendar_today_outlined,
                        numeric: false),
                    const SizedBox(height: 6),
                    FilledButton.icon(
                      onPressed: _loading ? null : _predict,
                      icon: const Icon(Icons.analytics_outlined),
                      label: const Padding(
                        padding: EdgeInsets.symmetric(vertical: 14),
                        child: Text('Predict', style: TextStyle(fontSize: 16)),
                      ),
                    ),
                    const SizedBox(height: 16),
                    _resultArea(),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ResultCard extends StatelessWidget {
  const _ResultCard({
    required this.color,
    required this.borderColor,
    required this.icon,
    required this.iconColor,
    required this.text,
    required this.textColor,
    this.emphasize = false,
  });

  final Color color;
  final Color borderColor;
  final IconData icon;
  final Color iconColor;
  final String text;
  final Color textColor;
  final bool emphasize;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: color,
        border: Border.all(color: borderColor),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: iconColor, size: 28),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              text,
              style: TextStyle(
                color: textColor,
                fontSize: emphasize ? 17 : 14,
                fontWeight: emphasize ? FontWeight.bold : FontWeight.normal,
                height: 1.35,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
