// Runs against assets/native/guided_tour.dart, copied to lib/. See ../test_native.py.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:guided_try/guided_tour.dart';

const words = TourWords(exit: 'Leave');

class Shed extends StatefulWidget {
  const Shed({super.key, required this.tour});
  final GuidedTourController tour;
  @override
  State<Shed> createState() => ShedState();
}

class ShedState extends State<Shed> {
  bool isOpen = false;
  final tools = ['Hammer', 'Ladder'];
  int taps = 0;
  @override
  Widget build(BuildContext context) => GuidedTourScope(
        controller: widget.tour,
        words: words,
        child: Scaffold(
          appBar: AppBar(title: const Text('Shed'), actions: [IconButton(onPressed: widget.tour.start, tooltip: 'Help', icon: const Icon(Icons.help_outline))]),
          body: ListView(controller: scroll, padding: const EdgeInsets.all(20), children: [
            TourTarget(id: 'add', child: FilledButton.tonal(onPressed: () => setState(() { isOpen = true; taps += 1; widget.tour.done('add'); }), child: const Text('Add a tool'))),
            if (isOpen)
              TourTarget(id: 'save', child: Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(children: [
                const TextField(decoration: InputDecoration(labelText: 'Name')),
                const SizedBox(height: 12),
                FilledButton(onPressed: () => setState(() { tools.insert(0, 'Saw'); isOpen = false; widget.tour.begin('save').done(); }), child: const Text('Save tool')),
              ])))),
            for (final (i, tool) in tools.indexed)
              i == 0 ? TourTarget(id: 'row', child: ListTile(title: Text(tool))) : ListTile(title: Text(tool)),
            const SizedBox(height: 1200),
            TourTarget(id: 'far', child: OutlinedButton(onPressed: () {}, child: const Text('Export'))),
            const SizedBox(height: 600),
          ]),
        ),
      );
}

final scroll = ScrollController();
final steps = [
  const TourStep(id: 'add', title: 'Start here', body: 'Tap Add a tool.', waits: true, radius: 20),
  const TourStep(id: 'save', title: 'Name the tool', body: 'Type a name. Then tap Save tool.', waits: true, radius: 12),
  const TourStep(id: 'row', title: 'It is on the list', body: 'Everyone can see your tool now.', after: 'save'),
  TourStep(id: 'far', title: 'Take the list with you', body: 'Export makes a file.', reveal: () => scroll.animateTo(1100, duration: const Duration(milliseconds: 200), curve: Curves.easeOut)), // lazy: not built yet
];

