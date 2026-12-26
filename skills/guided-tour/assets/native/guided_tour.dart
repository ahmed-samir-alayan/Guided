/// Guided Tour for Flutter 3.0.0. MIT. Made by Eng. Ahmed Samir.
///
/// One file, no packages. Wrap the screen in [GuidedTourScope], wrap each control in [TourTarget],
/// and call `controller.start()` from a Help button. The app stays usable: the dim never takes a tap.
///
/// ```dart
/// final tour = GuidedTourController(steps: [
///   TourStep(id: 'add', title: 'Start here', body: 'Tap Add a tool.', waits: true),
///   TourStep(id: 'save', title: 'Name it', body: 'Then tap Save.', waits: true),
///   TourStep(id: 'row', title: 'It is on the list', body: 'Everyone can see it.', after: 'save'),
/// ]);
/// // where the form opens:        tour.done('add');
/// // where the save is confirmed: final ticket = tour.begin('save'); await save(); ticket.done();
/// ```
library;

import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

class TourStep {
  const TourStep({
    required this.id,
    required this.title,
    required this.body,
    this.waits = false,
    this.after,
    this.otherwise,
    this.reveal,
    this.isSkippable = true,
    this.gap = 6,
    this.radius,
  });

  /// Also the id of the [TourTarget] it points at.
  final String id;
  final String title;
  final String body;

  /// Practice: moves on when the app calls [GuidedTourController.done], not from Next.
  final bool waits;

  /// Shows only when this earlier practice really finished, so that it may say "saved".
  final String? after;

  /// With [after]: the words to show when that practice was skipped. Without it the step is left out.
  final String? otherwise;

  /// Brings the control on screen when it is not built yet: a row of a lazy ListView, or another tab.
  final Future<void> Function()? reveal;
  final bool isSkippable;
  final double gap;

  /// Corner radius of the control. The ring adds [gap] to it.
  final double? radius;
}

/// Pass the app's translated words. The defaults are English.
class TourWords {
  const TourWords({
    this.next = 'Next',
    this.back = 'Back',
    this.done = 'Done',
    this.exit = 'Exit guide',
    this.skip = 'Skip practice',
    this.missing = 'This part of the screen is not available right now.',
    this.failed = 'That did not work. You can try again.',
    this.progress = _progress,
  });
  final String next, back, done, exit, skip, missing, failed;
  final String Function(int position, int total) progress;
  static String _progress(int n, int total) => '$n of $total';
}

/// How the guide feels. Durations in ms; the ring glides on a spring, so a quick second tap never waits.
abstract final class TourMotion {
  static const SpringDescription glide = SpringDescription(mass: 1, stiffness: 320, damping: 31);
  static const Duration calm = Duration(milliseconds: 160);
  static const Duration card = Duration(milliseconds: 260);
  static const Curve curve = Cubic(.16, 1, .3, 1);
}

/// The answer to one piece of work. An old one, from before the guide was closed, does nothing.
class TourTicket {
  TourTicket._(this._tour, this._id, this._run);
  final GuidedTourController _tour;
  final String _id;
  final int _run;
  bool get _isCurrent => _tour.isActive && _tour._run == _run;
  void done() {
    if (_isCurrent) _tour.done(_id);
  }

  void failed([String? message]) {
    if (_isCurrent) _tour._fail(_id, message);
  }
}

enum TourEventType { start, step, practice, skip, exit, complete }

class TourEvent {
  const TourEvent(this.type, this.step, this.sinceStart, this.sinceStep);
  final TourEventType type;
  final String? step;
  final Duration sinceStart, sinceStep;
}

class GuidedTourController extends ChangeNotifier {
  GuidedTourController({required this.steps, this.onEvent, this.haptics});

  final List<TourStep> steps;
  final void Function(TourEvent event)? onEvent;

  /// Read at each beat. Return the app's own setting. Null means on; the system setting always wins.
  final bool Function()? haptics;

  int _index = -1;
  int _run = 0;
  String? _error;
  final List<int> _trail = [];
  final Set<String> _finished = {};
  final Map<String, GlobalKey> _targets = {};
  final Stopwatch _clock = Stopwatch(), _stepClock = Stopwatch();
  int _direction = 1;
  bool _hasSkipped = false;

  bool get isActive => _index >= 0;
  TourStep? get step => isActive ? steps[_index] : null;
  bool get needsPractice => step != null && step!.waits && !_finished.contains(step!.id);
  bool get canGoBack => _trail.any((i) => i < _index);
  bool get isLast => isActive && !steps.skip(_index + 1).any(_mayShow);
  int get position => _trail.length;
  int get total => _trail.length + steps.skip(_index + 1).where(_mayShow).length;

