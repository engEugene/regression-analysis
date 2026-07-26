// Widget tests for the Budget Absorption Predictor UI.

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:app/main.dart';

void main() {
  testWidgets('Page renders 5 input fields and a Predict button',
      (WidgetTester tester) async {
    await tester.pumpWidget(const BudgetAbsorptionApp());

    // One TextField per model input variable.
    expect(find.byType(TextField), findsNWidgets(5));
    expect(find.text('Predict'), findsOneWidget);
    expect(find.text('Transparency score (0–100)'), findsOneWidget);
    expect(find.text('Fiscal year'), findsOneWidget);
  });

  testWidgets('Predict with empty fields shows an error message',
      (WidgetTester tester) async {
    await tester.pumpWidget(const BudgetAbsorptionApp());

    await tester.tap(find.text('Predict'));
    await tester.pump();

    expect(find.textContaining('fill in all five fields'), findsOneWidget);
  });
}