void main() {
  late List<String> felt;
  late List<TourEvent> events;
  late GuidedTourController tour;

  setUp(() {
    felt = [];
    events = [];
    tour = GuidedTourController(steps: steps, onEvent: events.add);
    TestWidgetsFlutterBinding.ensureInitialized().defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'HapticFeedback.vibrate') felt.add('${call.arguments}');
      return null;
    });
  });

  Future<void> show(WidgetTester tester, {Size size = const Size(390, 844), TextDirection direction = TextDirection.ltr, bool isCalm = false, double text = 1, Brightness mode = Brightness.light}) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = size;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: const Color(0xFF0B5A55), brightness: mode),
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(disableAnimations: isCalm, textScaler: TextScaler.linear(text)),
        child: Directionality(textDirection: direction, child: child!),
      ),
      home: Shed(tour: tour),
    ));
  }

  Future<void> begin(WidgetTester tester) async {
    await tester.tap(find.byTooltip('Help'));
    await tester.pumpAndSettle();
  }

  Rect card(WidgetTester tester) => tester.getRect(find.ancestor(of: find.text('Leave'), matching: find.byType(Material)).at(1));

  testWidgets('starts only from Help, and the whole task works', (tester) async {
    await show(tester);
    expect(find.text('Start here'), findsNothing);
    await begin(tester);
    expect(find.text('1 of 4'), findsOneWidget);
    expect(find.text('Next'), findsNothing);
    await tester.tap(find.text('Add a tool')); // through the dim
    await tester.pumpAndSettle();
    expect(find.text('Name the tool'), findsOneWidget);
    await tester.enterText(find.byType(TextField), 'Saw');
    await tester.tap(find.text('Save tool'));
    await tester.pumpAndSettle();
    expect(find.text('It is on the list'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await tester.pumpAndSettle();
    expect(find.text('Done'), findsOneWidget);
    final screen = tester.getSize(find.byType(MaterialApp));
    expect(tester.getRect(find.text('Export')).bottom, lessThan(screen.height)); // scrolled into view
    expect(card(tester).overlaps(tester.getRect(find.byType(OutlinedButton))), isFalse);
    await tester.tap(find.text('Done'));
    await tester.pumpAndSettle();
    expect(tour.isActive, isFalse);
    expect(events.map((e) => e.type.name), ['start', 'step', 'practice', 'step', 'practice', 'step', 'step', 'complete']);
    expect(felt, ['HapticFeedbackType.successNotification', 'HapticFeedbackType.selectionClick', 'HapticFeedbackType.successNotification', 'HapticFeedbackType.selectionClick', 'HapticFeedbackType.selectionClick']);
  });

  testWidgets('skip leaves out the step that would say it was made', (tester) async {
    await show(tester);
    await begin(tester);
    await tester.tap(find.text('Skip practice'));
    for (var i = 0; i < 20; i += 1) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    await tester.pumpAndSettle();
    expect(tour.step!.id, 'far'); // the form was never opened, so its step is left out too
    expect(find.text('2 of 2'), findsOneWidget);
    await tester.tap(find.text('Back'));
    await tester.pumpAndSettle();
    expect(tour.step!.id, 'add');
  });

  testWidgets('a control that never comes offers a way on', (tester) async {
    tour = GuidedTourController(steps: const [TourStep(id: 'gone', title: 'a', body: 'a'), TourStep(id: 'row', title: 'b', body: 'b')]);
    await show(tester);
    await begin(tester);
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
    expect(find.text(words.missing), findsOneWidget);
    await tester.tap(find.text('Next'));
    await tester.pumpAndSettle();
    expect(tour.step!.id, 'row');
  });

  testWidgets('an answer from before the guide was closed does nothing', (tester) async {
    await show(tester);
    await begin(tester);
    tour.done('add');
    final old = tour.begin('save');
    tour.exit();
    tour.start();
    tour.done('add');
    old.done();
    old.failed();
    await tester.pumpAndSettle();
    expect(tour.step!.id, 'save');
    final now = tour.begin('save');
    now.failed('Not saved. Tap Save tool again.');
    await tester.pumpAndSettle();
    expect(find.text('Not saved. Tap Save tool again.'), findsOneWidget);
    now.done();
    expect(tour.step!.id, 'row');
  });

  testWidgets('the ring glides, and jumps when motion is off', (tester) async {
    for (final isCalm in [false, true]) {
      tour = GuidedTourController(steps: const [TourStep(id: 'add', title: 'a', body: 'a'), TourStep(id: 'row', title: 'b', body: 'b')]);
      await show(tester, isCalm: isCalm);
      await begin(tester);
      tour.next();
      final places = <double>{};
      for (var i = 0; i < 40; i += 1) {
        await tester.pump(const Duration(milliseconds: 16));
        final paint = tester.widgetList<CustomPaint>(find.byType(CustomPaint)).map((p) => p.painter).firstWhere((p) => '$p'.contains('Spot') || p.runtimeType.toString() == '_SpotPainter', orElse: () => null);
        final spot = (paint as dynamic)?.spot.value as Rect?;
        if (spot != null) places.add(spot.top.roundToDouble());
      }
      expect(places.length, isCalm ? lessThan(4) : greaterThan(8));
      tour.exit();
      await tester.pumpAndSettle();
    }
  });

  testWidgets('Escape and the system back button close the guide, not the screen', (tester) async {
    await show(tester);
    await begin(tester);
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pumpAndSettle();
    expect(tour.isActive, isFalse);
    await begin(tester);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(tour.isActive, isFalse);
    expect(find.text('Add a tool'), findsOneWidget);
  });

  testWidgets('small screen, large text, right to left: nothing overflows and the button stays free', (tester) async {
    await show(tester, size: const Size(320, 568), text: 2, direction: TextDirection.rtl);
    await begin(tester);
    expect(tester.takeException(), isNull);
    expect(card(tester).overlaps(tester.getRect(find.text('Add a tool'))), isFalse);
    expect(card(tester).left, greaterThanOrEqualTo(0));
    expect(card(tester).right, lessThanOrEqualTo(320));
  });

  testWidgets('the card reads its step, and the switch silences haptics', (tester) async {
    final handle = tester.ensureSemantics();
    tour = GuidedTourController(steps: steps, haptics: () => false);
    await show(tester);
    await begin(tester);
    expect(find.semantics.byLabel('Start here'), findsAtLeast(1));
    expect(tester.getSize(find.widgetWithText(TextButton, 'Leave')).height, greaterThanOrEqualTo(48));
    tour.done('add');
    await tester.pumpAndSettle();
    expect(felt, isEmpty);
    handle.dispose();
  });

  testWidgets('pictures', (tester) async {
    for (final (name, mode, direction) in [('light', Brightness.light, TextDirection.ltr), ('dark-rtl', Brightness.dark, TextDirection.rtl)]) {
      tour = GuidedTourController(steps: steps);
      await show(tester, mode: mode, direction: direction);
      await begin(tester);
      await expectLater(find.byType(MaterialApp), matchesGoldenFile('shots/$name-1.png'));
      tour.exit();
      await tester.pumpAndSettle();
    }
  }, tags: 'pictures');
}
