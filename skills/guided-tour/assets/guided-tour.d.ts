/** Guided Tour engine 3.0.0. The whole public surface. The one-file build has the same functions on window.GuidedTour. */
/** What steps get as their argument when the tour has a subject. */
export interface About { subject: string | null; item: Element | null; place: string; startPlace: string }
type Text = string | Node | ((about: About) => string | Node);
type Target = string | ((about: About) => Element | Element[] | null | undefined);

/** One way to do the step. The first that fits the device is taught. One without "for" works for everybody, and is named beside a mouse-only way. */
export interface Way {
  for?: 'mouse' | 'touch' | 'keyboard' | ('mouse' | 'touch' | 'keyboard')[];
  body: Text;
  target?: Target;
  item?: true | string;
  /** Its short form when it stands second: "Without a mouse, press Move on." */
  also?: Text;
}

export interface PracticeContext {
  /** Aborts when the tour closes. Pass it to every listener. */
  signal: AbortSignal;
  /** The step's element, or null while another step is on screen. */
  target(): Element | null;
  /** Work is in flight. Shows and announces a status. */
  busy(message?: string | (() => string)): void;
  /** The app reported a failure. The step stays open for another try. */
  fail(message?: string | (() => string)): void;
  about(): About | undefined;
  /** The app took the result back, as after Undo. Later steps that depend on it are left, and this one shows again. */
  undo(): void;
  /** The app confirmed the result. Counts once, even when the learner did it before this step showed. */
  done(): void;
}

/** One field of a form step. The ring and the words go to the field in use, then to the next empty one. */
export interface TourField {
  target: string;
  body: Text;
  /** Default: every input inside has a valid value. */
  done?(): boolean;
  /** Never waited for. It gets the ring only while someone is in it. */
  optional?: boolean;
}

export interface TourStep {
  /** Stable. Used for resume, events and the auditor. */
  id: string;
  /** Selector (first visible match) or function. Several elements share one ring. */
  /** Leave out with "item" or "ways". */
  target?: Target;
  /** The item the person works on: true for the item itself, or a selector inside it. Needs options.subject. */
  item?: true | string;
  ways?: Way[];
  /** inline: a strip in the page beside the target. floating: a card over it. Default: options.layout. */
  layout?: 'auto' | 'inline' | 'floating';
  /** Fixed place for the strip, such as "#guide". Without it the engine finds one. */
  slot?: string;
  title: Text;
  body: Text;
  /** Preferred side. "start" and "end" follow the reading direction. Default "bottom". */
  placement?: 'bottom' | 'top' | 'start' | 'end';
  /** Practice whose result shows on the page, such as an open form. True means done, before or during the step. */
  doneWhen?(about: About): boolean;
  /** Practice whose result is an app event, such as a save. Subscribe, then call done(). Starts when the tour
   *  opens, and again when the step shows if its target was not there before. May return a cleanup. */
  watch?(context: PracticeContext): void | (() => void);
  /** A confirmation card after the practice. Without it the tour moves on at once (except on the last step). */
  success?: Text;
  /** For a form with two or more fields: one step, and the ring follows the learner through the fields.
   *  "body" is what the card says when they are all filled. Use it with "watch". */
  fields?: TourField[];
  /** Selector of the form's own button. It gets the ring when the fields are filled. */
  submit?: string;
  /** Next stays off, with readyText as the reason, until this returns something truthy. */
  ready?(about: About): unknown;
  readyText?: Text;
  /** false hides "Skip practice". Use it only when later steps cannot work without the result. */
  skippable?: boolean;
  /** Put the app in the state this step needs. Its rejection shows the recovery actions. direction is -1 after Back. */
  prepare?(context: { signal: AbortSignal; direction: 1 | -1 }): void | Promise<unknown>;
  /** Id of an earlier practice. This step shows only when that practice really finished, so it may say "saved". */
  after?: string;
  /** With "after": what to show when the practice was skipped, instead of leaving the step out. */
  otherwise?: Partial<Pick<TourStep, 'target' | 'title' | 'body' | 'placement'>>;
  /** Shown instead of labels.missing when the target never comes, such as "The list is empty. Add a tool first." */
  missing?: Text;
  /** Pass over the step when its target never appears. Progress adjusts. */
  optional?: boolean;
  /** Checked at start, for role or feature differences. */
  when?(): boolean;
  /** ms to wait for the target. Default 4000, or 1000 for an optional step. */
  timeout?: number;
  /** px between target and ring. 0 hugs the edge; negative sits inside, for tight neighbours. Default 4. */
  gap?: number;
  /** "text" outlines wrapped lines of borderless text instead of the element box. */
  fit?: 'text';
  /** Mark only a part of the target: { x, y, width, height } in px inside it. For a canvas, chart, map, or same-origin iframe. */
  region?(element: Element): { x: number; y: number; width: number; height: number };
  /** More elements the card must not cover. Open menus, lists and calendars, the field in use, controls of the same
   *  form, and controls that the card's text names are found automatically. */
  avoid?: Target;
}