  bool _isEarned(TourStep s) => s.after == null || _finished.contains(s.after);
  bool _mayShow(TourStep s) {
    if (_isEarned(s) || s.otherwise != null) return true;
    return steps.indexWhere((other) => other.id == s.after) >= _index; // the practice is still ahead
  }

  /// The words for the step on screen, true for what really happened.
  String get body => step == null ? '' : (_isEarned(step!) ? step!.body : step!.otherwise ?? step!.body);

  void start({String? at}) {
    if (isActive) return;
    _run += 1;
    _finished.clear();
    _trail.clear();
    _clock
      ..reset()
      ..start();
    _emit(TourEventType.start);
    _enter(math.max(0, steps.indexWhere((s) => s.id == at)), 1);
  }

  void next() {
    if (isActive && !needsPractice) _enter(_index + 1, 1);
  }

  void back() {
    final before = _trail.where((i) => i < _index);
    if (before.isNotEmpty) _enter(before.last, -1);
  }

  void skip() {
    if (!needsPractice) return;
    _emit(TourEventType.skip);
    _hasSkipped = true;
    _enter(_index + 1, 1);
  }

  /// What a skipped practice would have made is not missed: go on without it.
  void _pass() {
    _trail.remove(_index);
    _enter(_index + 1, 1);
  }

  void exit() => _close(TourEventType.exit);

  /// The app confirmed the result. Early is fine: a step that is already done is passed over.
  void done(String id) {
    if (!isActive || _finished.contains(id)) return;
    final at = steps.indexWhere((s) => s.id == id);
    if (at < 0) return;
    _finished.add(id);
    _hasSkipped = false;
    onEvent?.call(TourEvent(TourEventType.practice, id, _clock.elapsed, _stepClock.elapsed));
    if (at < _index || at > _index + 1) return;
    _feel(HapticFeedback.successNotification);
    _enter(at + 1, 1);
  }

  /// Call when the work starts, and answer on the ticket. A late answer from an earlier run is ignored.
  TourTicket begin(String id) {
    _error = null;
    if (isActive) notifyListeners();
    return TourTicket._(this, id, _run);
  }

  void _fail(String id, String? message) {
    if (step?.id != id) return;
    _error = message ?? '';
    _feel(HapticFeedback.errorNotification);
    notifyListeners();
  }

  void _enter(int index, int direction) {
    var at = index;
    while (at < steps.length && (!(_isEarned(steps[at]) || steps[at].otherwise != null) || (direction > 0 && _finished.contains(steps[at].id)))) {
      at += 1;
    }
    if (at >= steps.length) {
      _close(TourEventType.complete);
      return;
    }
    final isFirst = _trail.isEmpty;
    _index = at;
    _direction = direction;
    _error = null;
    _trail
      ..removeWhere((i) => i >= at)
      ..add(at);
    _stepClock
      ..reset()
      ..start();
    _emit(TourEventType.step);
    if (!isFirst) _feel(HapticFeedback.selectionClick);
    notifyListeners();
  }

  void _close(TourEventType type) {
    if (!isActive) return;
    _emit(type);
    _index = -1;
    notifyListeners();
  }

  void _feel(Future<void> Function() beat) {
    if (haptics?.call() ?? true) unawaited(beat());
  }

  void _emit(TourEventType type) => onEvent?.call(TourEvent(type, step?.id, _clock.elapsed, _stepClock.elapsed));

  BuildContext? _contextOf(String id) => _targets[id]?.currentContext;
}

/// Marks a control. Give it the id of the step that points at it.
class TourTarget extends StatefulWidget {
  const TourTarget({super.key, required this.id, required this.child});
  final String id;
  final Widget child;
  @override
  State<TourTarget> createState() => _TourTargetState();
}

class _TourTargetState extends State<TourTarget> {
  final GlobalKey _key = GlobalKey();
  GuidedTourController? _tour;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _tour = context.dependOnInheritedWidgetOfExactType<_TourAccess>()?.controller;
    _tour?._targets[widget.id] = _key;
  }

  @override
  void didUpdateWidget(TourTarget old) {
    super.didUpdateWidget(old);
    if (old.id == widget.id) return;
    if (_tour?._targets[old.id] == _key) _tour?._targets.remove(old.id);
    _tour?._targets[widget.id] = _key;
  }

  @override
  void dispose() {
    if (_tour?._targets[widget.id] == _key) _tour?._targets.remove(widget.id);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => KeyedSubtree(key: _key, child: widget.child);
}

