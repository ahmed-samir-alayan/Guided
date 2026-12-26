/** Guided extras 3.0.0. Hint, nudge, checklist, what's new. Same functions on window.GuidedTour after build_one_file.py --extras. */
import type { TourOptions, TourStep } from './guided-tour';
type Text = string | (() => string);

/** Where seen and hidden things are remembered. Default: localStorage, key "guided". */
export interface Store { get(): Record<string, any>; set(value: Record<string, any>): void }
export function browserStore(key?: string): Store;

/** For anything the person did not ask for: at most max times, one new thing per rest (ms), never after "Got it",
 *  never during a tour, in a dialog, or while typing. Share one between all hints of an app. */
export interface Quiet {
  may(id: string, how?: { isStuck?: boolean }): boolean;
  saw(id: string): void;
  end(id: string): void;
  reset(id: string): void;
}
export function createQuiet(options?: { store?: Store; max?: number; rest?: number; now?: () => number }): Quiet;

export interface Hint {
  readonly id: string;
  /** Put the dot on the control, if the quiet rules allow it. Returns whether it did. */
  offer(how?: { isStuck?: boolean }): boolean;
  /** Open the card now. For a press on Help. */
  show(launcher?: Element): void;
  hide(): void;
  readonly isOpen: boolean;
}
export function createHint(options: {
  id: string; target: TourStep['target']; title: Text; body: Text; placement?: TourStep['placement'];
  /** done: "Got it". tip: "Tip", read before the title on the dot. */
  labels?: { done?: string; tip?: string } | (() => { done?: string; tip?: string });
  quiet?: Quiet;
  onEvent?: (event: { type: 'offer' | 'open' | 'done' | 'left' | 'used'; hint: string }) => void;
} & Pick<TourOptions, 'classes' | 'launcher' | 'haptics' | 'motion' | 'dim'>): Hint;

/** Offers a hint after rejected tries, a long pause, or fast presses on one spot inside scope. Set one to 0 to turn it off.
 *  Native "invalid" events count as rejected tries. Call fail() for errors that only the app knows. */
export function createNudge(options: { scope: string; hint: Hint; errors?: number; idle?: number; rage?: number }): { fail(): void; stop(): void };

export type ItemStatus = 'done' | 'todo'
  /** Somebody else must act. Say who and since when in note, from the first visit, and give the ways on in actions. */
  | { state: 'waiting'; note: Text; actions?: { label: Text; run(): void }[] }
  /** This person's role cannot do it. Shows whose it is, and no button. */
  | { state: 'theirs'; who: Text; note?: Text };
export interface ChecklistItem {
  id: string; label: Text; detail?: Text;
  /** Reads the app's state. Leave it out when load() answers for this item. A press never ticks an item, and removing the thing unticks it. */
  status?(): ItemStatus;
  isDone?(): boolean;
  /** Take the person to the exact section: () => landOn('#labels', { open: () => showTab('labels') }). */
  run?(button: HTMLElement): void;
  when?(): boolean;
}
export function createChecklist(options: {
  id: string; root: Element | (() => Element); title: Text; items: ChecklistItem[] | (() => ChecklistItem[]);
  /** Ask the app's own rule, the same one that allows or refuses the last action. Returns { [item id]: status }. */
  load?(): Promise<Record<string, ItemStatus>>;
  /** false for finished, live, or paused accounts: they never see it. */
  when?(): boolean;
  finish?: { text: Text; action?: { label: Text; run(): void } };
  /** Keep Hide with the account, so that it follows the person to other devices. Default: this browser. */
  hidden?: { get(): boolean | Promise<boolean>; set(isHidden: boolean): void };
  store?: Store; labels?: Partial<ChecklistLabels> | (() => Partial<ChecklistLabels>);
  onEvent?: (event: { type: 'item' | 'way' | 'done' | 'hide' | 'complete'; list: string; item?: string }) => void;
}): {
  /** isAsked false: respect an earlier Hide, and stay away when everything is done. */
  show(options?: { isAsked?: boolean }): Promise<boolean>;
  hide(): void;
  /** Call after a save that ends without a press on the page. */
  refresh(): Promise<void>;
  readonly isOpen: boolean;
};
export interface ChecklistLabels {
  progress: (done: number, total: number) => string; hide: string; done: string; todo: string; waiting: string;
  theirs: (who: string) => string; finished: string; unknown: string;
}
/** Open, scroll to, and focus the exact place of an item. Resolves false when it never shows. */
export function landOn(target: string, options?: { open?(): void | Promise<void>; field?: string }): Promise<boolean>;

export interface NewsItem { id: string; date: string; title: Text; body: Text; action?: { label: Text; run(): void } }
/** A dot on an existing button and a short list behind it. It never opens by itself. */
export function createNews(options: {
  id?: string; launcher: () => Element | null; title: Text; items: NewsItem[] | (() => NewsItem[]);
  /** When this person joined. Older items are left out. */
  since?: string; limit?: number; store?: Store;
  labels?: { done?: string; empty?: string; count?: (n: number) => string } | (() => { done?: string; empty?: string; count?: (n: number) => string });
  onEvent?: (event: { type: 'open' | 'action'; news: string; item?: string }) => void;
}): { open(): void; badge(): void; readonly count: number };