export interface TourLabels {
  next: string; back: string; done: string; exit: string; skip: string; retry: string;
  waiting: string; busy: string; missing: string; failed: string; notReady: string;
  /** For a subject that somebody else took or removed. */
  gone: string; another: string;
  progress: (position: number, total: number) => string;
}

export type ExitReason = 'exit' | 'escape' | 'context' | 'replaced' | (string & {});
export interface TourEvent {
  type: 'start' | 'step' | 'practice' | 'skip' | 'unavailable' | 'missing' | 'undo' | 'exit' | 'complete';
  tour: string;
  step?: string;
  index?: number;
  reason?: ExitReason;
  error?: unknown;
  /** Since the tour opened, and since this step showed. */
  ms: number;
  stepMs: number;
}

export interface TourOptions {
  id: string;
  steps: TourStep[];
  /** auto (default): in the page for a task, on narrow screens, in panels, and on busy pages. Floating for a look around on a wide screen. */
  layout?: 'auto' | 'inline' | 'floating';
  slot?: string;
  /** Follow the thing the person works on, by id, to another column, tab or drawer. */
  subject?: {
    items: string;
    id?(item: Element): string;
    /** Name of the column, list, or shelf it is in. Default: the nearest box with an id, label, or data attribute. */
    place?(item: Element): string | undefined;
    /** Show it when it is in a closed tab or panel. */
    reveal?(id: string, item: Element): void | Promise<void>;
    gone?: Text;
  };
  /** Read again on every render, so a language switch updates an open tour. */
  labels?: Partial<TourLabels> | (() => Partial<TourLabels>);
  /** Host classes. A given class replaces the bundled button style. "secondary" covers back, skip and retry. */
  classes?: { card?: string; primary?: string; secondary?: string; exit?: string; back?: string; skip?: string; retry?: string; next?: string };
  /** Where focus returns. Falls back to the element focused at start, then fallbackFocus. */
  launcher?: () => Element | null;
  fallbackFocus?: () => Element | null;
  /** The tour closes when this turns false, for example after a route or role change. */
  activeWhile?: () => boolean;
  /** Return true to let the host handle an Escape press the engine cannot detect. */
  yieldEscape?: (event: KeyboardEvent) => boolean;
  /** Mount point. Default body, or the open modal that contains the target. */
  root?: Element | (() => Element | null);
  dim?: boolean;
  /** false hides the ring as well, for a card on its own. */
  ring?: boolean;
  /** false: fades only, as with the system's reduced motion, which is always followed. */
  motion?: boolean;
  /** Short vibration on Android browsers. Off by default. Give a function to follow the app's own setting. */
  haptics?: boolean | (() => boolean);
  gap?: number;
  timeout?: number;
  onEvent?: (event: TourEvent) => void;
}

export interface Tour {
  readonly id: string;
  /** Call from a user action. Does nothing but refocus the card if already open. */
  start(options?: { at?: string; launcher?: Element }): void;
  /** Safe to call any number of times. */
  exit(reason?: ExitReason): void;
  next(): void;
  back(): void;
  skip(): void;
  retry(): void;
  /** Call after text changes without a lang or dir change on <html>. */
  refresh(): void;
  readonly state: { isActive: false } | { isActive: true; step: string; status: 'waiting' | 'active' | 'missing'; index: number };
}

/** Id of the open tour, or null. */
export function openTour(): string | null;
export function createTour(options: TourOptions): Tour;
export function watchOperation(
  source: EventTarget,
  events: { start: string; success: string; failure?: string; busyText?: string | (() => string); failText?: string | (() => string); id?: (event: any) => unknown },
): (context: PracticeContext) => void;