class _TourAccess extends InheritedWidget {
  const _TourAccess({required this.controller, required super.child});
  final GuidedTourController controller;
  @override
  bool updateShouldNotify(_TourAccess old) => old.controller != controller;
}

/// Put it around the Scaffold, and around the content of a dialog or sheet that a step points into.
class GuidedTourScope extends StatefulWidget {
  const GuidedTourScope({super.key, required this.controller, required this.child, this.words = const TourWords()});
  final GuidedTourController controller;
  final TourWords words;
  final Widget child;
  @override
  State<GuidedTourScope> createState() => _GuidedTourScopeState();
}

class _GuidedTourScopeState extends State<GuidedTourScope> with SingleTickerProviderStateMixin {
  final GlobalKey _area = GlobalKey();
  final FocusNode _cardFocus = FocusNode(debugLabel: 'Guided tour card');
  final ValueNotifier<Rect?> _spot = ValueNotifier(null);
  late final Ticker _ticker = createTicker(_tick);
  Rect? _goal;
  List<double> _offset = [0, 0, 0, 0], _speed = [0, 0, 0, 0]; // what is left of the glide: left, top, right, bottom
  Duration _last = Duration.zero;
  int _shown = -1;
  bool _isMissing = false;
  FocusNode? _opener;
  Timer? _wait;

  GuidedTourController get tour => widget.controller;
  bool get _isCalm => MediaQuery.maybeDisableAnimationsOf(context) ?? false;

  @override
  void initState() {
    super.initState();
    tour.addListener(_changed);
  }

  @override
  void didUpdateWidget(GuidedTourScope old) {
    super.didUpdateWidget(old);
    if (old.controller == widget.controller) return;
    old.controller.removeListener(_changed);
    tour.addListener(_changed);
  }

  @override
  void dispose() {
    tour.removeListener(_changed);
    _wait?.cancel();
    _ticker.dispose();
    _cardFocus.dispose();
    _spot.dispose();
    super.dispose();
  }

  void _changed() {
    if (!mounted) return;
    final isNew = tour._index != _shown;
    if (tour.isActive && _shown < 0) _opener = FocusManager.instance.primaryFocus;
    setState(() => _shown = tour._index);
    if (!tour.isActive) {
      _wait?.cancel();
      _ticker.stop();
      _goal = null;
      _spot.value = null;
      _opener?.requestFocus();
      return;
    }
    if (!isNew) return;
    _isMissing = false;
    _wait?.cancel();
    final step = tour.step!;
    _wait = Timer(Duration(seconds: tour._hasSkipped ? 1 : 4), () {
      if (!mounted || tour.step != step || _seen() != null) return;
      if (tour._hasSkipped) {
        tour._pass();
      } else {
        setState(() => _isMissing = true);
      }
    });
    _wake();
    if (!_isWatching) _watch();
    WidgetsBinding.instance.addPostFrameCallback((_) => _present());
  }

  void _wake() {
    _still = 0;
    if (_ticker.isActive) return;
    _last = Duration.zero;
    _ticker.start();
  }

  /// Looks after each frame that the app draws anyway, and asks for none. So an open guide costs nothing at rest.
  void _watch() {
    _isWatching = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _isWatching = mounted && tour.isActive;
      if (!_isWatching) return;
      if (!_ticker.isActive && _seen() != _goal) _wake();
      _watch();
    });
  }

  bool _isWatching = false;
  int _still = 0;

  Rect? _seen() {
    final rect = _measure();
    return rect == null || rect.width <= 0 || rect.height <= 0 ? null : rect;
  }

  /// Bring the target into view, then speak.
  Future<void> _present() async {
    final step = tour.step;
    if (!mounted || step == null) return;
    await step.reveal?.call();
    if (!mounted || tour.step != step) return;
    final target = tour._contextOf(step.id);
    if (target != null && target.mounted && Scrollable.maybeOf(target) != null) {
      await Scrollable.ensureVisible(target, alignment: .35, duration: _isCalm ? Duration.zero : TourMotion.card, curve: TourMotion.curve);
    }
    if (!mounted || tour.step != step) return;
    _cardFocus.requestFocus();
    SemanticsService.sendAnnouncement(View.of(context), '${widget.words.progress(tour.position, tour.total)}. ${step.title}. ${tour.body}', Directionality.of(context));
  }

  Rect? _measure() {
    final step = tour.step;
    final area = _area.currentContext?.findRenderObject() as RenderBox?;
    final box = step == null ? null : tour._contextOf(step.id)?.findRenderObject() as RenderBox?;
    if (area == null || box == null || !box.attached || !box.hasSize || box.size.isEmpty) return null;
    final rect = MatrixUtils.transformRect(box.getTransformTo(area), Offset.zero & box.size).inflate(step!.gap);
    return rect.intersect((Offset.zero & area.size).deflate(3));
  }

  /// Follows the target on each frame, so scrolling keeps the ring glued. Only a new step glides.
  void _tick(Duration now) {
    final dt = _last == Duration.zero ? 1 / 60 : math.min(.05, (now - _last).inMicroseconds / 1e6);
    _last = now;
    final rect = _seen();
    final step = tour._index;
    if (rect != null && _ringFor != step) {
      final from = _spot.value;
      if (from != null && !_isCalm) {
        _offset = [from.left - rect.left, from.top - rect.top, from.right - rect.right, from.bottom - rect.bottom];
      } else {
        _offset = [0, 0, 0, 0];
        _speed = [0, 0, 0, 0];
      }
      _ringFor = step;
    }
    final wasNull = _goal == null;
    final hasMoved = rect != _goal;
    _goal = rect;
    if (wasNull != (rect == null) || (hasMoved && _cardMustMove(rect))) setState(() {});
    const spring = TourMotion.glide;
    for (var i = 0; i < 4; i += 1) {
      for (var part = 0; part < 4; part += 1) {
        _speed[i] += (-spring.stiffness * _offset[i] - spring.damping * _speed[i]) / spring.mass * dt / 4;
        _offset[i] += _speed[i] * dt / 4;
      }
      if (_offset[i].abs() < .3 && _speed[i].abs() < 8) _offset[i] = _speed[i] = 0;
    }
    final isResting = !hasMoved && _offset.every((v) => v == 0);
    _still = isResting ? _still + 1 : 0;
    if (_still > 6) _ticker.stop();
    if (rect == null) return;
    _spot.value = Rect.fromLTRB(rect.left + _offset[0], rect.top + _offset[1], rect.right + _offset[2], rect.bottom + _offset[3]);
  }

  int _ringFor = -1;
  Rect? _cardFor;
  bool _cardMustMove(Rect? rect) {
    final old = _cardFor;
    return rect == null || old == null || (rect.center - old.center).distance > 1 || (rect.size.height - old.size.height).abs() > 1;
  }

  @override
  Widget build(BuildContext context) {
    final step = tour.step;
    _cardFor = _goal;
    if (step == null) _ringFor = -1;
    return _TourAccess(
      controller: tour,
      child: PopScope(
        canPop: step == null,
        onPopInvokedWithResult: (didPop, _) {
          if (!didPop) tour.exit();
        },
        child: CallbackShortcuts(
          bindings: {if (step != null) const SingleActivator(LogicalKeyboardKey.escape): tour.exit},
          child: Stack(key: _area, fit: StackFit.passthrough, children: [
            widget.child,
            if (step != null)
              Positioned.fill(
                child: IgnorePointer(
                  child: ExcludeSemantics(
                    child: AnimatedSwitcher(
                      duration: TourMotion.calm,
                      child: _goal == null
                          ? const SizedBox.expand()
                          : CustomPaint(
                              key: _isCalm ? ValueKey(step.id) : null,
                              size: Size.infinite,
                              painter: _SpotPainter(_spot, (step.radius ?? 8) + step.gap, Theme.of(context)),
                            ),
                    ),
                  ),
                ),
              ),
            if (step != null) _card(context, step),
          ]),
        ),
      ),
    );
  }

  Widget _card(BuildContext context, TourStep step) {
    final media = MediaQuery.of(context);
    final area = (_area.currentContext?.findRenderObject() as RenderBox?)?.size ?? media.size;
    final top = media.padding.top + 12;
    final bottom = math.max(media.viewInsets.bottom, media.padding.bottom) + 12;
    final goal = _goal;
    // The larger free side takes the card. Side by side is left to the app: phones first.
    final above = goal == null ? 0.0 : goal.top - top;
    final below = goal == null ? 0.0 : area.height - bottom - goal.bottom;
    final isBelow = goal == null || below >= above;
    final room = goal == null ? area.height * .5 : math.max(above, below) - 12;
    final isDocked = room < 150; // a very tall target: rest on the edge that hides least
    final height = isDocked ? math.min(area.height * .5, 260.0) : room;
    final width = math.min(400.0, area.width - 24);
    final isRtl = Directionality.of(context) == TextDirection.rtl;
    final wish = goal == null ? 12.0 : (isRtl ? goal.right - width : goal.left);
    final left = wish.clamp(12.0, math.max(12.0, area.width - width - 12)).toDouble();
    return Positioned(
      left: left,
      width: width,
      top: isBelow && !isDocked && goal != null ? goal.bottom + 12 : null,
      bottom: isBelow && !isDocked && goal != null ? null : (isDocked || goal == null ? bottom : area.height - goal.top + 12),
      child: ConstrainedBox(
        constraints: BoxConstraints(maxHeight: math.max(140, height)),
        child: TweenAnimationBuilder<double>(
          key: ValueKey(step.id),
          tween: Tween(begin: 0, end: 1),
          duration: _isCalm ? TourMotion.calm : TourMotion.card,
          curve: TourMotion.curve,
          builder: (context, t, child) => Opacity(
            opacity: t,
            child: _isCalm ? child : Transform.translate(offset: Offset((isRtl ? -14 : 14) * tour._direction * (1 - t), 0), child: child),
          ),
          child: _TourCard(tour: tour, words: widget.words, focus: _cardFocus, isMissing: _isMissing),
        ),
      ),
    );
  }
}

class _TourCard extends StatelessWidget {
  const _TourCard({required this.tour, required this.words, required this.focus, required this.isMissing});
  final GuidedTourController tour;
  final TourWords words;
  final FocusNode focus;
  final bool isMissing;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final step = tour.step;
    if (step == null) return const SizedBox.shrink();
    final status = isMissing ? words.missing : (tour._error == null ? null : (tour._error!.isEmpty ? words.failed : tour._error!));
    return Focus(
      focusNode: focus,
      child: Semantics(
        container: true,
        explicitChildNodes: true,
        label: step.title,
        child: Material(
          color: colors.surfaceContainerLow,
          elevation: 8,
          shadowColor: Colors.black54,
          clipBehavior: Clip.antiAlias,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: BorderSide(color: colors.outlineVariant)),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            ExcludeSemantics(child: LinearProgressIndicator(value: tour.position / tour.total, minHeight: 3, backgroundColor: colors.surfaceContainerHighest)),
            Padding(
              padding: const EdgeInsetsDirectional.fromSTEB(20, 6, 8, 0),
              child: Row(children: [
                Expanded(child: Text(words.progress(tour.position, tour.total), style: theme.textTheme.bodySmall?.copyWith(color: colors.onSurfaceVariant))),
                TextButton(onPressed: tour.exit, child: Text(words.exit)),
              ]),
            ),
            Flexible(
              child: SingleChildScrollView(
                padding: const EdgeInsetsDirectional.fromSTEB(20, 0, 20, 8),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Semantics(header: true, child: Text(step.title, style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
                  const SizedBox(height: 4),
                  Text(tour.body, style: theme.textTheme.bodyMedium),
                  if (status != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Semantics(liveRegion: true, child: Text(status, style: theme.textTheme.bodyMedium?.copyWith(color: colors.error, fontWeight: FontWeight.w600))),
                    ),
                ]),
              ),
            ),
            Padding(
              padding: const EdgeInsetsDirectional.fromSTEB(8, 0, 12, 12),
              child: OverflowBar(alignment: MainAxisAlignment.spaceBetween, overflowAlignment: OverflowBarAlignment.end, spacing: 8, children: [
                if (tour.canGoBack) TextButton(onPressed: tour.back, child: Text(words.back)) else const SizedBox.shrink(),
                if (tour.needsPractice && !isMissing)
                  step.isSkippable ? TextButton(onPressed: tour.skip, child: Text(words.skip)) : const SizedBox.shrink()
                else if (tour.needsPractice)
                  FilledButton(onPressed: tour.skip, child: Text(words.next))
                else
                  FilledButton(onPressed: tour.next, child: Text(tour.isLast ? words.done : words.next)),
              ]),
            ),
          ]),
        ),
      ),
    );
  }
}

class _SpotPainter extends CustomPainter {
  _SpotPainter(this.spot, this.radius, this.theme) : super(repaint: spot);
  final ValueNotifier<Rect?> spot;
  final double radius;
  final ThemeData theme;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = spot.value;
    if (rect == null) return;
    final hole = RRect.fromRectAndRadius(rect, Radius.circular(math.min(radius, rect.shortestSide / 2)));
    final isDark = theme.brightness == Brightness.dark;
    canvas.drawDRRect(RRect.fromRectAndRadius((Offset.zero & size).inflate(1), Radius.zero), hole, Paint()..color = Colors.black.withValues(alpha: isDark ? .58 : .42));
    canvas.drawRRect(hole.inflate(1), Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.5
      ..color = theme.colorScheme.tertiary);
  }

  @override
  bool shouldRepaint(_SpotPainter old) => old.radius != radius || old.theme != theme;
}
